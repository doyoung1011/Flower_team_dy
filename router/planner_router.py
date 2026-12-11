"""planner 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""

from pathlib import Path
from fastapi import APIRouter, Request, Query
from fastapi.templating import Jinja2Templates

from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import cross_val_score
from sklearn.model_selection import GridSearchCV
from sklearn.model_selection import StratifiedKFold

import pandas as pd

from typing import Literal, Optional, Any

import requests

from datetime import date, datetime

from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

from config import APIHUB_AUTH_KEY, SERVICE_KEY

import json

# 최종 파일 2

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

# 해야될 일

# (보류)ML 파트
# 기존 planner_result()에서 ML 코드를 별도 Python 파일로 분리
# 데이터 전처리 부분을 함수로 분리
# RandomForest 학습 및 평가 부분을 함수로 분리
# 학습이 끝난 모델을 Joblib으로 저장
# 저장한 모델을 다시 불러와 예측하는 함수 작성
# 임의의 입력값으로 모델 예측 테스트


# 1. LangGraph 기본 구조 구축
@router.post("/planner/langgraph_test")
async def langgraph_test(param: State):
    print("langgraph_test 실행 성공")
    print("param : ", param)
    # data = param.model_dump_json()
    # data  = await request.json()
    # print("data : ", data)
    # print("type(data) : ", type(data)) # type : dict

    graph = StateGraph(State)

    # graph.add_node("query_node", planner_query)
    graph.add_node("query_node", planner_require_analy)
    graph.add_node("validator", planner_validation)
    # graph.add_node("explain_node", planner_explain)
    graph.add_node("additional_query", planner_addtional_query)

    # 1-3. Edge 연결

    graph.add_edge(START, "query_node")
    # graph.add_edge("query_node", "explain_node")
    # graph.add_edge("query_node", "print_node")
    # graph.add_edge("explain_node", END)
    # graph.add_edge("print_node", END)
    # graph.add_edge("query_node", END)

    # 1-4. 조건부 Edge 구현

    # query_node에서 planner_validation으로 보내고
    # 보낼 때 condition_check = OK면 explain_node로, NO면 query_node로
    # 다만, additional_check = True면, condition_check를 OK로 바꿔주고
    # explain으로 보내기.

    graph.add_conditional_edges(
        "query_node",
        # node로 넘긴다면 dict 형태로
        # "validator",
        # node가 아니면 형식에 제약이 크진 않은 듯
        planner_validation,
        {
            # OK면 explain_node로
            "OK": END,
            # NO면 additional_query로
            "NO": "additional_query",
        },
    )

    # graph.add_edge('explain_node', END)
    graph.add_edge('additional_query', END)

    # 1-5. 그래프 Compile 및 실행 테스트

    test_graph = graph.compile()
    # result = test_graph.astream({
    result = test_graph.astream(
        {
            "question": param.question,
            "condition_check": param.condition_check,
            "additional_check": param.additional_check,
            "result": param.result,
        },
        stream_mode="updates",
    )

    async for chunk in result:
        print("chunk:", chunk)

    # print("langgraph result : ", result)

    # return result

    return chunk


# 1-1. Graph State 정의
# class Question(BaseModel):
#     origin: str
#     destination: Optional[str] = None
#     start_date: str
#     end_date: Optional[str] = None
#     people: Optional[str] = None
#     budget: Optional[str] = None
#     interests: Optional[str] = None
#     departure_place: Optional[str] = None
#     arrival_place: Optional[str] = None
#     departure_time: Optional[str] = None
#     arrival_time: Optional[str] = None
#     desired_departure: Optional[str] = None
#     desired_arrival: Optional[str] = None
#     transfer_buffer: Optional[str] = None
#     transfer_budget: Optional[str] = None
#     hotel_name: Optional[str] = None
#     hotel_preference: Optional[str] = None
#     check_in: Optional[str] = None
#     check_out: Optional[str] = None
#     rooms: Optional[str] = None
#     guests: Optional[str] = None
#     hotel_budget: Optional[str] = None
#     natural_query: Optional[str] = None


class State(BaseModel):
    # 테스트용
    question: dict[str, Any]
    condition_check: Optional[str] = None
    additional_check: Optional[str] = None
    # user_code: int
    # content_type_id: int
    # region_code: int

    # recommend_type: Optional[str] = None
    # recommend_type_reason: Optional[str] = None

    # recommends: Optional[list[dict]] = []

    # explain: Optional[str] = "LLM 응답 없음"
    result: dict[str, Any]
    
    additional_query : dict[str, list[str]] = None


class QueryResult(BaseModel):
    condition_check: Literal["OK", "NO"]
    additional_check: Literal["OK", "NO"]


# 1-2. Node 함수 작성


async def planner_query(state: State):
    print("planner_query 실행 성공")
    # planner_require_analy(state)
    # prompt = ChatPromptTemplate.from_messages(
    #     [
    #         (
    #             "system",
    #             """
    #             LangGraph를 테스트하는 중이야.
    #             질문 중에 **다음 단계로**라는 텍스트가 존재한다면
    #             state의 condition_check에 'OK'를, 그렇지 않다면 'NO'를 넣어줘.
    #             또, state의 additional_check가 False인 경우는 조건 노드를
    #             거치지 않은 상태, True인 경우는 조건 노드를 거친 상태이므로
    #             **다음 단계로**라는 텍스트가 존재하지 않는 경우에도
    #             True인 경우엔 마찬가지로 state의 condition_check에 'OK'를 넣어주면 돼.
    #             """
    #         ),
    #         ("human", "***사용자 질문 : {question}")
    #     ]
    # )

    # model = ChatOpenAI(
    #     model="gpt-5.5",
    #     temperature=0,
    # )

    # chain = prompt | model.with_structured_output(QueryResult)

    # result = chain.invoke({"question": state.question})

    # print(result)


def planner_validation(state: State):
    print("planner_validation 실행 성공")
    condition_check = state.condition_check
    additional_check = state.additional_check
    print("condition_check:", condition_check)
    # print('additional_check:', additional_check)
    if condition_check == "OK":
        condition_check = "OK"
    # 2번째 실행 때 타게 하려면 어떻게 해야될까? additional_check의 값을 바꾸는 걸 후순위로 배치
    if (condition_check == "NO") and (additional_check == "OK"):
        condition_check = "OK"

    return condition_check


# def planner_explain(state: State):
#     print('planner_explain 실행 성공')
#     prompt = ChatPromptTemplate.from_messages(
#         [
#             (
#                 "system",
#                 """
#                 LangGraph를 테스트하는 중이야.
#                 결과값을 출력하는 단계의 테스트이기 때문에
#                 받은 결과값을 그대로 주기만 하면 돼.
#                 없다면 "결과값이 없습니다"를 출력해.
#                 """
#             ),
#             ("human", "***사용자 질문 : {result}")
#         ]
#     )

#     model = ChatOpenAI(
#         model="gpt-5.5",
#         temperature=0,
#     )

#     chain = prompt | model

#     result = chain.invoke({"question": state.result})

#     print(result)

#     return {
#         "result": result.content
#     }

# 2. Query Agent 연결

def planner_addtional_query(state: State):
    print("planner_addtional_query 실행 성공")
    print("-" * 30)
    data = json.loads(state.model_dump_json())
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "너는 여행 추천 사이트의 15년차 직원이야."
                "조건을 개떡같이 말해도 찰떡같이 알아듣는 재주를 가지고 있지."
                "너는 앞에서 분석해온 조건들 중 누락된 것들이나 모호한 것들을 파악해서 사용자에게 질문을 하는 업무를 담당하고 있어."
                "**출발지, 도착지, 여행 시작일, 여행 도착일, 여행 인원**이 필수값이야."
                "또, 대기업, 중견기업 등의 협력사 혹은 기업 내의 팀과 다른 팀처럼"
                "다른 Agent에게 분석한 내용을 전달까지 하는 것이 해야할 일이야."
                "추가적인 질문이 필요없다. 다음 단계로 넘어가 될 것 같다. 판단되면 condition_check에 'OK'를 줘. 아니라면 'NO'를 주고."
                "이미 condition_check에 값이 들어가있는 상황이라면 위와 같이 변경하면 돼."
                "또, 판단 하에 이 정도면 충분한 정보를 얻은 것 같다 싶으면 additional_check에 'OK'를 줘. 아니라면 'NO'를 주고."
                "**당부사항:자연어 같은 용어는 사용하지 않아야 돼. 일반 사용자도 이해할 수 있을 법한 어휘로."
                "되물을 때의 질문 형식은 아래와 같아. 전달받았던 'result'라는 key값을 가진 dict에 '질문'이란 key값을 가진 dict 타입으로 value에 질문 내용을 배열 형태로 담아주면 좋을 것 같아."
                """
                        질문 Agent · 조건 미확인 상태 예시
                            여행 시작일은 언제인가요?
                            몇 명이 여행하시나요?
                            50만원은 전체 예산인가요, 1인당 예산인가요?
                        """,
            ),
            ("human", "{data}"),
        ]
    )

    model = ChatOpenAI(
        model="gpt-5.5",
        temperature=0,
    )
    # import json
    chain = prompt | model
    # result = chain.invoke({"data": json.dumps(state.question, ensure_ascii=False)})
    # result = interrupt(chain.invoke({"data": data["result"]}))
    result = chain.invoke({"data": data["result"]})

    parsed_result = json.loads(result.content)
    print('parsed_result : ', parsed_result)
    print('질문 : ', parsed_result['result']['질문'])
    return {'result': parsed_result}


# 3. (보류)ML Agent 연결
# 4. Weather Agent 연결
# 5. 검색조건 Agent 및 관광지 검색
# 6. CBF, CF 및 추천 결과 통합
# 7. Planner, Reviewer 및 최종 통합


@router.get("/planner")
def planner_input(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/input.html")


@router.post("/planner/require/analy")
async def planner_require_analy(state: State):
    print("planner_require_analy 실행 성공")

    data = json.loads(state.model_dump_json())
    print("data:", data)
    print("type(data):", type(data))
    print("data.question:", data["question"])

    print("js에서 가져온 입력 data:", state.question)
    # print("js에서 가져온 입력 type(data):", type(state.question))
    # print("출발지:",data['start_area'])
    # print("도착지:",data['end_area'])
    # print("여행 시작일:",data['start_date'])
    # print("여행 종료일:",data['end_date'])
    # print("여행 인원:",data['people'])

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "너는 여행 추천 사이트의 15년차 직원이야."
                "조건을 개떡같이 말해도 찰떡같이 알아듣는 재주를 가지고 있지."
                "주어진 입력 조건 중 **출발지, 도착지, 여행 시작일, 여행 도착일, 여행 인원**은 필수값이야."
                "하지만, **natural-query에 값이 있다면 그걸 바탕으로 판단**해."
                "또, 대기업, 중견기업 등의 협력사 혹은 기업 내의 팀과 다른 팀처럼"
                "다른 Agent에게 분석한 내용을 전달까지 하는 것이 해야할 일이야."
                '다만, "알아서"와 같이 너에게 판단을 위임하는 뉘앙스가 풍겨진다면 추가적인 질문을 하지 않아도 돼.'
                "추가적인 질문이 필요없다. 다음 단계로 넘어가 될 것 같다. 판단되면 condition_check에 'OK'를 줘. 아니라면 'NO'를 주고."
                "이미 condition_check에 값이 들어가있는 상황이라면 위와 같이 변경하면 돼."
                # "다만, 필수 입력값들과 natural-query의 값이 다르게 입력된 부분이 있다면 확인하기 위한 추가질문을 해야돼."
                # "**당부사항:자연어 같은 용어는 사용하지 않아야 돼. 일반 사용자도 이해할 수 있을 법한 어휘로."
                # "되물을 때의 질문 형식은 아래와 같아."
                "넌 조건을 분석해주기만 하면 돼. 원래는 추가 질문까지 해야 했지만, 해당 업무는 뒤에서 처리해줄거야."
                "또, 답변 형태에서 '''json()'''은 제거하고 내용물이 되는 json으로 구성해서 답해주면 좋겠어."
                # 'condition_check는 "condition_check", 분석된 조건은 "분석결과" 추가 질문은 "질문"이라는 key값으로 고정해.'
                'condition_check는 "condition_check", 분석된 조건은 "분석결과", 누락된 조건은 "확인필요"라는 key값으로 고정해.'
                '도착지는 "목적지"라는 key값으로 고정해.'
                '여행기간의 형식은 "박", "일"을 key값으로 가지는 json 형태로.'
                "여행날짜는 시작일, 종료일을 key값으로 가지는 하나의 json이 아니라 여행시작일, 여행종료일이라는 별도의 key값으로 분리해야해."
                "예산은 금액, 단위를 key값으로 가지는 하나의 json으로."
                '여행인원은 "여행인원"이란 key값으로 고정.'
                # """
                #     질문 Agent · 조건 미확인 상태 예시
                #         여행 시작일은 언제인가요?
                #         몇 명이 여행하시나요?
                #         50만원은 전체 예산인가요, 1인당 예산인가요?
                #     """,
            ),
            ("human", "{data}"),
        ]
    )

    model = ChatOpenAI(
        model="gpt-5.5",
        temperature=0,
    )
    # import json
    chain = prompt | model
    # result = chain.invoke({"data": json.dumps(state.question, ensure_ascii=False)})
    result = chain.invoke({"data": data["question"]})

    parsed_result = json.loads(result.content)

    print("결과 : ", result)
    print("-" * 30)
    print("parsed_result : ", parsed_result)
    # print('state.result : ', state.result)

    return {
        "condition_check": parsed_result["condition_check"],
        "result": parsed_result,
    }
    # return {"result": result.content}


# @router.post("/planner/additional_data")
# async def planner_additional_data(request: Request):
#     print("/planner/additional_data 실행 성공")

#     data = await request.json()

#     prompt = ChatPromptTemplate.from_messages(
#         [
#             (
#                 "system",
#                 "너는 여행 추천 사이트의 15년차 직원이야."
#                 "조건을 개떡같이 말해도 찰떡같이 알아듣는 재주를 가지고 있지."
#                 '이미 너에게 질문하기 전임자가 먼저 한 번 질문을 받고 산출해낸 "result"를 바탕으로 사용자의 여행 계획의 틀을 잡아주고'
#                 "다른 Agent에게 분석한 내용을 전달까지 하는 것이 해야할 일이야."
#                 "그러기 위해 추가로 필요한 정보들이나 전달받은 것들 중 모호해서 확실히 해야 할 정보들을 되물은 것에 대해 답변 받은 것이 additional_query야."
#                 "이미 한 번 문답을 주고받았음에도 미입력된 정보들은 임의로 채워넣어도 좋아. 일정 검증 agent가 있기도 하고"
#                 "어차피 사용자가 일정 생성을 같은 조건으로 재시도하기도 하고 나온 3가지 일정 중 마음에 드는 걸 선택하기 때문에"
#                 "json 형태로 답변해주면 좋을 것 같아.",
#             ),
#             ("human", "{data}"),
#         ]
#     )

#     model = ChatOpenAI(
#         model="gpt-5.5",
#         temperature=0,
#     )

#     chain = prompt | model | StrOutputParser()
#     result = chain.invoke({"data": data})

#     print(result)

#     return result


def planner_weather():
    mapx = 127.1
    mapy = 36.4
    # rand_mapx = random.uniform(123.310165, 132.774963)
    # rand_mapy = random.uniform(31.651814, 43.393490)
    today = int(date.today().strftime("%Y%m%d"))
    recent_hour = str(datetime.now().strftime("%H%M"))
    # print(recent_hour[2:])
    if int(recent_hour[2:]) < 40:
        # recent_hour = f"{int(recent_hour[:2])-1:02}"
        recent_hour = str(int(recent_hour[:2]) - 1).zfill(2)
    else:
        recent_hour = str(int(recent_hour[:2])).zfill(2)
    # print(recent_hour)
    recent_time = recent_hour + "00"
    print(recent_time)
    # rand_twelve = random.randint(0, 12)
    # rand_time = f"{rand_twelve:02}"+'00'
    print(today)
    # print(rand_time)

    axis_params = {
        "lon": mapx,
        "lat": mapy,
        "help": 0,
        "authKey": APIHUB_AUTH_KEY,
        "disp": 3,
    }
    axis_url = "https://apihub.kma.go.kr/api/typ01/cgi-bin/url/nph-dfs_xy_lonlat"

    axis_response = requests.get(axis_url, params=axis_params)
    axis_data = axis_response.json()
    # print(axis_data)

    # print(axis_data['data'][0])
    # print(axis_data['data'][0]['LON'])
    # print(axis_data['data'][0]['LAT'])
    # print(axis_data['data'][0]['X'])
    # print(axis_data['data'][0]['Y'])

    nx = axis_data["data"][0]["X"]
    ny = axis_data["data"][0]["Y"]

    weather_params = {
        "ServiceKey": SERVICE_KEY,
        "dataType": "JSON",
        "base_date": today,
        "base_time": recent_time,
        "nx": nx,
        "ny": ny,
    }
    weather_url = (
        "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"
    )

    weather_response = requests.get(weather_url, params=weather_params)
    weather_data = weather_response.json()
    print(weather_data)
    print(weather_data["response"]["body"]["items"]["item"])
    result_data = {
        "temperature": weather_data["response"]["body"]["items"]["item"][3][
            "obsrValue"
        ],  # 기온, T1H
        "humidity": weather_data["response"]["body"]["items"]["item"][1][
            "obsrValue"
        ],  # 습도, REH
        "precipitation": weather_data["response"]["body"]["items"]["item"][2][
            "obsrValue"
        ],  # 강수량, RN1
        "wind_speed": weather_data["response"]["body"]["items"]["item"][7][
            "obsrValue"
        ],  # 풍속, WSD
        "wind_direction": weather_data["response"]["body"]["items"]["item"][5][
            "obsrValue"
        ],  # 풍향, VEC
        "precipitation_type": weather_data["response"]["body"]["items"]["item"][0][
            "obsrValue"
        ],  # 강수 형태, PTY
    }

    print(result_data)


# planner_weather()


@router.get("/planner/result")
def planner_result(request: Request):
    # 1.단 데이터를 읽어와.
    df_train_travel = pd.read_csv("./assets/data/TN_TRAVEL.csv", sep=",")
    df_train_traveller_master = pd.read_csv(
        "./assets/data/TN_TRAVELLER_MASTER.csv", sep=","
    )
    df_visit_area_info = pd.read_csv("./assets/data/TN_VISIT_AREA_INFO.csv", sep=",")
    df_test_travel = pd.read_csv("./assets/data/VL_TRAVEL.csv", sep=",")
    df_test_traveller_master = pd.read_csv(
        "./assets/data/VL_TRAVELLER_MASTER.csv", sep=","
    )
    df_test_area_info = pd.read_csv("./assets/data/VL_VISIT_AREA_INFO.csv", sep=",")

    # print(df_visit_area_info.head(2))
    # print('-'* 30)

    # # shape : 데이터프레임의 크기 (행의 개수, 열의 개수)
    print("df_visit_area_info.shape: ", df_visit_area_info.shape)

    print("전체 데이터 수:", df_visit_area_info.shape[0])
    # print('-'* 30)

    # # info : 요약 정보
    # # 출력 결과 : 데이터 개수, 컬럼 이름들, 타입, 결측치(null) 유무 메모리 사용량 등
    df_visit_area_info.info()
    # print('-'* 30)

    # 2.제 전처리해.

    # VL 여행객 ID 확인
    print("MASTER 고유 ID:", df_test_traveller_master["TRAVELER_ID"].nunique())
    print("TRAVEL 고유 ID:", df_test_travel["TRAVELER_ID"].nunique())

    print("MASTER ID 자료형:", df_test_traveller_master["TRAVELER_ID"].dtype)
    print("TRAVEL ID 자료형:", df_test_travel["TRAVELER_ID"].dtype)

    # 각 파일에만 존재하는 ID 확인
    master_ids = set(df_test_traveller_master["TRAVELER_ID"].dropna())
    travel_ids = set(df_test_travel["TRAVELER_ID"].dropna())

    print("MASTER에만 있는 ID:", len(master_ids - travel_ids))
    print("TRAVEL에만 있는 ID:", len(travel_ids - master_ids))
    print("양쪽에 공통으로 있는 ID:", len(master_ids & travel_ids))

    # 2-1. 데이터 join - 여행객 master, 여행, 방문지 정보 3가지 csv 활용
    # 2-1-1. 여행객 master, 여행 join = 첫 번째 조인
    first_join = pd.merge(
        df_train_traveller_master, df_train_travel, on="TRAVELER_ID", how="inner"
    )

    first_vl_join = pd.merge(
        df_test_traveller_master, df_test_travel, on="TRAVELER_ID", how="inner"
    )

    # 2-1-2. 첫 번째 조인 결과물과 방문지 정보 join
    second_join = pd.merge(first_join, df_visit_area_info, on="TRAVEL_ID", how="inner")
    second_vl_join = pd.merge(
        first_vl_join, df_test_area_info, on="TRAVEL_ID", how="inner"
    )

    print("TN_TRAVELLER_MASTER + TN_TRAVEL:", first_join.shape)
    print("최종 JOIN:", second_join.shape)
    print("고유 여행객 수:", second_join["TRAVELER_ID"].nunique())

    print("VL_TRAVELLER_MASTER + VL_TRAVEL:", first_vl_join.shape)
    print("최종 JOIN:", second_vl_join.shape)
    print("고유 여행객 수:", second_vl_join["TRAVELER_ID"].nunique())

    # 2-2. 사용할 column들
    """
    AGE_GRP
    GENDER
    TRAVEL_STYL_1~8
    TRAVEL_PURPOSE
    TRAVEL_COMPANIONS_NUM
    VISIT_AREA_ID
    VISIT_AREA_TYPE_CD

    ---정답으로 사용할 것들---
    DGSTFN
    REVISIT_INTENTION
    RCMDTN_INTENTION
    """
    df_selected = second_join[
        [
            "AGE_GRP",
            "GENDER",
            "TRAVEL_STYL_1",
            "TRAVEL_STYL_2",
            "TRAVEL_STYL_3",
            "TRAVEL_STYL_4",
            "TRAVEL_STYL_5",
            "TRAVEL_STYL_6",
            "TRAVEL_STYL_7",
            "TRAVEL_STYL_8",
            "TRAVEL_PURPOSE",
            "TRAVEL_MOTIVE_1",
            "TRAVEL_MOTIVE_2",
            "TRAVEL_MOTIVE_3",
            "TRAVEL_COMPANIONS_NUM",
            "VISIT_AREA_TYPE_CD",
            "DGSTFN",
            "REVISIT_INTENTION",
            "RCMDTN_INTENTION",
        ]
    ].copy()

    df_vl_selected = second_vl_join[
        [
            "AGE_GRP",
            "GENDER",
            "TRAVEL_STYL_1",
            "TRAVEL_STYL_2",
            "TRAVEL_STYL_3",
            "TRAVEL_STYL_4",
            "TRAVEL_STYL_5",
            "TRAVEL_STYL_6",
            "TRAVEL_STYL_7",
            "TRAVEL_STYL_8",
            "TRAVEL_PURPOSE",
            "TRAVEL_COMPANIONS_NUM",
            "VISIT_AREA_ID",
            "VISIT_AREA_TYPE_CD",
            "DGSTFN",
            "REVISIT_INTENTION",
            "RCMDTN_INTENTION",
        ]
    ].copy()

    # 2-3. 문자열로 돼있는 성별 컬럼 변환
    # map 활용.
    # '남': 1
    # '여': 0

    df_selected["GENDER"] = df_selected["GENDER"].map({"남": 1, "여": 2})
    df_vl_selected["GENDER"] = df_vl_selected["GENDER"].map({"남": 1, "여": 2})

    # 2-4. TRAVEL_PURPOSE를 TRAVEL_PURPOSE_1, ... TRAVEL_PURPOSE_21로 분리
    # TRAVEL_PURPOSE 분리
    purpose_list = (
        # TRAVEL_PURPOSE 컬럼의
        df_selected["TRAVEL_PURPOSE"].fillna("")
        # 제일 마지막의 ;을 제거
        .str.rstrip(";")
        # 그 뒤 ;을 기준으로 split. split한 것을 여러 컬럼으로 구성
        .str.split(";")
    )
    purpose_vl_split = (
        # TRAVEL_PURPOSE 컬럼의
        df_vl_selected["TRAVEL_PURPOSE"]
        # 제일 마지막의 ;을 제거
        .str.rstrip(";")
        # 그 뒤 ;을 기준으로 split. split한 것을 여러 컬럼으로 구성
        .str.split(";", expand=True)
    )

    # # 분리된 데이터에 컬럼명 지정
    # purpose_split.columns = [
    #     # list comprehension. 'TRAVEL_PURPOSE_{i+1}'의 이름으로 생성.
    #     f"TRAVEL_PURPOSE_{i+1}"
    #     for i in range(purpose_split.shape[1])
    # ]
    # 분리된 데이터에 컬럼명 지정
    
        # list comprehension. 'TRAVEL_PURPOSE_{i+1}'의 이름으로 생성.
    for i in range(1, 29):
        df_selected[f"TRAVEL_PURPOSE_{i}"] = [1 if str(i) in row else 0 for row in purpose_list]
        
    print("새로 생성된 컬럼 확인 : ",df_selected.columns)
    print("데이터프레임 형태 : ",df_selected.shape)
    
    check_cols = ["TRAVEL_PURPOSE"] + [f"TRAVEL_PURPOSE_{i}" for i in range(22, 28)]
    print("기존 컬럼, 새로 생성된 컬럼 비교 : ",df_selected[check_cols].head())
    
    print("travel_motive 결측값 개수 체크",
    df_selected[
        [
            "TRAVEL_MOTIVE_1",
            "TRAVEL_MOTIVE_2",
            "TRAVEL_MOTIVE_3",
        ]
    ].isnull().sum()
)
    
    purpose_vl_split.columns = [
        # for comprehension. 'TRAVEL_PURPOSE_{i+1}'의 이름으로 생성.
        f"TRAVEL_PURPOSE_{i+1}"
        for i in range(purpose_vl_split.shape[1])
    ]

    # 기존 데이터에 추가
    # df_selected[purpose_split.columns] = purpose_split
    df_vl_selected[purpose_vl_split.columns] = purpose_vl_split

    # 3. 학습.
    # 3-1. 정답 데이터 생성.
    # df_selected['gaechoo'] = ((df_selected['DGSTFN'] >= 4 )
    #                                 &(df_selected['REVISIT_INTENTION'] >= 4)
    #                                 &(df_selected['RCMDTN_INTENTION'] >= 4)).astype(int)
    df_selected = df_selected.dropna(subset=["DGSTFN"]).copy()
    df_selected["gaechoo"] = (df_selected["DGSTFN"] >= 4).astype(int)
    y = df_selected["gaechoo"]

    df_vl_selected = df_vl_selected.dropna(subset=["DGSTFN"]).copy()
    df_vl_selected["gaechoo"] = (df_vl_selected["DGSTFN"] >= 4).astype(int)

    # 3-2. 문제 데이터 만들기
    # TRAVEL_PURPOSE는 ;로 여러 값이 들어가있어
    # model.fit에서 ValueError가 나므로 drop해줌.
    X = df_selected.drop(
        columns=[
            "TRAVEL_PURPOSE",
            "DGSTFN",
            "REVISIT_INTENTION",
            "RCMDTN_INTENTION",
            "gaechoo",
        ]
    )
    # 깊은 복사 : 원본이 지워지는 게 아니다.
    # 문제지에서 정답을 지운 상태

    # 3-3. 데이터 쪼개기
    # 학습 데이터와 테스트 데이터 분리
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # print('-' * 20,'개추 출력','-'*20)
    # print(df_selected['gaechoo'])
    # print("문제지:", X_train, "문제지 끝")
    # print("정답지:", y_train, "정답지 끝")

    # 3-4. 학습
    # 어떻게 할지 선언
    model = RandomForestClassifier(
        n_estimators=100, random_state=42, class_weight="balanced"
    )
    # n_estimators=100 : decision tree 100개를 사용해라
    # 나무가 많아지면 안정적인데 시간이 늘어난다 (안정적이다와 품질이 좋아지는 건 별개다)

    model.fit(X_train, y_train)  # 학습
    # fit() : 머신러닝 모델을 실제 데이터에 학습시키기
    # 실제 데이터를 학습시키기
    # X_train : 입력(문제) 데이터
    # y_train : 정답 데이터
    # 학습이 끝나면 model 안에 저장된다

    y_pred = model.predict(X_test)
    print("예측 결과:", y_pred)

    print("실제 정답:", y_test.values[:10])
    print("모델 예측:", y_pred[:10])

    # 4. 모델 성능 평가
    # train 데이터로 학습한 모델에
    # 모의고사 문제인 test 데이터를 예측하라고 한다
    pred = model.predict(X_test)

    # 실제 정답y_test과 예측 답pred으로 f1 점수를 낸다
    f1 = f1_score(y_test, pred)
    # f1은 정밀도와 재현율을 함께 고려하는 지표다
    # 단지 답만 점검하는 것이 아니라 실제 만족도, 재방문의향, 추천의향이 높은 여행지(1)을 잘 찾았는지도 고려한다.
    # 점수는 0~1까지 1이 좋은 것
    print("f1 평가 점수:", f1)

    # 0~1
    # 1: 완벽, 0.5는 랜덤, 0.5 미만 좋지 않음
    proba = model.predict_proba(X_test)[:, 1]
    # [:, 1] 전체 행에서 두번째 컬럼(평이 좋은 여행지의 확률)만 추출
    auc = roc_auc_score(y_test, proba)
    print("roc_auc 평가 점수:", auc)

    scores = cross_val_score(model, X_train, y_train, cv=5, scoring="f1")

    print("cross_val_score: ", scores)

    print("scores 평균 : ", round(scores.mean(), 2))

    params = {"n_estimators": [50, 100], "max_depth": [5, 10, None]}

    grid = GridSearchCV(
        RandomForestClassifier(random_state=42, class_weight="balanced"),
        params,
        cv=3,
        scoring="f1",
    )

    # GridSearchCV
    #   첫 번째 전달인자 : 머신러닝 모델
    #   두 번째 전달인자 : 시험할 하이퍼파라미터 후보
    #   세 번째 전달인자 : 교차 검증 횟수, 학습 데이터의 조합 수로 평가
    #   네 번째 전달인자 : 평가 지표, 지표의 점수가 가장 높은 조합을 찾는다

    grid.fit(X_train, y_train)
    # 지정한 6개의 하이퍼파라미터 조합을 각각 학습하고 평가한다

    print("최적의 조합법 :", grid.best_params_)
    # 6개 조합 중 가장 좋았던 조합을 출력한다

    print("최고 점수 :", grid.best_score_)
    # GridSearchCV가 선택한 최적의 하이퍼파라미터 조합으로 교차검증에 얻은 평균 F1 점수를 출력한다
    # 진짜 평가는 X_test, y_test로 평가하는 게 좋다

    grid_model = grid.best_estimator_
    # GridSearchCV가 찾은 가장 좋은 하이퍼파라미터 조합으로 만들어진 모델을 가져온다
    # 최적의 RandomForest 모델

    grid_pred = grid_model.predict(X_test)
    print("grid 만족도 높은 여행지 예측 : ", grid_pred)

    grid_proba = grid_model.predict_proba(X_test)
    print("grid 만족도 높은 여행지 확률 예측 : ", grid_proba)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    # StratifiedKFold : 분류할 때 클래스의 비율을 최대한 유지하면서 나누는 방법
    # n_splits : 몇 개 구역으로 쪼갤지 받는 전달 인자
    # 위의 코드의 경우엔 5개 구역으로 쪼개기. 5 Fold Cross Validation
    # shuffle : 데이터를 섞은 다음에 Fold로 나눈다

    scores = cross_val_score(grid_model, X, y, cv=skf, scoring="f1")

    print("skf 방식의 교차 검증 결과 : ", scores)
    print("skf 방식의 교차 검증 결과의 평균 : ", scores.mean())

    from sklearn.metrics import (
        confusion_matrix,
        classification_report,
        accuracy_score,
        precision_score,
        recall_score,
    )

    print("실제 정답 분포:")
    print(y_test.value_counts())

    print("예측 결과 분포:")
    print(pd.Series(pred).value_counts())

    print("Confusion Matrix:")
    print(confusion_matrix(y_test, pred))

    print("Classification Report:")
    print(classification_report(y_test, pred))

    print("F1 Macro:", f1_score(y_test, pred, average="macro"))
    print("F1 Weighted:", f1_score(y_test, pred, average="weighted"))

    print("Accuracy:", accuracy_score(y_test, pred))
    print("Precision:", precision_score(y_test, pred))
    print("Recall:", recall_score(y_test, pred))

    return templates.TemplateResponse(request=request, name="pages/planner/result.html")


@router.get("/planner/personalized")
def planner_personalized(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/planner/personalized.html"
    )


@router.get("/planner/edit")
def planner_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit.html")


@router.get("/planner/edit-result")
def planner_edit_result(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/planner/edit_result.html"
    )


@router.get("/preview/result-2")
def preview_result_2(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/preview/result_2.html"
    )


@router.get("/preview/result-3")
def preview_result_3(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/preview/result_3.html"
    )


@router.get("/planner/edit/jeju")
def planner_edit_jeju(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/planner/edit_jeju.html"
    )


@router.get("/planner/edit-result/jeju")
def planner_edit_result_jeju(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/planner/edit_result_jeju.html"
    )


@router.get("/planner/edit/seoul")
def planner_edit_seoul(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/planner/edit_seoul.html"
    )


@router.get("/planner/edit-result/seoul")
def planner_edit_result_seoul(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/planner/edit_result_seoul.html"
    )


# 휴지통
# 여기서 에러. 문자열이라 가공해줘야됨.
# print('condition_check : ', result.content.condition_check)

# condition_check_start_index = result.content.find("condition_check") # index 반환
# condition_check_len = len("condition_check")
# text_slice = condition_check_start_index + condition_check_len
# start_slice = 4
# end_slice = start_slice + 2
# analysis_index = result.content.find("분석결과")
# analysis_result = result.content[analysis_index - 1:]
# print("condition_check_start_index : ", condition_check_start_index)
# print("condition_check_len : ", condition_check_len)
# # print(condition_check_total_len)
# condition_check = result.content[(text_slice + start_slice):(text_slice + end_slice)]
# print('condition_check:', condition_check)
# print('-'*30)
# print('result : ', result.content)
# # result.content = condition_check, 분석결과, 질문 모두 포함
# print('-'*30)
# print("분석결과:", analysis_result)
