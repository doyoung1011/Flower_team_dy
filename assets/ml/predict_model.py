import math
import pickle
from pathlib import Path
from typing import Any

import pandas as pd

from assets.ml.preprocess import preprocess_features


# ============================================================
# 1. 모델 파일 경로
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "travel_model.pkl"


# ============================================================
# 2. 저장된 모델 불러오기
# ============================================================

def get_model():
    """학습이 완료된 모델과 학습 당시 설정을 불러온다.

    예측 단계에서는 모델을 재학습하지 않는다.
    pickle은 신뢰할 수 있는 프로젝트 내부 파일만 로드해야 한다.
    """

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"모델 파일을 찾을 수 없습니다: {MODEL_PATH}"
        )

    with MODEL_PATH.open("rb") as file:
        model_data = pickle.load(file)

    if not isinstance(model_data, dict):
        raise TypeError("모델 파일의 최상위 데이터는 dict 형태여야 합니다.")

    required_keys = (
        "model",
        "feature_columns",
        "feature_spec",
        "visit_type_codes",
    )
    missing_keys = [key for key in required_keys if key not in model_data]

    if missing_keys:
        raise ValueError(
            f"모델 파일에 필요한 정보가 없습니다: {missing_keys}"
        )

    if not model_data["feature_columns"]:
        raise ValueError("모델 파일의 feature_columns가 비어 있습니다.")

    if not model_data["visit_type_codes"]:
        raise ValueError("모델 파일의 visit_type_codes가 비어 있습니다.")

    if len(model_data["feature_columns"]) != len(set(model_data["feature_columns"])):
        raise ValueError("모델 파일의 feature_columns에 중복 항목이 있습니다.")

    if len(model_data["visit_type_codes"]) != len(set(model_data["visit_type_codes"])):
        raise ValueError("모델 파일의 visit_type_codes에 중복 항목이 있습니다.")

    model = model_data["model"]
    if not hasattr(model, "predict_proba") or not hasattr(model, "classes_"):
        raise TypeError("저장된 모델에 predict_proba 또는 classes_가 없습니다.")

    return model_data


# ============================================================
# 3. 방문 유형별 예측 데이터 생성
# ============================================================

def get_predict_input(
    user_features: dict[str, Any],
    visit_type_codes: list,
) -> pd.DataFrame:
    """사용자 목적·동기는 유지하고 방문 유형만 바꾼 예측 행을 만든다."""

    if not isinstance(user_features, dict):
        raise TypeError("user_features는 dict 형태여야 합니다.")

    required_input_keys = (
        "TRAVEL_PURPOSE",
        "TRAVEL_MOTIVE_1",
        "TRAVEL_MOTIVE_2",
        "TRAVEL_MOTIVE_3",
    )
    missing_input_keys = [
        key for key in required_input_keys if key not in user_features
    ]
    if missing_input_keys:
        raise ValueError(
            f"예측 입력에 필요한 항목이 없습니다: {missing_input_keys}"
        )

    if not visit_type_codes:
        raise ValueError("예측할 방문 유형 코드가 없습니다.")

    predict_rows = []
    for visit_type in visit_type_codes:
        row = user_features.copy()
        row["VISIT_AREA_TYPE_CD"] = visit_type
        predict_rows.append(row)

    return pd.DataFrame(predict_rows)


# ============================================================
# 4. 방문 유형별 만족도 예측
# ============================================================

def predict_type_scores(user_features: dict[str, Any]) -> dict[str, float]:
    """사용자 목적·동기 입력을 바탕으로 방문 유형별 만족 클래스 점수를 반환한다.

    주의:
    - 현재 ML 모델의 분류 성능에는 한계가 있으므로 실험용 점수로 해석한다.
    - 목적·동기 코드가 None이면 전처리 결과가 0으로 처리될 수 있다.
      이 경우 점수는 사용자 취향이 반영된 개인화 결과가 아니다.
    - 방문 유형별 점수는 각각의 독립적인 예측값이므로 합계가 1일 필요는 없다.
    """

    model_data = get_model()
    model = model_data["model"]
    feature_columns = list(model_data["feature_columns"])
    visit_type_codes = list(model_data["visit_type_codes"])

    raw_input = get_predict_input(user_features, visit_type_codes)

    # 학습과 예측에서 반드시 동일한 전처리 함수를 사용한다.
    X_predict = preprocess_features(raw_input)

    if not isinstance(X_predict, pd.DataFrame):
        raise TypeError("preprocess_features()는 pandas DataFrame을 반환해야 합니다.")

    if X_predict.columns.duplicated().any():
        raise ValueError("전처리된 예측 데이터에 중복 특성 컬럼이 있습니다.")

    missing_columns = [
        column for column in feature_columns if column not in X_predict.columns
    ]
    extra_columns = [
        column for column in X_predict.columns if column not in feature_columns
    ]
    if missing_columns or extra_columns:
        raise ValueError(
            "학습 데이터와 예측 데이터의 특성 구성이 다릅니다. "
            f"누락 컬럼: {missing_columns}, 추가 컬럼: {extra_columns}"
        )

    # 학습 당시 저장한 컬럼 순서와 정확히 맞춘다.
    X_predict = X_predict.reindex(columns=feature_columns)

    classes = list(model.classes_)
    if 1 not in classes:
        raise ValueError("모델에서 만족(1) 클래스를 찾을 수 없습니다.")

    positive_index = classes.index(1)
    probabilities = model.predict_proba(X_predict)[:, positive_index]

    if len(probabilities) != len(visit_type_codes):
        raise ValueError(
            "예측 결과 행 수와 방문 유형 코드 개수가 일치하지 않습니다."
        )

    if not all(math.isfinite(float(value)) for value in probabilities):
        raise ValueError("예측 결과에 유효하지 않은 점수가 포함되어 있습니다.")

    return {
        f"방문유형_{visit_type}": float(probability)
        for visit_type, probability in zip(visit_type_codes, probabilities)
    }


# ============================================================
# 5. 단독 실행 테스트
# ============================================================

if __name__ == "__main__":
    sample_user = {
        "TRAVEL_PURPOSE": "1;2;4",
        "TRAVEL_MOTIVE_1": 2,
        "TRAVEL_MOTIVE_2": 0,
        "TRAVEL_MOTIVE_3": 0,
    }

    # 두 번 호출하여 같은 입력의 예측 결과가 일관적인지 확인한다.
    # 현재 get_model()은 호출할 때마다 pickle을 다시 읽는다.
    result_1 = predict_type_scores(sample_user)
    result_2 = predict_type_scores(sample_user)

    print("\n[동일 입력 예측 일관성 검증]")
    all_same = True
    max_difference = 0.0

    for visit_type in result_1:
        score_1 = result_1[visit_type]
        score_2 = result_2[visit_type]
        difference = abs(score_1 - score_2)
        max_difference = max(max_difference, difference)

        is_same = math.isclose(
            score_1,
            score_2,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )
        all_same = all_same and is_same

        print(
            f"{visit_type}: {score_1:.12f} / {score_2:.12f} "
            f"(차이: {difference:.15f})"
        )

    print("\n최대 오차:", max_difference)
    if all_same:
        print("\n검증 성공: 동일 입력에 동일한 예측 결과 반환")
    else:
        print("\n검증 실패: 예측 결과 차이 확인 필요")
