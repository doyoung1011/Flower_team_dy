"""FLOWER AI 여행 플래너 라우터.

입력 조건 분석 → 추가 질문 → ML → 사용자 선호(CF/CBF)와 Elasticsearch 검색
→ 날씨 조회 → 일정 초안 생성 → 검토 순서로 연결한다.
실제 외부 연동 실패는 상태로 기록하며, 실행하지 않은 단계를 완료로 표시하지 않는다.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from typing import Any, Optional

import requests
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import text
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, START, END
from database import get_session


BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))


# ---------------------------------------------------------------------------
# 1. LangGraph State와 요청 모델
# ---------------------------------------------------------------------------

class State(BaseModel):
    """LangGraph 노드 사이에서 공유하는 데이터 계약."""

    question: dict[str, Any] = Field(default_factory=dict)
    condition_check: str = "NO"
    additional_check: str = "NO"
    result: dict[str, Any] = Field(default_factory=dict)
    additional_query: dict[str, list[str]] = Field(
        default_factory=lambda: {"질문": []}
    )
    additional_answer: str = ""
    user_code: Optional[str] = None

    # ML
    ml_features: dict[str, Any] = Field(default_factory=dict)
    ml_input_quality: str = "missing"
    ml_scores: dict[str, Any] = Field(default_factory=dict)
    ml_status: str = "not_started"
    ml_warning: str = ""

    # CF / CBF / 검색
    user_preference_places: list[dict[str, Any]] = Field(default_factory=list)
    cf_candidates: list[dict[str, Any]] = Field(default_factory=list)
    search_condition: dict[str, Any] = Field(default_factory=dict)
    search_request: dict[str, Any] = Field(default_factory=dict)
    place_candidates: list[dict[str, Any]] = Field(default_factory=list)
    region_recommendations: list[dict[str, Any]] = Field(default_factory=list)
    search_status: str = "not_started"
    search_warning: str = ""

    # 날씨 / 일정 / 검토
    weather_request: dict[str, Any] = Field(default_factory=dict)
    weather_result: dict[str, Any] = Field(default_factory=dict)
    weather_results: list[dict[str, Any]] = Field(default_factory=list)
    weather_alternatives: list[dict[str, Any]] = Field(default_factory=list)
    weather_status: str = "not_started"
    planner_input: dict[str, Any] = Field(default_factory=dict)
    plan_options: list[dict[str, Any]] = Field(default_factory=list)
    directions_result: dict[str, Any] = Field(default_factory=dict)
    planner_status: str = "not_started"
    review_result: dict[str, Any] = Field(default_factory=dict)


class AdditionalAnswerRequest(BaseModel):
    """추가 질문에 대한 답변과 최초 입력을 함께 받는다."""

    result: dict[str, Any] = Field(default_factory=dict)
    additional_query: str = ""
    question: dict[str, Any] = Field(default_factory=dict)


class PersonalizedRequest(BaseModel):
    """맞춤 여행지 추천 요청."""

    interests: str = ""
    region: Optional[str] = None
    history_place_codes: list[int] = Field(default_factory=list)


class PersonalizedBookmarkRequest(BaseModel):
    """여행지 북마크 등록/해제 요청."""

    place_code: int
    bookmarked: bool


class PlanSaveRequest(BaseModel):
    """선택한 AI 추천 일정과 분석 정보를 저장한다."""

    option: dict[str, Any]
    plan_title: Optional[str] = None
    analysis: dict[str, Any] = Field(default_factory=dict)
    question: dict[str, Any] = Field(default_factory=dict)
    weather_result: dict[str, Any] = Field(default_factory=dict)
    share_after_save: bool = False


# ---------------------------------------------------------------------------
# 2. 공통 변환 함수
# ---------------------------------------------------------------------------

def _parse_json_content(content: Any) -> dict[str, Any]:
    """LLM 응답에서 JSON 객체를 안전하게 꺼낸다."""
    if isinstance(content, dict):
        return content
    if not isinstance(content, str):
        raise ValueError("LLM 응답이 문자열 또는 객체 형식이 아닙니다.")

    cleaned = content.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("LLM 응답의 최상위 값은 JSON 객체여야 합니다.")
    return parsed


def _analysis_result(state: State) -> dict[str, Any]:
    """result에서 분석결과 객체를 꺼낸다."""
    value = state.result.get("분석결과", {})
    return value if isinstance(value, dict) else {}


def _clean_text(value: Any) -> Optional[str]:
    """빈 문자열과 미정 표기를 None으로 통일한다."""
    if value is None:
        return None
    text_value = str(value).strip()
    if not text_value or text_value.lower() in {"none", "null"}:
        return None
    return text_value


def _number_or_text(value: Any) -> Any:
    """숫자 입력은 숫자로 보관하고, 미정은 문자열로 보관한다."""
    if value is None or str(value).strip() == "":
        return "미정"
    try:
        number = float(str(value).replace(",", ""))
        return int(number) if number.is_integer() else number
    except (TypeError, ValueError):
        return str(value).strip()


def _normalize_analysis(parsed: dict[str, Any], question: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """LLM 분석 결과에 명시적 폼 값을 우선 반영하고 필수 누락을 계산한다."""
    analysis = parsed.get("분석결과", {})
    if not isinstance(analysis, dict):
        analysis = {}

    # 폼에 직접 입력된 값은 LLM이 다르게 해석했더라도 원본을 우선한다.
    origin = _clean_text(question.get("origin") or question.get("start_area"))
    destination_recommendation = bool(question.get("destination_recommendation"))
    destination = None if destination_recommendation else _clean_text(question.get("destination") or analysis.get("목적지"))
    start_date = _clean_text(question.get("start_date") or analysis.get("여행시작일"))
    end_date = _clean_text(question.get("end_date") or analysis.get("여행종료일"))
    people = _number_or_text(question.get("people") or analysis.get("여행인원"))

    if start_date:
        analysis["여행시작일"] = start_date
    if end_date:
        analysis["여행종료일"] = end_date
    analysis["출발지"] = origin or analysis.get("출발지")
    analysis["목적지"] = destination
    analysis["여행인원"] = people

    # 기간은 입력된 날짜가 유효할 때 계산한다. 임의 날짜는 만들지 않는다.
    duration = analysis.get("여행기간")
    if not isinstance(duration, dict):
        duration = {}
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
        if start and end and end >= start:
            day_count = (end - start).days + 1
            duration = {"박": day_count - 1, "일": day_count}
    except ValueError:
        pass
    duration.setdefault("박", "미정")
    duration.setdefault("일", "미정")
    analysis["여행기간"] = duration

    # 예산 통화는 일반 여행 예산 필드에서 받고, 숙박 통화와 혼동하지 않는다.
    old_budget = analysis.get("예산")
    if not isinstance(old_budget, dict):
        old_budget = {}
    raw_budget = _clean_text(question.get("budget"))
    amount = _number_or_text(raw_budget) if raw_budget is not None else _number_or_text(old_budget.get("금액"))
    if raw_budget is not None:
        # 사용자가 금액 칸에 직접 입력했을 때만 폼의 통화/기준 선택을 우선한다.
        currency = _clean_text(question.get("budget_currency")) or _clean_text(old_budget.get("단위")) or "미정"
        basis = _clean_text(question.get("budget_basis")) or _clean_text(old_budget.get("기준")) or "미정"
    else:
        # 자연어에서만 예산을 추출한 경우에는 LLM이 읽어낸 통화/기준을 보존한다.
        currency = _clean_text(old_budget.get("단위")) or "미정"
        basis = _clean_text(old_budget.get("기준")) or "미정"
    analysis["예산"] = {"금액": amount, "단위": currency, "기준": basis}

    interests = question.get("interests") or analysis.get("관심사") or []
    if isinstance(interests, str):
        interests = [part.strip() for part in re.split(r"[,;/]", interests) if part.strip()]
    if not isinstance(interests, list):
        interests = [str(interests)]
    analysis["관심사"] = interests
    analysis["이동수단"] = _clean_text(question.get("movement") or analysis.get("이동수단")) or "미정"

    # 교통/숙박 입력은 여행 기본 예산과 섞지 않고 별도 객체로 보존한다.
    transport_keys = (
        "include_transport", "transport_kind", "transport_direction",
        "departure_place", "arrival_place", "departure_time", "arrival_time",
        "desired_departure", "desired_arrival", "transfer_buffer", "transport_budget",
    )
    accommodation_keys = (
        "include_accommodation", "hotel_name", "hotel_preference",
        "check_in", "check_out", "rooms", "guests", "hotel_budget", "hotel_currency",
    )
    analysis["교통조건"] = {
        key: question.get(key) for key in transport_keys if key in question
    }
    analysis["숙박조건"] = {
        key: question.get(key) for key in accommodation_keys if key in question
    }

    # 사용자가 여행지를 정하지 않고 추천을 요청한 경우 목적지는 선택값으로 둔다.
    natural_query = str(question.get("natural_query") or "")
    destination_optional = destination_recommendation or (
        not destination
        and any(word in natural_query for word in (
            "목적지 추천", "여행지 추천", "지역 추천", "어디든", "아무 데나",
            "상관없", "정하지", "미정", "추천해줘", "추천해 줘",
        ))
    )

    missing: list[str] = []
    required = [
        ("출발지", analysis.get("출발지")),
        ("여행 시작일", analysis.get("여행시작일")),
        ("여행 종료일", analysis.get("여행종료일")),
        ("여행 인원", analysis.get("여행인원")),
    ]
    if not destination_optional:
        required.insert(1, ("목적지", analysis.get("목적지")))

    for label, value in required:
        if value is None or str(value).strip() in {"", "미정", "None"}:
            missing.append(f"{label}을(를) 알려주세요.")

    if start_date and end_date:
        try:
            if date.fromisoformat(end_date) < date.fromisoformat(start_date):
                missing.append("여행 종료일이 시작일보다 빠릅니다. 날짜를 다시 확인해 주세요.")
        except ValueError:
            missing.append("여행 날짜 형식을 확인해 주세요.")

    if amount != "미정" and currency == "미정":
        missing.append("예산 통화 단위를 선택해 주세요.")

    # LLM이 확인필요에 추가한 모호성 질문은 유지하되, 이미 채워진 필수값은 제거한다.
    llm_missing = parsed.get("확인필요", [])
    if isinstance(llm_missing, str):
        llm_missing = [llm_missing]
    if isinstance(llm_missing, list):
        for item in llm_missing:
            item_text = str(item).strip()
            if not item_text:
                continue
            if "통화" in item_text and currency != "미정":
                continue
            if "예산 기준" in item_text and basis != "미정":
                continue
            already_filled = any(
                label.replace(" ", "") in item_text.replace(" ", "")
                and value not in (None, "", "미정")
                for label, value in required
            )
            if not already_filled and item_text not in missing:
                missing.append(item_text)

    return analysis, missing


def _json_safe(value: Any) -> Any:
    """NumPy scalar 등 JSON 직렬화가 어려운 값을 기본 Python 자료형으로 바꾼다."""
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if hasattr(value, "tolist"):
        try:
            return value.tolist()
        except Exception:
            pass
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return value


def _safe_place(place: dict[str, Any]) -> dict[str, Any]:
    """검색 결과에서 브라우저에 전달할 필드만 골라낸다(embedding 등 제외)."""
    allowed = (
        "place_code", "place_title", "place_region", "place_content",
        "place_address", "place_info", "place_image", "place_longitude",
        "place_latitude", "place_content_id", "place_content_type_id",
        "rank", "rrf_score", "cf_score", "recommendation_source",
    )
    output = {key: place.get(key) for key in allowed if key in place}
    for key in ("place_longitude", "place_latitude", "rrf_score", "cf_score"):
        if key in output and output[key] is not None:
            try:
                output[key] = float(output[key])
            except (TypeError, ValueError):
                output[key] = None
    return output


# ---------------------------------------------------------------------------
# 3. Query Agent와 추가 질문 Agent
# ---------------------------------------------------------------------------

async def planner_require_analy(state: State) -> dict[str, Any]:
    """최초 폼 입력과 자연어 요청, 이전 분석 및 추가 답변을 합쳐 분석한다."""
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "너는 여행 플래너의 조건 분석 담당자다. JSON 객체만 반환한다. "
            "형식은 {{\"분석결과\": {{...}}, \"확인필요\": []}} 이다. "
            "분석결과 키는 출발지, 목적지, 여행시작일, 여행종료일, 여행기간, 여행인원, 예산, 관심사, 여행목적이다. "
            "여행기간은 {{\"박\": 숫자 또는 \"미정\", \"일\": 숫자 또는 \"미정\"}}이다. "
            "예산은 {{\"금액\": 숫자 또는 \"미정\", \"단위\": \"KRW/USD/JPY/미정\", \"기준\": \"전체 예산/1인당 예산/미정\"}}이다. "
            "폼에 명시된 값은 자연어보다 우선하며, 폼에서 비어 있는 값은 자연어와 추가 답변에서만 추출한다. "
            "금액의 통화는 명시적 통화 선택이나 '원/만원/달러/엔' 표현으로 확인되는 경우에만 정한다. "
            "입력에 없는 날짜, 인원, 예산, 목적지는 지어내지 않는다. "
            "목적지 추천 체크가 true이거나 목적지를 정하지 않은 여행지 추천 요청이면 목적지는 null로 둔다. "
            "확인필요에는 누락되거나 실제로 모호한 항목만 적는다."
        ),
        ("human", "최초 입력: {question}\n이전 분석: {previous}\n추가 답변: {answer}"),
    ])
    model = ChatOpenAI(model="gpt-5.5", temperature=0)
    response = await (prompt | model).ainvoke({
        "question": json.dumps(state.question, ensure_ascii=False),
        "previous": json.dumps(state.result, ensure_ascii=False),
        "answer": state.additional_answer,
    })
    parsed = _parse_json_content(response.content)
    analysis, missing = _normalize_analysis(parsed, state.question)

    normalized = {
        "condition_check": "NO" if missing else "OK",
        "분석결과": analysis,
        "확인필요": missing,
    }
    return {
        "condition_check": normalized["condition_check"],
        "result": normalized,
        "planner_status": "analysis_complete" if not missing else "need_more_information",
    }


def planner_validation(state: State) -> str:
    """조건 분석 노드가 계산한 상태를 기준으로 분기한다."""
    return "OK" if state.condition_check == "OK" else "NO"


async def planner_addtional_query(state: State) -> dict[str, Any]:
    """누락/모호한 항목만 별도 질문 노드에서 사용자용 문장으로 만든다."""
    missing = state.result.get("확인필요", [])
    if not missing:
        missing = ["여행 조건을 조금 더 구체적으로 알려주세요."]

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "여행 플래너의 추가 질문 담당자다. 확인필요 항목만 쉬운 한국어 질문으로 바꾼다. "
            "이미 확인된 조건은 반복하지 않는다. JSON 객체 {{\"질문\": [\"질문\"]}}만 반환한다."
        ),
        ("human", "분석결과: {analysis}\n확인필요: {missing}"),
    ])
    try:
        model = ChatOpenAI(model="gpt-5.5", temperature=0)
        response = await (prompt | model).ainvoke({
            "analysis": json.dumps(_analysis_result(state), ensure_ascii=False),
            "missing": json.dumps(missing, ensure_ascii=False),
        })
        questions = _parse_json_content(response.content).get("질문", missing)
        if not isinstance(questions, list):
            questions = [str(questions)]
    except Exception:
        questions = missing

    question_list = [str(item) for item in questions]
    # LangGraph 업데이트 응답은 노드 이름(additional_query) 아래에
    # 이 노드가 반환한 dict를 그대로 담으므로 result 중첩 구조를 유지한다.
    return {
        "result": {
            "result": {
                "condition_check": "NO",
                "질문": question_list,
            }
        },
        "additional_check": "NO",
        "planner_status": "need_more_information",
    }


# ---------------------------------------------------------------------------
# 4. ML Agent
# ---------------------------------------------------------------------------

def planner_ml_input(state: State) -> dict[str, Any]:
    """분석 결과를 기존 ML 입력 매퍼로 전달한다. 매핑 실패는 검색 흐름을 막지 않는다."""
    try:
        from assets.ml.ml_input_mapper import build_ml_input
        mapped = build_ml_input(_analysis_result(state))
        return {
            "ml_features": _json_safe(mapped.get("ml_features", {})),
            "ml_input_quality": str(mapped.get("input_quality", "missing")),
            "ml_warning": str(mapped.get("warning", "")),
            "ml_status": "input_ready" if mapped.get("input_quality") == "complete" else "skipped_insufficient_input",
        }
    except Exception as exc:
        return {
            "ml_features": {},
            "ml_input_quality": "missing",
            "ml_warning": f"ML 입력 매핑 생략: {type(exc).__name__}",
            "ml_status": "skipped",
        }


def planner_ml(state: State) -> dict[str, Any]:
    """저장된 RandomForest 모델로 방문 유형 점수를 예측한다."""
    if state.ml_input_quality != "complete":
        return {"ml_scores": {}, "ml_status": "skipped_insufficient_input", "planner_status": "preparing_search"}
    try:
        from assets.ml.predict_model import predict_type_scores
        scores = predict_type_scores(state.ml_features)
        return {
            "ml_scores": _json_safe(scores) if isinstance(scores, dict) else {},
            "ml_status": "completed",
            "planner_status": "preparing_search",
        }
    except Exception as exc:
        return {
            "ml_scores": {},
            "ml_status": "unavailable",
            "ml_warning": (state.ml_warning + f" | ML 예측 생략: {type(exc).__name__}").strip(" |"),
            "planner_status": "preparing_search",
        }


# ---------------------------------------------------------------------------
# 5. 사용자 선호(CF/CBF) 및 Elasticsearch 검색
# ---------------------------------------------------------------------------

def _load_user_preferences(user_code: Optional[str]) -> list[dict[str, Any]]:
    """직접 여행지 북마크와 PLAN/REVIEW 게시글에 연결된 여행지를 중복 없이 조회한다."""
    if not user_code:
        return []
    try:
        from sqlalchemy import text
        from sqlmodel import Session
        from router.travel_router import engine

        sql = text("""
            SELECT DISTINCT
                tp.place_code, tp.place_title, tp.place_region,
                tp.place_content, tp.place_address,
                tp.place_longitude, tp.place_latitude,
                tp.place_content_type_id
            FROM travel_places tp
            WHERE tp.place_private = 0
              AND (
                tp.place_code IN (
                    SELECT tb.place_code
                    FROM travel_bookmarks tb
                    WHERE tb.user_code = :user_code
                )
                OR tp.place_code IN (
                    SELECT ts.place_code
                    FROM board_bookmarks bb
                    JOIN board_posts bp ON bp.board_code = bb.board_code
                    JOIN travel_schedules ts ON ts.plan_code = bp.plan_code
                    WHERE bb.user_code = :user_code
                      AND bp.board_private = 0
                      AND bp.board_type IN ('PLAN', 'REVIEW')
                      AND ts.place_code IS NOT NULL
                )
              )
            LIMIT 100
        """)
        with Session(engine) as session:
            rows = session.execute(sql, {"user_code": user_code}).mappings().all()
        return [_safe_place(dict(row)) for row in rows]
    except Exception:
        return []


def _load_cf_candidates(user_code: Optional[str]) -> list[dict[str, Any]]:
    """북마크가 겹치는 다른 사용자가 저장한 미저장 여행지를 CF 후보로 조회한다."""
    if not user_code:
        return []
    try:
        from sqlalchemy import text
        from sqlmodel import Session
        from router.travel_router import engine

        sql = text("""
            WITH preferences AS (
                SELECT user_code, place_code
                FROM travel_bookmarks
                UNION
                SELECT bb.user_code, ts.place_code
                FROM board_bookmarks bb
                JOIN board_posts bp ON bp.board_code = bb.board_code
                JOIN travel_schedules ts ON ts.plan_code = bp.plan_code
                WHERE bp.board_private = 0
                  AND bp.board_type IN ('PLAN', 'REVIEW')
                  AND ts.place_code IS NOT NULL
            ),
            similar_users AS (
                SELECT other.user_code, COUNT(DISTINCT other.place_code) AS overlap_count
                FROM preferences mine
                JOIN preferences other ON other.place_code = mine.place_code
                WHERE mine.user_code = :user_code
                  AND other.user_code <> :user_code
                GROUP BY other.user_code
                ORDER BY overlap_count DESC
                LIMIT 30
            )
            SELECT
                tp.place_code, tp.place_title, tp.place_region,
                tp.place_content, tp.place_address, tp.place_image,
                tp.place_longitude, tp.place_latitude,
                tp.place_content_id, tp.place_content_type_id,
                COUNT(DISTINCT su.user_code) AS cf_score
            FROM similar_users su
            JOIN preferences rec ON rec.user_code = su.user_code
            JOIN travel_places tp ON tp.place_code = rec.place_code
            WHERE tp.place_private = 0
              AND rec.place_code NOT IN (
                  SELECT place_code FROM preferences WHERE user_code = :user_code
              )
            GROUP BY
                tp.place_code, tp.place_title, tp.place_region,
                tp.place_content, tp.place_address, tp.place_image,
                tp.place_longitude, tp.place_latitude,
                tp.place_content_id, tp.place_content_type_id
            ORDER BY cf_score DESC
            LIMIT 20
        """)
        with Session(engine) as session:
            rows = session.execute(sql, {"user_code": user_code}).mappings().all()
        results = []
        for row in rows:
            item = _safe_place(dict(row))
            item["recommendation_source"] = "CF"
            results.append(item)
        return results
    except Exception:
        return []



def _load_forced_place(place_code: Any) -> Optional[dict[str, Any]]:
    """여행지 상세/목록에서 전달된 place_code를 공개 여행지 DB에서 확인한다."""
    try:
        code = int(place_code)
    except (TypeError, ValueError):
        return None
    try:
        from sqlalchemy import text
        from sqlmodel import Session
        from router.travel_router import engine
        sql = text("""
            SELECT place_code, place_title, place_region, place_content,
                   place_address, place_image, place_longitude, place_latitude,
                   place_content_id, place_content_type_id
            FROM travel_places
            WHERE place_code = :place_code AND place_private = 0
            LIMIT 1
        """)
        with Session(engine) as session:
            row = session.execute(sql, {"place_code": code}).mappings().first()
        return _safe_place(dict(row)) if row else None
    except Exception:
        return None


def _personalized_cbf(interests: str, region: Optional[str], user_code: Optional[str] = None) -> list[dict[str, Any]]:
    """명시 관심사와 저장한 선호 장소명을 검색 질의로 구성하는 콘텐츠 기반 추천."""
    preferences = _load_user_preferences(user_code)
    preference_terms = [str(item.get("place_title")) for item in preferences[:5] if item.get("place_title")]
    interest_terms = [part.strip() for part in re.split(r"[,;/]", interests or "") if part.strip()]
    query = " ".join(dict.fromkeys(interest_terms + preference_terms))
    if not query:
        return []
    try:
        from router.travel_router import travel_hybrid_search
        response = travel_hybrid_search(
            keyword=query[:200], region=region, content_type=None,
            page=1, candidate_size=50,
        )
        places = []
        seen = set()
        for raw in response.get("result", []):
            item = _safe_place(dict(raw))
            code = item.get("place_code")
            if not code or str(code) in seen:
                continue
            seen.add(str(code))
            item["recommendation_source"] = "CBF"
            places.append(item)
        return places[:20]
    except Exception:
        return []


def planner_search_condition(state: State) -> dict[str, Any]:
    """검색 키워드와 지역을 정리한다. ML 코드와 TourAPI contentTypeId를 혼동하지 않는다."""
    analysis = _analysis_result(state)
    interests = analysis.get("관심사", [])
    interest_text = " ".join(str(x) for x in interests) if isinstance(interests, list) else str(interests or "")
    destination = _clean_text(analysis.get("목적지"))
    purpose = _clean_text(analysis.get("여행목적"))

    # 목적지가 미정이면 관심사·여행목적을 중심으로 전국 검색을 수행한다.
    query_parts = [x for x in (destination, interest_text, purpose) if x]
    query = " ".join(query_parts) or "국내 여행지 추천"

    return {
        "search_condition": {
            "query": query,
            "destination": destination,
            "region": None,
            "start_date": analysis.get("여행시작일"),
            "end_date": analysis.get("여행종료일"),
            "people": analysis.get("여행인원"),
            "budget": analysis.get("예산", {}),
            "transport": analysis.get("교통조건", {}),
            "accommodation": analysis.get("숙박조건", {}),
            "interests": interests,
            "purpose": purpose,
            "movement": analysis.get("이동수단"),
            "ml_scores": state.ml_scores,
            "destination_unspecified": destination is None,
        },
        "planner_status": "search_condition_ready",
    }


def planner_search_handoff(state: State) -> dict[str, Any]:
    """기존 Elasticsearch 검색을 재사용하고, 목적지 미정이면 유형별 전국 검색을 합친다."""
    condition = state.search_condition
    preferences = _load_user_preferences(state.user_code)
    cf_candidates = _load_cf_candidates(state.user_code)

    preference_terms = [str(x.get("place_title")) for x in preferences[:3] if x.get("place_title")]
    base_query = " ".join(x for x in (condition.get("query", "국내 여행지 추천"), " ".join(preference_terms)) if x).strip()
    request_data = {
        "query": base_query,
        "region": condition.get("region"),
        "content_type": None,
        "candidate_size": 50,
        "public_only": True,
    }

    candidates: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []
    search_status = "unavailable"
    try:
        from router.travel_router import travel_hybrid_search

        # 목적지가 미정이면 자연/문화/레저 유형을 나누어 검색해 지역 편중을 줄인다.
        if condition.get("destination_unspecified"):
            search_jobs = [
                (base_query + " 자연관광지 휴양림 산 바다", 12),
                (base_query + " 박물관 미술관 문화시설", 14),
                (base_query + " 레저 스포츠 체험", 28),
            ]
        else:
            search_jobs = [(base_query, None)]

        for keyword, content_type in search_jobs:
            result = travel_hybrid_search(
                keyword=keyword[:200],
                region=request_data["region"],
                content_type=content_type,
                page=1,
                candidate_size=request_data["candidate_size"],
            )
            for place in result.get("result", []):
                safe = _safe_place(dict(place))
                code = safe.get("place_code")
                if code:
                    safe["recommendation_source"] = "CBF/RRF"
                    candidates[str(code)] = safe
        search_status = "completed" if candidates else "no_results"
    except Exception as exc:
        warnings.append(f"Elasticsearch 검색 실패: {type(exc).__name__}")
        search_status = "unavailable"

    for place in cf_candidates:
        code = place.get("place_code")
        if code and str(code) not in candidates:
            candidates[str(code)] = place

    # 여행지 상세/목록에서 넘어온 장소는 검색 결과와 무관하게 후보에 반드시 포함한다.
    forced_place = _load_forced_place(state.question.get("place_code"))
    if forced_place and forced_place.get("place_code"):
        forced_place["recommendation_source"] = "USER_SELECTED"
        candidates[str(forced_place["place_code"])] = forced_place
        search_status = "completed"

    merged = list(candidates.values())
    merged.sort(
        key=lambda x: (
            0 if x.get("recommendation_source") == "USER_SELECTED" else (1 if x.get("recommendation_source") == "CBF/RRF" else 2),
            -(x.get("cf_score") or 0),
            -(x.get("rrf_score") or 0),
            x.get("place_title") or "",
        )
    )
    return {
        "user_preference_places": preferences,
        "cf_candidates": cf_candidates,
        "search_request": request_data,
        "place_candidates": merged[:60],
        "search_status": search_status if merged else ("no_results" if search_status == "completed" else search_status),
        "search_warning": " / ".join(warnings),
        "planner_status": "search_completed" if merged else "search_unavailable_or_empty",
    }


def planner_region_recommendation(state: State) -> dict[str, Any]:
    """목적지가 미정이면 검색 후보를 지역별로 묶어 상위 세 지역을 고른다."""
    if _clean_text(_analysis_result(state).get("목적지")):
        return {"region_recommendations": []}

    grouped: dict[str, dict[str, Any]] = {}
    for place in state.place_candidates:
        region = _clean_text(place.get("place_region"))
        if not region:
            continue
        item = grouped.setdefault(region, {"region": region, "count": 0, "score": 0.0})
        item["count"] += 1
        item["score"] += float(place.get("rrf_score") or 0) + float(place.get("cf_score") or 0)

    recommendations = sorted(
        grouped.values(),
        key=lambda item: (item["count"], item["score"], item["region"]),
        reverse=True,
    )[:3]
    return {"region_recommendations": recommendations}


# ---------------------------------------------------------------------------
# 6. KMA 날씨 조회
# ---------------------------------------------------------------------------

def _kma_base_datetime(now: Optional[datetime] = None) -> tuple[str, str]:
    """단기예보 발표 시각(02/05/08/11/14/17/20/23시) 중 최신 값을 선택한다."""
    now = now or datetime.now()
    slots = [2, 5, 8, 11, 14, 17, 20, 23]
    available = [hour for hour in slots if now.hour > hour or (now.hour == hour and now.minute >= 10)]
    if available:
        return now.strftime("%Y%m%d"), f"{available[-1]:02d}00"
    previous_day = now.date() - timedelta(days=1)
    return previous_day.strftime("%Y%m%d"), "2300"


def _mid_region_code(region: Any, location_text: Any = "") -> Optional[str]:
    """여행지 광역지역명을 기상청 중기예보 regId로 바꾼다."""
    name = str(region or "").replace(" ", "")
    location = str(location_text or "").replace(" ", "")
    east_gangwon = ("강릉", "동해", "속초", "삼척", "고성", "양양", "태백")
    west_gangwon = ("춘천", "원주", "홍천", "횡성", "영월", "평창", "정선", "철원", "화천", "양구", "인제")
    if name.startswith("강원") or any(city in name or city in location for city in east_gangwon + west_gangwon):
        if "영동" in name or any(city in name or city in location for city in east_gangwon):
            return "11D20000"
        if "영서" in name or any(city in name or city in location for city in west_gangwon):
            return "11D10000"
        # 광역명만 있고 영서/영동을 구분할 정보가 없으면 임의로 지역 코드를 선택하지 않는다.
        return None
    mapping = {
        "서울": "11B00000", "서울특별시": "11B00000", "인천": "11B00000", "인천광역시": "11B00000",
        "경기도": "11B00000", "경기": "11B00000",
        "강원영서": "11D10000", "강원영동": "11D20000",
        "대전": "11C10000", "대전광역시": "11C10000", "세종": "11C10000", "세종특별자치시": "11C10000",
        "충청남도": "11C10000", "충남": "11C10000", "충청북도": "11C20000", "충북": "11C20000",
        "광주": "11F20000", "광주광역시": "11F20000", "전라남도": "11F20000", "전남": "11F20000",
        "전라북도": "11F10000", "전북": "11F10000", "전북특별자치도": "11F10000",
        "대구": "11H10000", "대구광역시": "11H10000", "경상북도": "11H10000", "경북": "11H10000",
        "부산": "11H20000", "부산광역시": "11H20000", "울산": "11H20000", "울산광역시": "11H20000",
        "경상남도": "11H20000", "경남": "11H20000", "제주": "11G00000", "제주특별자치도": "11G00000",
    }
    if name in mapping:
        return mapping[name]
    # 시/군/구 형태로 place_region이 저장된 경우 광역명 접두어로 판단한다.
    for prefix, code in (
        ("서울", "11B00000"), ("인천", "11B00000"), ("경기", "11B00000"),
        ("대전", "11C10000"), ("세종", "11C10000"),
        ("충남", "11C10000"), ("충북", "11C20000"), ("광주", "11F20000"),
        ("전남", "11F20000"), ("전북", "11F10000"), ("대구", "11H10000"),
        ("경북", "11H10000"), ("부산", "11H20000"), ("울산", "11H20000"),
        ("경남", "11H20000"), ("제주", "11G00000"),
    ):
        if name.startswith(prefix):
            return code
    return None


def _kma_mid_base_datetime(now: Optional[datetime] = None) -> str:
    """중기예보 발표 시각 06시/18시 중 가장 최근 발표 시각을 만든다."""
    now = now or datetime.now()
    if now.hour >= 18:
        return now.strftime("%Y%m%d") + "1800"
    if now.hour >= 6:
        return now.strftime("%Y%m%d") + "0600"
    return (now.date() - timedelta(days=1)).strftime("%Y%m%d") + "1800"


def _get_kma_mid_forecast(target_date: date, region: Any, location_text: Any = "") -> dict[str, Any]:
    """4~10일 뒤 예보를 기상청 중기육상·중기기온 API로 조회한다."""
    try:
        from config import SERVICE_KEY
        if not SERVICE_KEY:
            return {"status": "unavailable", "reason": "기상청 서비스 키가 설정되지 않았습니다."}
        reg_id = _mid_region_code(region, location_text)
        if not reg_id:
            return {"status": "unavailable", "reason": f"중기예보 지역 코드를 확인할 수 없습니다: {region}"}

        tm_fc = _kma_mid_base_datetime()
        common = {
            "ServiceKey": SERVICE_KEY, "pageNo": 1, "numOfRows": 10,
            "dataType": "JSON", "regId": reg_id, "tmFc": tm_fc,
        }
        land_response = requests.get(
            "https://apis.data.go.kr/1360000/MidFcstInfoService/getMidLandFcst",
            params=common, timeout=10,
        )
        land_response.raise_for_status()
        land_items = land_response.json().get("response", {}).get("body", {}).get("items", {}).get("item", [])

        temp_response = requests.get(
            "https://apis.data.go.kr/1360000/MidFcstInfoService/getMidTa",
            params=common, timeout=10,
        )
        temp_response.raise_for_status()
        temp_items = temp_response.json().get("response", {}).get("body", {}).get("items", {}).get("item", [])
        if not land_items or not temp_items:
            return {"status": "unavailable", "reason": "중기예보 응답 항목이 없습니다."}

        land = land_items[0]
        temp = temp_items[0]
        offset = (target_date - date.today()).days
        day_key = min(10, max(3, offset))
        suffix = f"{day_key}"
        forecast = {
            "weather_am": land.get(f"wf{suffix}Am"),
            "weather_pm": land.get(f"wf{suffix}Pm"),
            "rain_probability_am": land.get(f"rnSt{suffix}Am"),
            "rain_probability_pm": land.get(f"rnSt{suffix}Pm"),
            "min_temperature": temp.get(f"taMin{suffix}"),
            "max_temperature": temp.get(f"taMax{suffix}"),
        }
        return {
            "status": "completed", "forecast_type": "mid_term",
            "target_date": target_date.isoformat(), "region": region,
            "region_code": reg_id, "forecast": forecast,
        }
    except Exception as exc:
        return {"status": "unavailable", "reason": f"중기예보 조회 실패: {type(exc).__name__}"}


def _get_kma_forecast(longitude: Any, latitude: Any, target_date: Any, region: Any = None, location_text: Any = "") -> dict[str, Any]:
    """여행 날짜에 따라 단기예보(0~3일) 또는 중기예보(4~10일)를 조회한다."""
    try:
        target = date.fromisoformat(str(target_date))
        offset = (target - date.today()).days
        if offset < 0:
            return {"status": "out_of_range", "reason": "과거 날짜는 예보를 조회할 수 없습니다."}
        if offset > 10:
            return {"status": "out_of_range", "reason": "기상청 예보 가능 기간(최대 10일)을 벗어났습니다."}
        if offset >= 4:
            return _get_kma_mid_forecast(target, region, location_text)

        from config import APIHUB_AUTH_KEY, SERVICE_KEY
        if not APIHUB_AUTH_KEY or not SERVICE_KEY:
            return {"status": "unavailable", "reason": "기상청 API 키가 설정되지 않았습니다."}

        axis = requests.get(
            "https://apihub.kma.go.kr/api/typ01/cgi-bin/url/nph-dfs_xy_lonlat",
            params={"lon": longitude, "lat": latitude, "help": 0, "authKey": APIHUB_AUTH_KEY, "disp": 3},
            timeout=8,
        )
        axis.raise_for_status()
        axis_data = axis.json()
        nx = axis_data["data"][0]["X"]
        ny = axis_data["data"][0]["Y"]

        base_date, base_time = _kma_base_datetime()
        response = requests.get(
            "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst",
            params={
                "ServiceKey": SERVICE_KEY, "pageNo": 1, "numOfRows": 1000,
                "dataType": "JSON", "base_date": base_date, "base_time": base_time,
                "nx": nx, "ny": ny,
            }, timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        items = payload.get("response", {}).get("body", {}).get("items", {}).get("item", [])
        selected = [
            item for item in items
            if str(item.get("fcstDate")) == target.strftime("%Y%m%d")
            and str(item.get("fcstTime")) in {"0900", "1200", "1500", "1800"}
            and item.get("category") in {"TMP", "SKY", "PTY", "POP", "TMN", "TMX"}
        ]
        if not selected:
            return {"status": "unavailable", "reason": "해당 날짜의 단기예보 항목이 응답에 없습니다."}

        forecast = {}
        for item in selected:
            forecast.setdefault(item["fcstTime"], {})[item["category"]] = item["fcstValue"]
        return {
            "status": "completed", "forecast_type": "short_term",
            "target_date": target.isoformat(), "grid": {"nx": nx, "ny": ny},
            "forecast": forecast,
        }
    except Exception as exc:
        return {"status": "unavailable", "reason": f"단기예보 조회 실패: {type(exc).__name__}"}


def _is_bad_weather(weather: dict[str, Any]) -> bool:
    """강수 형태/확률을 보고 실내 대체지를 함께 제안할지 판단한다."""
    if weather.get("status") != "completed":
        return False
    forecast = weather.get("forecast", {})
    if "weather_am" in forecast or "weather_pm" in forecast:
        descriptions = " ".join(str(forecast.get(key) or "") for key in ("weather_am", "weather_pm"))
        rain = max([int(v) for v in (forecast.get("rain_probability_am"), forecast.get("rain_probability_pm")) if str(v).isdigit()] or [0])
        return rain >= 60 or any(word in descriptions for word in ("비", "눈", "소나기", "강수"))
    for values in forecast.values():
        if not isinstance(values, dict):
            continue
        pty = str(values.get("PTY", "0"))
        pop = int(values.get("POP", 0) or 0) if str(values.get("POP", "0")).isdigit() else 0
        if pty not in {"0", "없음", "None"} or pop >= 60:
            return True
    return False


def _search_indoor_alternatives(region: str) -> list[dict[str, Any]]:
    """악천후 지역에서 실내 비중이 높은 문화시설 후보를 검색한다."""
    try:
        from router.travel_router import travel_hybrid_search
        alternatives_by_code: dict[str, dict[str, Any]] = {}
        for keyword, content_type in (
            ("박물관 미술관 전시관 실내 체험 문화시설", 14),
            ("실내 쇼핑몰 아울렛 복합문화공간", 38),
            ("실내 식당 음식점", 39),
        ):
            result = travel_hybrid_search(
                keyword=keyword, region=region, content_type=content_type,
                page=1, candidate_size=50,
            )
            for place in result.get("result", []):
                safe = _safe_place(dict(place))
                if safe.get("place_code"):
                    safe["recommendation_source"] = "WEATHER_ALTERNATIVE"
                    alternatives_by_code[str(safe["place_code"])] = safe
        return list(alternatives_by_code.values())
    except Exception:
        return []


def planner_weather_handoff(state: State) -> dict[str, Any]:
    """목적지 또는 추천 지역별 날씨를 조회하고 악천후면 실내 대체지를 추가한다."""
    target_date = state.search_condition.get("start_date")
    targets: list[tuple[str, dict[str, Any]]] = []
    if state.region_recommendations:
        for recommendation in state.region_recommendations:
            region = recommendation.get("region")
            place = next((item for item in state.place_candidates if item.get("place_region") == region and item.get("place_longitude") is not None and item.get("place_latitude") is not None), None)
            if place:
                targets.append((str(region), place))
    else:
        place = next((item for item in state.place_candidates if item.get("place_longitude") is not None and item.get("place_latitude") is not None), None)
        if place:
            targets.append((str(place.get("place_region") or ""), place))

    if not targets:
        unavailable = {"status": "unavailable", "reason": "날씨 조회에 사용할 좌표가 있는 후보가 없습니다."}
        return {
            "weather_request": {"travel_date": target_date, "targets": []},
            "weather_result": unavailable, "weather_results": [],
            "weather_alternatives": [], "weather_status": "unavailable",
            "planner_status": "weather_unavailable",
        }

    results = []
    alternatives_by_code: dict[str, dict[str, Any]] = {}
    for region, place in targets:
        weather = _get_kma_forecast(
            place.get("place_longitude"), place.get("place_latitude"), target_date, region,
            f"{place.get('place_title') or ''} {place.get('place_address') or ''}",
        )
        results.append({
            "region": region, "place_code": place.get("place_code"),
            "place_title": place.get("place_title"), "weather": weather,
        })
        if _is_bad_weather(weather):
            for alternative in _search_indoor_alternatives(region):
                code = alternative.get("place_code")
                if code:
                    alternatives_by_code[str(code)] = alternative

    weather_statuses = [item["weather"].get("status") for item in results]
    overall_status = "completed" if all(status == "completed" for status in weather_statuses) else ("partial" if any(status == "completed" for status in weather_statuses) else "unavailable")
    alternatives = list(alternatives_by_code.values())
    existing_codes = {str(item.get("place_code")) for item in state.place_candidates if item.get("place_code") is not None}
    merged_candidates = list(state.place_candidates) + [item for item in alternatives if str(item.get("place_code")) not in existing_codes]

    return {
        "weather_request": {"travel_date": target_date, "targets": [{"region": r, "place_code": p.get("place_code")} for r, p in targets]},
        "weather_result": {"status": overall_status, "by_region": results, "reason": "악천후 지역에는 실내 대체 후보를 추가했습니다." if alternatives else ""},
        "weather_results": results,
        "weather_alternatives": alternatives,
        "place_candidates": merged_candidates[:80],
        "weather_status": overall_status,
        "planner_status": "weather_checked" if overall_status != "unavailable" else "weather_unavailable",
    }


# ---------------------------------------------------------------------------
# 7. Planner 및 Reviewer
# ---------------------------------------------------------------------------

async def planner_generate(state: State) -> dict[str, Any]:
    """검색 후보만 사용해 최대 3개 일정을 만든다. 목적지 미정이면 지역별 옵션으로 분리한다."""
    candidates = state.place_candidates
    if not candidates:
        return {"plan_options": [], "planner_status": "no_candidates"}

    analysis = _analysis_result(state)
    try:
        start_date = date.fromisoformat(str(analysis.get("여행시작일")))
        end_date = date.fromisoformat(str(analysis.get("여행종료일")))
        day_count = max(1, min((end_date - start_date).days + 1, 7))
    except Exception:
        day_count = 1

    destination_fixed = bool(_clean_text(analysis.get("목적지")))
    region_groups: list[tuple[Optional[str], list[dict[str, Any]]]] = []
    if not destination_fixed and state.region_recommendations:
        for item in state.region_recommendations[:3]:
            region = item.get("region")
            region_places = [place for place in candidates if place.get("place_region") == region]
            if region_places:
                region_groups.append((str(region), region_places))
    if not region_groups:
        region_groups = [(None, candidates)]

    # 한 번의 LLM 호출에서 지역별 추천안을 생성하되, 옵션마다 해당 지역 후보만 전달한다.
    groups_payload = []
    candidate_map: dict[str, dict[str, Any]] = {}
    for region, group in region_groups:
        payload = []
        for item in group:
            code = item.get("place_code")
            if code is None:
                continue
            candidate_map[str(code)] = item
            payload.append({
                "place_code": code, "place_title": item.get("place_title"),
                "place_region": item.get("place_region"), "place_address": item.get("place_address"),
                "place_content": item.get("place_content") or item.get("place_info"),
                "recommendation_source": item.get("recommendation_source"),
            })
        groups_payload.append({"region": region, "candidates": payload[:20]})

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "너는 여행 일정 구성 담당자다. JSON 객체만 반환한다. "
            "형식은 {{\"options\":[{{\"title\":\"...\",\"theme\":\"...\",\"destination_region\":\"지역명 또는 null\",\"days\":[{{\"day\":1,\"places\":[{{\"place_code\":\"후보코드\",\"time_slot\":\"오전/점심 이후/오후\",\"start_time\":\"09:00\",\"end_time\":\"10:30\",\"budget_estimate\":15000,\"reason\":\"...\"}}]}}]}}]}} 이다. "
            "가능하면 정확히 3개 옵션을 만든다. 목적지가 지정된 경우 같은 목적지 안에서 서로 다른 여행 테마와 방문 장소 조합/순서로 3개 옵션을 만든다. "
            "예: 핵심 명소 중심, 여유로운 일정, 체험·문화 중심. 각 옵션의 장소 구성이 가능한 한 겹치지 않게 한다. "
            "목적지가 미정이면 제공된 각 region 후보군에서 지역별 옵션을 하나씩 만든다. "
            "옵션에 지정된 지역 외의 장소를 섞지 않는다. 제공된 후보의 place_code만 사용한다. "
            "후보에 없는 장소를 만들지 않는다. 실제 영업시간, 이동시간, 예약 가능 여부를 지어내지 않는다. "
            "각 방문지마다 일정 초안용 start_time/end_time을 HH:MM 형식으로 제안하고, 시간은 08:00~21:00 범위에서 겹치지 않게 배치한다. "
            "각 방문지의 입장료·체험비 등 현장 지출 예산을 budget_estimate 정수(원)로 추정한다. "
            "근거가 없거나 무료 개방 장소이면 0 또는 null을 사용하고, 교통·숙박·전체 식비를 포함하지 않는다. "
            "비·눈·강수확률이 높은 지역은 WEATHER_ALTERNATIVE 후보를 우선 배치한다. "
            "각 옵션은 여행 날짜 수에 맞춰 구성하되, 후보가 부족하면 가능한 만큼만 배치한다. "
            "recommendation_source가 USER_SELECTED인 장소가 있으면 그 장소를 모든 옵션의 필수 방문지로 포함한다."
        ),
        ("human", "여행 조건: {analysis}\n여행 일수: {days}\n지역별 후보: {groups}\n필수 방문지: {anchor}\n날씨: {weather}"),
    ])
    raw_options = []
    try:
        model = ChatOpenAI(model="gpt-5.5", temperature=0)
        response = await (prompt | model).ainvoke({
            "analysis": json.dumps(analysis, ensure_ascii=False),
            "days": day_count,
            "groups": json.dumps(groups_payload, ensure_ascii=False),
            "weather": json.dumps(state.weather_result, ensure_ascii=False),
            "anchor": json.dumps([item for item in candidates if item.get("recommendation_source") == "USER_SELECTED"], ensure_ascii=False),
        })
        raw_options = _parse_json_content(response.content).get("options", [])
        if not isinstance(raw_options, list):
            raw_options = []
    except Exception:
        raw_options = []

    options: list[dict[str, Any]] = []
    for option_index, raw in enumerate(raw_options[:3], start=1):
        if not isinstance(raw, dict):
            continue
        requested_region = _clean_text(raw.get("destination_region"))
        if not destination_fixed and region_groups[0][0] is not None:
            valid_regions = {region for region, _ in region_groups}
            if requested_region not in valid_regions:
                requested_region = region_groups[min(option_index - 1, len(region_groups) - 1)][0]
            # 동일 지역 옵션이 중복 생성되면 건너뛰고 아래 보완 단계에서 누락 지역을 채운다.
            if any(option.get("destination_region") == requested_region for option in options):
                continue
            group_codes = {str(item.get("place_code")) for item in candidate_map.values() if item.get("place_region") == requested_region}
        else:
            group_codes = set(candidate_map)

        days = []
        for day in raw.get("days", []):
            if not isinstance(day, dict):
                continue
            stops = []
            for stop in day.get("places", []):
                code = str(stop.get("place_code", ""))
                trusted = candidate_map.get(code)
                if not trusted or code not in group_codes:
                    continue
                stops.append({
                    "place_code": trusted.get("place_code"), "place_title": trusted.get("place_title"),
                    "place_region": trusted.get("place_region"), "place_address": trusted.get("place_address"),
                    "place_image": trusted.get("place_image"),
                    "place_longitude": trusted.get("place_longitude"), "place_latitude": trusted.get("place_latitude"),
                    "recommendation_source": trusted.get("recommendation_source"),
                    "time_slot": str(stop.get("time_slot") or "방문 시간 미정"),
                    "start_time": str(stop.get("start_time") or "").strip(),
                    "end_time": str(stop.get("end_time") or "").strip(),
                    "budget_estimate": stop.get("budget_estimate"),
                    "reason": str(stop.get("reason") or ""),
                })
            if stops:
                days.append({"day": day.get("day", len(days) + 1), "places": stops})
        if days:
            options.append({
                "option_id": option_index, "title": str(raw.get("title") or f"추천 일정 {option_index}"),
                "theme": str(raw.get("theme") or ""), "destination_region": requested_region,
                "days": days,
            })

    # 목적지가 미정이면 누락된 지역을 보완한다. 목적지가 지정된 경우에도
    # LLM이 1~2개만 반환하면 같은 목적지의 다른 후보 조합으로 최대 3개까지 보완한다.
    if not destination_fixed and region_groups[0][0] is not None:
        existing_regions = {option.get("destination_region") for option in options}
        missing_groups = [(region, group) for region, group in region_groups if region not in existing_regions]
    else:
        # 고정 목적지는 하나의 후보군을 여러 테마로 구성할 수 있도록 필요한 만큼 반복한다.
        missing_groups = [(region_groups[0][0], region_groups[0][1])] * max(0, 3 - len(options))

    fallback_themes = ["핵심 명소 중심", "다양한 장소 탐방", "여유로운 동선"]
    for region, group in missing_groups:
        if len(options) >= 3:
            break
        usable = [item for item in group if item.get("place_code")]
        if not usable:
            continue

        # 옵션마다 장소 순서/조합을 달리한다. 후보 자체는 검색 결과만 사용하며
        # 후보가 1개뿐인 경우처럼 실질적으로 다른 일정을 만들 수 없으면 중복 생성하지 않는다.
        variant_index = len(options)
        n = len(usable)
        if variant_index == 0:
            ordered = list(usable)
        elif variant_index == 1:
            shift = max(1, n // 3)
            ordered = usable[shift:] + usable[:shift]
        else:
            ordered = list(reversed(usable))

        # 이미 생성된 일정과 동일한 방문 순서라면 교차 배치 순서를 시도한다.
        def _signature(items: list[dict[str, Any]]) -> tuple[str, ...]:
            return tuple(str(item.get("place_code")) for item in items)
        existing_signatures = {
            tuple(str(stop.get("place_code")) for day in option.get("days", []) for stop in day.get("places", []))
            for option in options
        }
        if _signature(ordered) in existing_signatures and n > 1:
            ordered = usable[::2] + usable[1::2]
        if _signature(ordered) in existing_signatures and n > 1:
            ordered = usable[1:] + usable[:1]
        if _signature(ordered) in existing_signatures:
            continue

        per_day = max(1, (len(ordered) + day_count - 1) // day_count)
        days = []
        for day_index in range(day_count):
            day_places = ordered[day_index * per_day:(day_index + 1) * per_day]
            if not day_places:
                continue
            days.append({
                "day": day_index + 1,
                "places": [{
                    "place_code": item.get("place_code"), "place_title": item.get("place_title"),
                    "place_region": item.get("place_region"), "place_address": item.get("place_address"),
                    "place_image": item.get("place_image"), "place_longitude": item.get("place_longitude"),
                    "place_latitude": item.get("place_latitude"), "recommendation_source": item.get("recommendation_source"),
                    "time_slot": "방문 시간 미정",
                    "start_time": "",
                    "end_time": "",
                    "budget_estimate": None,
                    "reason": "검색된 여행지 후보입니다. 세부 동선과 운영 정보는 확인이 필요합니다.",
                } for item in day_places],
            })
        if not days:
            continue
        option_number = len(options) + 1
        theme = fallback_themes[min(option_number - 1, len(fallback_themes) - 1)]
        options.append({
            "option_id": option_number,
            "title": f"{region + ' ' if region else ''}{theme} 일정",
            "theme": theme, "destination_region": region, "days": days,
        })

    forced = next((item for item in candidates if item.get("recommendation_source") == "USER_SELECTED"), None)
    if forced:
        for option in options:
            all_codes = {
                str(stop.get("place_code"))
                for day in option.get("days", [])
                for stop in day.get("places", [])
            }
            if str(forced["place_code"]) not in all_codes:
                if not option.get("days"):
                    option["days"] = [{"day": 1, "places": []}]
                option["days"][0].setdefault("places", []).insert(0, {
                    "place_code": forced.get("place_code"),
                    "place_title": forced.get("place_title"),
                    "place_region": forced.get("place_region"),
                    "place_address": forced.get("place_address"),
                    "place_image": forced.get("place_image"),
                    "place_longitude": forced.get("place_longitude"),
                    "place_latitude": forced.get("place_latitude"),
                    "recommendation_source": "USER_SELECTED",
                    "time_slot": "방문 시간 미정",
                    "start_time": "",
                    "end_time": "",
                    "budget_estimate": None,
                    "reason": "사용자가 여행지 목록에서 직접 선택한 필수 방문지입니다.",
                })

    return {"plan_options": options[:3], "planner_status": "draft_created" if options else "no_plan"}


def planner_directions(state: State) -> dict[str, Any]:
    """이동수단에 따라 자동차 경로 API 또는 카카오맵 대중교통 길찾기 링크를 만든다.

    대중교통 상세 경로 API는 카카오모빌리티 제휴 API이므로,
    별도 제휴 자격이 없는 일반 프로젝트에서는 공식 카카오맵 링크로 연결한다.
    링크 생성은 경로 조회 완료를 의미하지 않는다.
    """
    movement = str(state.search_condition.get("movement") or "").strip()
    if movement not in {"자가용", "대중교통"}:
        return {"directions_result": {
            "status": "skipped",
            "reason": "이동수단이 자가용 또는 대중교통으로 지정되지 않아 길찾기를 생략했습니다.",
        }}

    options = state.plan_options
    all_routes = []

    # 대중교통은 제휴 API 대신 카카오맵 공식 길찾기 링크를 제공한다.
    if movement == "대중교통":
        for option in options:
            option_routes = []
            for day in option.get("days", []):
                stops = day.get("places", [])
                day_routes = []
                for index in range(len(stops) - 1):
                    origin = stops[index]
                    destination = stops[index + 1]
                    try:
                        o_lon, o_lat = float(origin.get("place_longitude")), float(origin.get("place_latitude"))
                        d_lon, d_lat = float(destination.get("place_longitude")), float(destination.get("place_latitude"))
                        if not (-180 <= o_lon <= 180 and -90 <= o_lat <= 90 and
                                -180 <= d_lon <= 180 and -90 <= d_lat <= 90):
                            raise ValueError("좌표 범위 오류")
                    except (TypeError, ValueError):
                        day_routes.append({
                            "status": "unavailable",
                            "reason": "장소 좌표가 올바르지 않아 대중교통 길찾기 링크를 만들 수 없습니다.",
                        })
                        continue

                    # 카카오맵 웹 길찾기 URL 규격: traffic = 대중교통.
                    origin_name = quote(str(origin.get("place_title") or "출발지"), safe="")
                    destination_name = quote(str(destination.get("place_title") or "도착지"), safe="")
                    transit_url = (
                        "https://map.kakao.com/link/by/traffic/"
                        f"{origin_name},{o_lat},{o_lon}/{destination_name},{d_lat},{d_lon}"
                    )
                    day_routes.append({
                        "status": "external_link",
                        "mode": "대중교통",
                        "origin": origin.get("place_title"),
                        "destination": destination.get("place_title"),
                        "transit_url": transit_url,
                        "message": "카카오맵에서 버스·지하철 경로와 환승 정보를 확인하세요.",
                    })
                day["directions"] = day_routes
                option_routes.extend(day_routes)
            all_routes.append({"option_id": option.get("option_id"), "routes": option_routes})

        link_count = sum(
            1 for item in all_routes for route in item["routes"]
            if route.get("status") == "external_link"
        )
        return {
            "plan_options": options,
            "directions_result": {
                "status": "external_link" if link_count else "unavailable",
                "mode": "대중교통",
                "link_count": link_count,
                "total_routes": sum(len(item["routes"]) for item in all_routes),
                "by_option": all_routes,
                "reason": None if link_count else "일정에 연속된 방문지가 없거나 좌표가 없어 링크를 만들지 못했습니다.",
                "notice": "대중교통의 실시간 경로·요금·환승 정보는 카카오맵에서 확인합니다. 이 화면은 경로 조회 결과를 직접 수신하지 않습니다.",
            },
        }

    # 자동차 길찾기는 카카오모빌리티 다중 경유지 API를 사용한다.
    # 공식 규격: POST /v1/waypoints/directions, JSON body의 origin/destination/waypoints.
    # KAKAO_MAP_API_KEY는 브라우저 JavaScript SDK용이므로 REST 인증에 사용하지 않는다.
    try:
        # config import 과정에서 프로젝트 .env가 로드되는 기존 구조를 유지한다.
        import config as _project_config  # noqa: F401
    except Exception:
        pass
    api_key = os.getenv("KAKAO_REST_API_KEY") or os.getenv("KAKAO_API_KEY")
    if not api_key:
        return {"directions_result": {
            "status": "unavailable",
            "reason": "서버 환경변수 KAKAO_REST_API_KEY(또는 기존 KAKAO_API_KEY)가 설정되지 않았습니다.",
        }}

    for option in options:
        option_routes = []
        for day in option.get("days", []):
            stops = day.get("places", [])
            # 하루 일정 전체를 하나의 다중 경유지 경로로 요청한다.
            if len(stops) < 2:
                day["directions"] = []
                continue
            if len(stops) > 32:  # 출발/도착 외 경유지는 최대 30개
                day_routes = [{
                    "status": "unavailable",
                    "reason": "하루 경유지가 30개를 초과해 경로를 조회할 수 없습니다.",
                }]
                day["directions"] = day_routes
                option_routes.extend(day_routes)
                continue

            def _route_point(place: dict[str, Any]) -> dict[str, Any]:
                longitude = float(place.get("place_longitude"))
                latitude = float(place.get("place_latitude"))
                if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
                    raise ValueError("좌표 범위 오류")
                return {
                    "name": str(place.get("place_title") or "여행지")[:100],
                    "x": longitude,  # X = 경도
                    "y": latitude,   # Y = 위도
                }

            try:
                origin = _route_point(stops[0])
                destination = _route_point(stops[-1])
                waypoints = [_route_point(place) for place in stops[1:-1]]
            except (TypeError, ValueError):
                day_routes = [{
                    "status": "unavailable",
                    "reason": "일부 여행지의 경도·위도 좌표가 없거나 올바르지 않습니다.",
                }]
                day["directions"] = day_routes
                option_routes.extend(day_routes)
                continue

            request_body = {
                "origin": origin,
                "destination": destination,
                "waypoints": waypoints,
                "priority": "RECOMMEND",
                "alternatives": False,
                "road_details": True,
                "summary": False,
            }
            try:
                response = requests.post(
                    "https://apis-navi.kakaomobility.com/v1/waypoints/directions",
                    headers={
                        "Authorization": f"KakaoAK {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=request_body,
                    timeout=15,
                )
                response.raise_for_status()
                payload = response.json()
                route = (payload.get("routes") or [{}])[0]
                if route.get("result_code") != 0:
                    day_routes = [{
                        "status": "unavailable",
                        "reason": route.get("result_msg") or "카카오모빌리티에서 경로를 찾지 못했습니다.",
                    }]
                else:
                    summary = route.get("summary") or {}
                    route_path = []
                    for section in route.get("sections") or []:
                        for road in section.get("roads") or []:
                            vertexes = road.get("vertexes") or []
                            for point_index in range(0, len(vertexes) - 1, 2):
                                try:
                                    longitude = float(vertexes[point_index])
                                    latitude = float(vertexes[point_index + 1])
                                except (TypeError, ValueError):
                                    continue
                                if -180 <= longitude <= 180 and -90 <= latitude <= 90:
                                    point = [longitude, latitude]
                                    if not route_path or route_path[-1] != point:
                                        route_path.append(point)
                    day_routes = [{
                        "status": "completed",
                        "mode": "자가용",
                        "origin": stops[0].get("place_title"),
                        "destination": stops[-1].get("place_title"),
                        "waypoints": [place.get("place_title") for place in stops[1:-1]],
                        "distance_m": summary.get("distance"),
                        "duration_sec": summary.get("duration"),
                        "taxi_fare": (summary.get("fare") or {}).get("taxi"),
                        "toll_fare": (summary.get("fare") or {}).get("toll"),
                        "path": route_path,
                        "section_count": len(route.get("sections") or []),
                    }]
            except requests.HTTPError as exc:
                status_code = exc.response.status_code if exc.response is not None else "unknown"
                day_routes = [{
                    "status": "unavailable",
                    "reason": f"카카오모빌리티 길찾기 HTTP 오류({status_code})",
                }]
            except requests.RequestException as exc:
                day_routes = [{
                    "status": "unavailable",
                    "reason": f"카카오모빌리티 길찾기 통신 오류: {type(exc).__name__}",
                }]
            except (ValueError, TypeError, KeyError) as exc:
                day_routes = [{
                    "status": "unavailable",
                    "reason": f"카카오모빌리티 응답을 처리하지 못했습니다: {type(exc).__name__}",
                }]

            day["directions"] = day_routes
            option_routes.extend(day_routes)
        all_routes.append({"option_id": option.get("option_id"), "routes": option_routes})

    completed = sum(
        1 for item in all_routes for route in item["routes"]
        if route.get("status") == "completed"
    )
    total = sum(len(item["routes"]) for item in all_routes)
    return {
        "plan_options": options,
        "directions_result": {
            "status": "completed" if total and completed == total else ("partial" if completed else "unavailable"),
            "mode": "자가용",
            "completed_routes": completed,
            "total_routes": total,
            "by_option": all_routes,
            "reason": None if completed else "좌표, REST API 인증 또는 경로 탐색 결과를 확인해 주세요.",
        },
    }


def planner_reviewer(state: State) -> dict[str, Any]:
    """후보 외 장소 사용 여부와 날짜/일정 구성 여부를 검사한다."""
    candidate_codes = {
        str(item.get("place_code")) for item in state.place_candidates
        if item.get("place_code") is not None
    }
    analysis = _analysis_result(state)
    budget = analysis.get("예산", {})
    try:
        date_range_valid = (
            date.fromisoformat(str(analysis.get("여행종료일")))
            >= date.fromisoformat(str(analysis.get("여행시작일")))
        )
    except Exception:
        date_range_valid = False

    try:
        expected_days = (
            date.fromisoformat(str(analysis.get("여행종료일")))
            - date.fromisoformat(str(analysis.get("여행시작일")))
        ).days + 1
    except Exception:
        expected_days = 0

    all_trip_days_represented = bool(state.plan_options) and all(
        {int(day.get("day", 0)) for day in option.get("days", []) if str(day.get("day", "")).isdigit()}
        == set(range(1, expected_days + 1))
        for option in state.plan_options
    )

    checks = {
        "conditions_analyzed": bool(analysis),
        "date_range_valid": date_range_valid,
        "budget_currency_present_when_amount_exists": (
            budget.get("금액") in (None, "", "미정")
            or budget.get("단위") not in (None, "", "미정")
        ),
        "search_completed": state.search_status == "completed" or bool(state.cf_candidates),
        "candidate_places_found": bool(candidate_codes),
        "weather_step_recorded": state.weather_status != "not_started",
        "plan_options_created": bool(state.plan_options),
        "all_trip_days_represented": all_trip_days_represented,
        "all_stops_from_candidates": all(
            str(stop.get("place_code")) in candidate_codes
            for option in state.plan_options
            for day in option.get("days", [])
            for stop in day.get("places", [])
        ),
    }
    passed = all(checks.values())
    return {
        "review_result": {
            "checks": checks,
            "passed": passed,
            "message": (
                "검색 후보에 포함된 장소만으로 일정 초안을 구성했습니다. 영업시간·이동시간은 별도 확인이 필요합니다."
                if passed else
                "일정 초안을 완성하지 못했습니다. 검색 결과 또는 일정 입력을 확인해 주세요."
            ),
        },
        "planner_status": "review_passed" if passed else "review_needs_attention",
    }


# ---------------------------------------------------------------------------
# 8. Graph 구성과 API
# ---------------------------------------------------------------------------

def _build_graph():
    graph = StateGraph(State)
    graph.add_node("query_node", planner_require_analy)
    graph.add_node("additional_query", planner_addtional_query)
    graph.add_node("ml_input_node", planner_ml_input)
    graph.add_node("ml_node", planner_ml)
    graph.add_node("search_condition_node", planner_search_condition)
    graph.add_node("search_handoff_node", planner_search_handoff)
    graph.add_node("region_recommendation_node", planner_region_recommendation)
    graph.add_node("weather_handoff_node", planner_weather_handoff)
    graph.add_node("planner_node", planner_generate)
    graph.add_node("directions_node", planner_directions)
    graph.add_node("reviewer_node", planner_reviewer)

    graph.add_edge(START, "query_node")
    graph.add_conditional_edges(
        "query_node",
        planner_validation,
        {"OK": "ml_input_node", "NO": "additional_query"},
    )
    graph.add_edge("additional_query", END)
    graph.add_edge("ml_input_node", "ml_node")
    graph.add_edge("ml_node", "search_condition_node")
    graph.add_edge("search_condition_node", "search_handoff_node")
    graph.add_edge("search_handoff_node", "region_recommendation_node")
    graph.add_edge("region_recommendation_node", "weather_handoff_node")
    graph.add_edge("weather_handoff_node", "planner_node")
    graph.add_edge("planner_node", "directions_node")
    graph.add_edge("directions_node", "reviewer_node")
    graph.add_edge("reviewer_node", END)
    return graph.compile()


async def _run_planner(state: State) -> dict[str, Any]:
    """그래프의 노드별 업데이트를 기존 화면 계약에 맞춰 누적한다."""
    graph = _build_graph()
    response_data: dict[str, Any] = {}
    async for chunk in graph.astream(state.model_dump(), stream_mode="updates"):
        response_data.update(chunk)

    query_output = response_data.get("query_node", {})
    response_data["condition_check"] = query_output.get("condition_check", "NO")
    response_data["question"] = state.question
    return response_data


@router.post("/planner/langgraph_test")
async def langgraph_test(param: State, request: Request):
    """최초 조건 분석과 OK 이후 전체 추천 파이프라인을 실행한다."""
    try:
        if not param.user_code:
            session_user = request.session.get("user_code")
            param.user_code = str(session_user) if session_user is not None else None
        return await _run_planner(param)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"여행 플래너 실행 중 오류가 발생했습니다: {type(exc).__name__}: {exc}",
        ) from exc


@router.post("/planner/additional_data")
async def planner_additional_data(param: AdditionalAnswerRequest, request: Request):
    """추가 답변을 최초 입력과 합쳐 같은 그래프를 다시 실행한다."""
    if not param.additional_query.strip():
        raise HTTPException(status_code=400, detail="추가 답변을 입력해 주세요.")
    try:
        session_user = request.session.get("user_code")
        state = State(
            question=param.question,
            result=param.result,
            additional_answer=param.additional_query.strip(),
            condition_check="NO",
            additional_check="NO",
            user_code=str(session_user) if session_user is not None else None,
        )
        return await _run_planner(state)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"추가 답변 재분석에 실패했습니다: {type(exc).__name__}: {exc}",
        ) from exc


@router.post("/planner/personalized/cbf")
async def personalized_cbf(param: PersonalizedRequest, request: Request):
    """관심사와 저장한 선호 여행지 특성을 이용한 CBF 추천."""
    session_user = request.session.get("user_code")
    user_code = str(session_user) if session_user is not None else None
    places = _personalized_cbf(param.interests, param.region, user_code)
    return {"status": "completed" if places else "no_results", "method": "CBF", "count": len(places), "places": places}


@router.post("/planner/personalized/cf")
async def personalized_cf(param: PersonalizedRequest, request: Request):
    """북마크/공개 계획 활동이 비슷한 사용자들의 미저장 여행지를 추천."""
    session_user = request.session.get("user_code")
    if session_user is None:
        raise HTTPException(status_code=401, detail="CF 추천은 로그인 후 이용할 수 있습니다.")
    places = _load_cf_candidates(str(session_user))
    if param.region:
        places = [item for item in places if param.region in str(item.get("place_region") or "")]
    if places:
        return {"status": "completed", "method": "CF", "count": len(places), "places": places[:20]}
    fallback = _personalized_cbf(param.interests, param.region, str(session_user))
    return {
        "status": "fallback_to_cbf", "method": "CBF", "count": len(fallback),
        "places": fallback, "message": "비슷한 사용자 활동 데이터가 부족해 콘텐츠 기반 추천으로 전환했습니다.",
    }


@router.get("/planner/personalized/bookmarks")
async def personalized_bookmarks(request: Request):
    """로그인 회원의 여행지 북마크 코드 조회."""
    session_user = request.session.get("user_code")
    if session_user is None:
        return {"bookmark_codes": []}
    try:
        from sqlalchemy import text
        from sqlmodel import Session
        from router.travel_router import engine
        with Session(engine) as session:
            rows = session.execute(
                text("SELECT place_code FROM travel_bookmarks WHERE user_code = :user_code"),
                {"user_code": int(session_user)},
            ).all()
        return {"bookmark_codes": [int(row[0]) for row in rows]}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"북마크 조회에 실패했습니다: {type(exc).__name__}") from exc


@router.post("/planner/personalized/bookmark")
async def personalized_bookmark(param: PersonalizedBookmarkRequest, request: Request):
    """ERD의 travel_bookmarks에 회원-여행지 북마크를 등록하거나 해제."""
    session_user = request.session.get("user_code")
    if session_user is None:
        raise HTTPException(status_code=401, detail="북마크는 로그인 후 이용할 수 있습니다.")
    try:
        from sqlalchemy import text
        from sqlmodel import Session
        from router.travel_router import engine
        with Session(engine) as session:
            exists = session.execute(
                text("SELECT place_code FROM travel_places WHERE place_code = :place_code AND place_private = 0"),
                {"place_code": param.place_code},
            ).first()
            if not exists:
                raise HTTPException(status_code=404, detail="공개 여행지를 찾을 수 없습니다.")
            if param.bookmarked:
                session.execute(text("""
                    INSERT INTO travel_bookmarks (user_code, place_code)
                    VALUES (:user_code, :place_code)
                    ON DUPLICATE KEY UPDATE place_code = VALUES(place_code)
                """), {"user_code": int(session_user), "place_code": param.place_code})
            else:
                session.execute(text("""
                    DELETE FROM travel_bookmarks
                    WHERE user_code = :user_code AND place_code = :place_code
                """), {"user_code": int(session_user), "place_code": param.place_code})
            session.commit()
        return {"status": "success", "place_code": param.place_code, "bookmarked": param.bookmarked}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"북마크 저장에 실패했습니다: {type(exc).__name__}") from exc


@router.post("/planner/save")
def planner_save(
    param: PlanSaveRequest,
    request: Request,
    session=Depends(get_session),
):
    """선택한 추천안을 DB 계획/일정으로 저장하고 최초 이력을 동일 스냅샷으로 남긴다."""
    user_code = request.session.get("user_code")
    if user_code is None:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    option = _json_safe(param.option)
    analysis = _json_safe(param.analysis)
    question = _json_safe(param.question)
    weather_result = _json_safe(param.weather_result)

    title = str(_clean_text(param.plan_title) or option.get("title") or "AI 추천 여행계획").strip()
    days = option.get("days")
    if not title or len(title) > 200:
        raise HTTPException(status_code=400, detail="여행계획 제목을 확인해 주세요.")
    if not isinstance(days, list) or not any(
        isinstance(day, dict) and isinstance(day.get("places"), list) and day["places"]
        for day in days
    ):
        raise HTTPException(status_code=400, detail="저장할 여행 일정이 없습니다.")

    start_date_value = analysis.get("여행시작일") or question.get("start_date")
    end_date_value = analysis.get("여행종료일") or question.get("end_date")
    try:
        start_text = str(start_date_value).strip().replace(".", "-").replace("/", "-") if start_date_value else ""
        end_text = str(end_date_value).strip().replace(".", "-").replace("/", "-") if end_date_value else ""
        start_date = date.fromisoformat(start_text) if start_text else None
        end_date = date.fromisoformat(end_text) if end_text else None
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="여행 시작일과 종료일 형식을 확인해 주세요.") from exc
    if start_date and end_date and end_date < start_date:
        raise HTTPException(status_code=400, detail="여행 종료일은 시작일보다 빠를 수 없습니다.")

    companions = question.get("companions") or analysis.get("여행인원")
    if companions is not None:
        companions = str(companions)
    movement = question.get("movement") or analysis.get("이동수단")
    movement = str(movement).strip() if movement not in (None, "") else None
    accommodation = question.get("include_accommodation")
    if accommodation is None:
        accommodation_condition = analysis.get("숙박조건")
        if isinstance(accommodation_condition, dict):
            accommodation = accommodation_condition.get("include_accommodation")
    has_accommodation = None if accommodation is None else int(bool(accommodation))

    weather_by_place = {}
    weather_rows = weather_result.get("by_region", [])
    if isinstance(weather_rows, list):
        for row in weather_rows:
            if isinstance(row, dict) and row.get("place_code") is not None:
                weather_by_place[str(row["place_code"])] = row

    try:
        # 본인 계정으로 저장되며 계획/일정/최초 이력은 한 트랜잭션으로 처리한다.
        plan_insert = session.execute(
            text("""
                INSERT INTO travel_plans (user_code, plan_title)
                VALUES (:user_code, :plan_title)
            """),
            {"user_code": int(user_code), "plan_title": title},
        )
        plan_code = int(plan_insert.lastrowid)

        saved_count = 0
        for day_item in days:
            if not isinstance(day_item, dict):
                continue
            try:
                day_number = int(day_item.get("day"))
            except (TypeError, ValueError):
                continue
            if day_number < 1:
                continue

            places = day_item.get("places", [])
            if not isinstance(places, list):
                continue

            for order_number, place in enumerate(places, start=1):
                if not isinstance(place, dict):
                    continue
                try:
                    place_code = int(place.get("place_code"))
                except (TypeError, ValueError):
                    continue

                place_exists = session.execute(
                    text("""
                        SELECT place_code
                        FROM travel_places
                        WHERE place_code = :place_code AND place_private = 0
                    """),
                    {"place_code": place_code},
                ).first()
                if place_exists is None:
                    raise HTTPException(
                        status_code=400,
                        detail=f"저장할 수 없는 여행지가 포함되어 있습니다. (place_code={place_code})",
                    )

                # AI가 제안한 방문 시간은 확정 예약이 아닌 수정 가능한 일정 초안이다.
                # 날짜는 사용자가 입력한 여행 시작일 + 일차 오프셋으로 계산한다.
                visit_date = (start_date + timedelta(days=day_number - 1)) if start_date else None
                if visit_date and end_date and visit_date > end_date:
                    raise HTTPException(status_code=400, detail="추천 일정의 일차가 입력한 여행 종료일을 초과합니다.")
                def _valid_time(value: Any) -> Optional[str]:
                    raw_time = _clean_text(value)
                    if not raw_time:
                        return None
                    try:
                        return datetime.strptime(raw_time, "%H:%M").strftime("%H:%M:%S")
                    except ValueError:
                        return None
                start_clock = _valid_time(place.get("start_time"))
                end_clock = _valid_time(place.get("end_time"))
                # 모델이 시각을 누락한 경우 time_slot을 기준으로 편집 가능한 기본 시간을 제안한다.
                if not start_clock:
                    slot = str(place.get("time_slot") or "")
                    default_hour = 12 if "점심" in slot else 14 if "오후" in slot else 18 if "저녁" in slot else 9
                    default_hour = min(19, default_hour + (order_number - 1) * 2)
                    start_clock = f"{default_hour:02d}:00:00"
                if not end_clock:
                    start_dt = datetime.strptime(start_clock, "%H:%M:%S")
                    end_clock = (start_dt + timedelta(minutes=90)).strftime("%H:%M:%S")
                visit_start = datetime.combine(visit_date, datetime.strptime(start_clock, "%H:%M:%S").time()) if visit_date else None
                visit_end = datetime.combine(visit_date, datetime.strptime(end_clock, "%H:%M:%S").time()) if visit_date else None
                budget_value = place.get("budget_estimate")
                try:
                    budget_value = max(0, int(float(budget_value))) if budget_value not in (None, "") else None
                except (TypeError, ValueError):
                    budget_value = None
                reason = str(place.get("reason") or "").strip() or None
                time_slot = str(place.get("time_slot") or "").strip() or None
                weather_item = weather_by_place.get(str(place_code))

                session.execute(
                    text("""
                        INSERT INTO travel_schedules (
                            place_code, schedule_content, schedule_title,
                            schedule_weather, schedule_reason, schedule_day,
                            schedule_order, schedule_start_time, schedule_end_time,
                            schedule_budget, schedule_companions,
                            schedule_has_accommodation, schedule_transport, plan_code
                        ) VALUES (
                            :place_code, :schedule_content, :schedule_title,
                            :schedule_weather, :schedule_reason, :schedule_day,
                            :schedule_order, :schedule_start_time, :schedule_end_time,
                            :schedule_budget, :schedule_companions,
                            :schedule_has_accommodation, :schedule_transport, :plan_code
                        )
                    """),
                    {
                        "place_code": place_code,
                        "schedule_content": time_slot or reason,
                        "schedule_title": str(place.get("place_title") or "여행지")[:200],
                        "schedule_weather": json.dumps(weather_item, ensure_ascii=False, default=str) if weather_item is not None else None,
                        "schedule_reason": reason,
                        "schedule_day": day_number,
                        "schedule_order": order_number,
                        "schedule_start_time": visit_start,
                        "schedule_end_time": visit_end,
                        "schedule_budget": budget_value,
                        "schedule_companions": companions,
                        "schedule_has_accommodation": has_accommodation,
                        "schedule_transport": movement,
                        "plan_code": plan_code,
                    },
                )
                saved_count += 1

        if saved_count == 0:
            raise HTTPException(status_code=400, detail="저장 가능한 여행 일정이 없습니다.")

        # 마이페이지 변경 이력과 동일한 {plan, schedules} DB 스냅샷을 만든다.
        saved_plan = session.execute(
            text("SELECT * FROM travel_plans WHERE plan_code = :plan_code AND user_code = :user_code"),
            {"plan_code": plan_code, "user_code": int(user_code)},
        ).mappings().first()
        saved_schedules = session.execute(
            text("""
                SELECT * FROM travel_schedules
                WHERE plan_code = :plan_code
                ORDER BY schedule_day ASC, schedule_order ASC
            """),
            {"plan_code": plan_code},
        ).mappings().all()

        snapshot = {
            "plan": dict(saved_plan),
            "schedules": [dict(row) for row in saved_schedules],
            # 화면에서 쓰는 DB 스냅샷은 위 두 키로 고정하고 AI 원본은 별도 키로 보존한다.
            "ai_original": {
                "option": option,
                "analysis": analysis,
                "question": question,
                "weather_result": weather_result,
            },
        }

        session.execute(
            text("""
                INSERT INTO travel_plan_history (
                    plan_code, user_code, history_version,
                    history_before, history_after, history_type
                ) VALUES (
                    :plan_code, :user_code, 1,
                    NULL, :history_after, 'INITIAL_SAVE'
                )
            """),
            {
                "plan_code": plan_code,
                "user_code": int(user_code),
                "history_after": json.dumps(snapshot, ensure_ascii=False, default=str),
            },
        )
        session.commit()

        return {
            "success": True,
            "message": "여행계획이 저장되었습니다.",
            "plan_code": plan_code,
            "redirect_url": (
                f"/board/plans/write?plan_code={plan_code}"
                if param.share_after_save
                else f"/mypage/plans/detail?plan_code={plan_code}"
            ),
        }
    except HTTPException:
        session.rollback()
        raise
    except Exception as exc:
        session.rollback()
        print("플래너 여행계획 저장 오류:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail=f"여행계획 저장에 실패했습니다: {type(exc).__name__}",
        ) from exc


@router.post("/planner/require/analy")
async def planner_require_analy_api(param: State):
    """조건 분석 노드만 단독으로 점검하는 테스트 API."""
    try:
        return await planner_require_analy(param)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"조건 분석에 실패했습니다: {type(exc).__name__}") from exc


# ---------------------------------------------------------------------------
# 9. 기존 planner 페이지 라우트 유지
# ---------------------------------------------------------------------------

@router.get("/planner")
def planner_input(request: Request):
    place_code = request.query_params.get("place_code")
    selected_place = _load_forced_place(place_code) if place_code else None
    return templates.TemplateResponse(
        request=request, name="pages/planner/input.html",
        context={"selected_place": selected_place},
    )


@router.get("/planner/result")
def planner_result(request: Request):
    # JavaScript 키만 템플릿에 전달한다. REST 키는 절대 브라우저에 노출하지 않는다.
    try:
        from config import KAKAO_MAP_API_KEY
        map_app_key = KAKAO_MAP_API_KEY or ""
    except Exception:
        map_app_key = ""
    return templates.TemplateResponse(
        request=request, name="pages/planner/result.html",
        context={"kakao_map_app_key": map_app_key},
    )


@router.get("/planner/personalized")
def planner_personalized(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/personalized.html")


@router.get("/planner/edit")
def planner_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit.html")


@router.get("/planner/edit-result")
def planner_edit_result(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result.html")


@router.get("/preview/result-2")
def preview_result_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/result_2.html")


@router.get("/preview/result-3")
def preview_result_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/result_3.html")


@router.get("/planner/edit/jeju")
def planner_edit_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_jeju.html")


@router.get("/planner/edit-result/jeju")
def planner_edit_result_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result_jeju.html")


@router.get("/planner/edit/seoul")
def planner_edit_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_seoul.html")


@router.get("/planner/edit-result/seoul")
def planner_edit_result_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result_seoul.html")
