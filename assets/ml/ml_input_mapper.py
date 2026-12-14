"""LLM 분석 결과를 RandomForest 예측 함수의 입력 형태로 바꾼다."""

from typing import Any


def _has_value(value: Any) -> bool:
    """None, 빈 문자열, 빈 배열은 입력하지 않은 값으로 판단한다."""
    if value is None:
        return False
    if isinstance(value, str) and not value.strip():
        return False
    if isinstance(value, (list, tuple, dict)) and not value:
        return False
    return True


def build_ml_input(analysis_result: dict[str, Any]) -> dict[str, Any]:
    """공식 코드가 실제로 전달된 특성만 ML 입력에 넣고 입력 완성도를 표시한다.

    자연어 목적/관심사를 AIHUB 숫자 코드로 임의 변환하지 않는다.
    코드 정의서가 준비되기 전에는 코드가 없으면 ML 예측을 건너뛰게 한다.
    """
    if not isinstance(analysis_result, dict):
        analysis_result = {}

    ml_features = {
        "TRAVEL_PURPOSE": analysis_result.get("여행목적코드"),
        "TRAVEL_MOTIVE_1": analysis_result.get("여행동기코드_1"),
        "TRAVEL_MOTIVE_2": analysis_result.get("여행동기코드_2"),
        "TRAVEL_MOTIVE_3": analysis_result.get("여행동기코드_3"),
    }

    supplied = [key for key, value in ml_features.items() if _has_value(value)]
    missing = [key for key, value in ml_features.items() if not _has_value(value)]

    # 목적 코드와 동기 코드가 모두 있어야 현재 모델 입력이 준비된 것으로 본다.
    quality = "complete" if not missing else ("partial" if supplied else "missing")
    warning = None
    if quality != "complete":
        warning = (
            "여행 목적/동기 공식 코드가 모두 전달되지 않아 ML 예측을 생략했습니다. "
            "자연어를 임의의 코드로 바꾸지 않았습니다."
        )

    return {
        "ml_features": ml_features,
        "input_quality": quality,
        "missing_features": missing,
        "warning": warning,
    }
