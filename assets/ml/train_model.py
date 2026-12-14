import pickle
from datetime import datetime
from pathlib import Path

import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    confusion_matrix,
    classification_report,
    roc_auc_score,
    average_precision_score,
    balanced_accuracy_score,
    accuracy_score,
)

# 실행 방식: 프로젝트 루트에서 python assets/ml/train_model.py
from preprocess import preprocess_features, get_feature_spec

# ============================================================
# 1. 경로 및 설정
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_PATH = Path(__file__).resolve().parent / "models" / "travel_model.pkl"

RANDOM_STATE = 42
TEST_SIZE = 0.2
SATISFACTION_THRESHOLD = 4

REQUIRED_COLUMNS = [
    "TRAVELER_ID",
    "TRAVEL_ID",
    "TRAVEL_PURPOSE",
    "TRAVEL_MOTIVE_1",
    "TRAVEL_MOTIVE_2",
    "TRAVEL_MOTIVE_3",
    "VISIT_AREA_TYPE_CD",
    "DGSTFN",
]


# ============================================================
# 2. JOIN 완료 데이터 로드
# ============================================================


def get_train_data(prefix="TN"):
    """prepare_data.py에서 생성한 JOINED CSV를 읽는다.

    prefix는 TN 또는 VL만 허용한다. ID는 그룹 분리 및 데이터 추적을
    위해 문자열로 유지한다.
    """

    prefix = str(prefix).upper()
    if prefix not in {"TN", "VL"}:
        raise ValueError("prefix는 'TN' 또는 'VL'이어야 합니다.")

    joined_path = DATA_DIR / f"{prefix}_JOINED.csv"
    if not joined_path.is_file():
        raise FileNotFoundError(
            f"JOIN 완료 파일을 찾을 수 없습니다: {joined_path}\n"
            "먼저 프로젝트 루트에서 python assets/ml/prepare_data.py를 실행하세요."
        )

    data = pd.read_csv(
        joined_path,
        dtype={"TRAVELER_ID": "string", "TRAVEL_ID": "string"},
    )

    missing_columns = [
        column for column in REQUIRED_COLUMNS if column not in data.columns
    ]
    if missing_columns:
        raise ValueError(
            f"{joined_path.name}에 필요한 컬럼이 없습니다: {missing_columns}"
        )

    data = data[REQUIRED_COLUMNS].copy()

    # ID 공백을 제거하고 빈 문자열은 결측으로 취급한다.
    for column in ["TRAVELER_ID", "TRAVEL_ID"]:
        data[column] = data[column].astype("string").str.strip()
        data[column] = data[column].replace("", pd.NA)

    print("\n" + "=" * 55)
    print(f"[{prefix} JOIN 데이터 로드]")
    print("파일:", joined_path)
    print("데이터 크기:", data.shape)
    print("고유 여행자 수:", data["TRAVELER_ID"].nunique())
    print("고유 여행 수:", data["TRAVEL_ID"].nunique())
    print("여행자 ID 결측:", data["TRAVELER_ID"].isna().sum())
    print("여행 ID 결측:", data["TRAVEL_ID"].isna().sum())
    print("DGSTFN 원본 결측:", data["DGSTFN"].isna().sum())
    print("=" * 55)

    return data


def analyze_purpose_raw_format(data):

    column = "TRAVEL_PURPOSE"

    purpose = data[column]

    print("\n" + "=" * 50)
    print("[여행 목적 원본 데이터 형태]")
    print("=" * 50)

    print("전체 행:", len(purpose))
    print("실제 결측:", purpose.isna().sum())

    empty_string = purpose.astype("string").str.strip() == ""

    print("빈 문자열:", empty_string.sum())

    text = purpose.dropna().astype(str).str.strip()

    print("끝에 세미콜론 존재:", text.str.endswith(";").sum())

    print("연속 세미콜론 존재:", text.str.contains(";;", regex=False).sum())

    print("세미콜론 포함 행:", text.str.contains(";", regex=False).sum())

    print("\n[원본 값 예시]")
    print(purpose.dropna().head(20).to_string(index=False))

    print("\n[고유 원본 값 일부]")
    print(purpose.dropna().value_counts().head(20).to_string())

    print("=" * 50)


# ============================================================
# 입력 특성 품질 진단
# ============================================================


def analyze_feature_input_quality(data, X, dataset_name="TN"):

    spec = get_feature_spec()

    print("\n" + "=" * 55)
    print(f"[{dataset_name} 입력 특성 품질 진단]")
    print("=" * 55)

    def classify_code(value, valid_codes):

        if pd.isna(value):
            return "결측"

        if str(value).strip() == "":
            return "결측"

        try:
            numeric = float(value)
        except (ValueError, TypeError, OverflowError):
            return "변환 실패"

        if not numeric.is_integer():
            return "소수 코드"

        code = int(numeric)

        if code not in valid_codes:
            return "허용되지 않은 코드"

        return "정상"

    # --------------------------------------------------------
    # 1. 여행 목적 코드 검사
    # --------------------------------------------------------

    purpose_column = spec["purpose_column"]

    purpose_status = {
        "정상": 0,
        "결측": 0,
        "변환 실패": 0,
        "소수 코드": 0,
        "허용되지 않은 코드": 0,
    }

    for value in data[purpose_column]:

        if isinstance(value, str):
            values = [item.strip() for item in value.split(";") if item.strip()]
        elif isinstance(value, (list, tuple, set)):
            values = list(value)
        elif pd.isna(value):
            values = []
        else:
            values = [value]

        for item in values:

            status = classify_code(item, spec["purpose_codes"])

            purpose_status[status] += 1

    print("\n[여행 목적 코드]")
    print(purpose_status)

    # --------------------------------------------------------
    # 2. 여행 동기 코드 검사
    # --------------------------------------------------------

    print("\n[여행 동기 코드]")

    for column in spec["motive_columns"]:

        status_counts = {
            "정상": 0,
            "결측": 0,
            "변환 실패": 0,
            "소수 코드": 0,
            "허용되지 않은 코드": 0,
        }

        for value in data[column]:

            status = classify_code(value, spec["motive_codes"])

            status_counts[status] += 1

        print(column, status_counts)

    # --------------------------------------------------------
    # 3. 방문 유형 코드 검사
    # --------------------------------------------------------

    visit_column = spec["visit_type_column"]

    visit_status = {
        "정상": 0,
        "결측": 0,
        "변환 실패": 0,
        "소수 코드": 0,
        "허용되지 않은 코드": 0,
    }

    for value in data[visit_column]:

        status = classify_code(value, spec["visit_type_codes"])

        visit_status[status] += 1

    print("\n[방문 유형 코드]")
    print(visit_status)

    # --------------------------------------------------------
    # 4. 전처리 후 그룹별 전체 0인 행 확인
    # --------------------------------------------------------

    purpose_zero = X[spec["purpose_features"]].sum(axis=1) == 0

    motive_zero = X[spec["motive_features"]].sum(axis=1) == 0

    visit_zero = X[spec["visit_type_features"]].sum(axis=1) == 0

    total = len(X)

    print("\n[전처리 후 그룹별 전체 0인 행]")

    print(
        "여행 목적 전체 0:",
        int(purpose_zero.sum()),
        f"({purpose_zero.mean() * 100:.2f}%)",
    )

    print(
        "여행 동기 전체 0:",
        int(motive_zero.sum()),
        f"({motive_zero.mean() * 100:.2f}%)",
    )

    print(
        "방문 유형 전체 0:", int(visit_zero.sum()), f"({visit_zero.mean() * 100:.2f}%)"
    )

    # --------------------------------------------------------
    # 5. 특성 구조 및 값 검증
    # --------------------------------------------------------

    print("\n[특성 구조 검증]")

    print("입력 행 수:", len(data))
    print("출력 행 수:", len(X))
    print("특성 개수:", len(X.columns))
    print("중복 컬럼:", X.columns.duplicated().sum())
    print("결측값:", X.isna().sum().sum())

    invalid_values = ~X.isin([0, 1])

    print("0 또는 1이 아닌 특성값:", int(invalid_values.sum().sum()))

    print("인덱스 일치:", data.index.equals(X.index))

    print("=" * 55)


def analyze_feature_distribution(X, train_data):
    """
    64개 특성이 실제 데이터에서 얼마나 사용되는지 확인한다.
    """

    spec = get_feature_spec()

    total_rows = len(X)

    print("\n" + "=" * 60)
    print("[특성별 데이터 분포 분석]")
    print("=" * 60)

    # ------------------------------------------------
    # 1. 여행 목적
    # ------------------------------------------------

    purpose_columns = spec["purpose_features"]

    print("\n[여행 목적별 사용 빈도]")

    purpose_result = pd.DataFrame(
        {
            "사용 건수": X[purpose_columns].sum(),
            "사용 비율(%)": X[purpose_columns].mean() * 100,
        }
    )

    purpose_result = purpose_result.sort_values("사용 건수", ascending=False)

    print(purpose_result.round(2).to_string())

    purpose_zero = (X[purpose_columns].sum(axis=1) == 0).sum()

    print(
        "여행 목적이 하나도 없는 행:",
        purpose_zero,
        f"({purpose_zero / total_rows * 100:.2f}%)",
    )

    # ------------------------------------------------
    # 2. 여행 동기
    # ------------------------------------------------

    motive_columns = spec["motive_features"]

    print("\n[여행 동기별 사용 빈도]")

    motive_result = pd.DataFrame(
        {
            "사용 건수": X[motive_columns].sum(),
            "사용 비율(%)": X[motive_columns].mean() * 100,
        }
    )

    motive_result = motive_result.sort_values("사용 건수", ascending=False)

    print(motive_result.round(2).to_string())

    # 동기 1~3 각각의 결측성 확인
    for index in range(1, 4):

        columns = [f"MOTIVE{index}_{code}" for code in spec["motive_codes"]]

        zero_count = (X[columns].sum(axis=1) == 0).sum()

        print(
            f"MOTIVE{index} 전체 0인 행:",
            zero_count,
            f"({zero_count / total_rows * 100:.2f}%)",
        )

    # ------------------------------------------------
    # 3. 방문 유형
    # ------------------------------------------------

    visit_columns = spec["visit_type_features"]

    print("\n[방문 유형별 사용 빈도]")

    visit_result = pd.DataFrame(
        {
            "사용 건수": X[visit_columns].sum(),
            "사용 비율(%)": X[visit_columns].mean() * 100,
        }
    )

    visit_result = visit_result.sort_values("사용 건수", ascending=False)

    print(visit_result.round(2).to_string())

    visit_zero = (X[visit_columns].sum(axis=1) == 0).sum()

    print(
        "방문 유형이 하나도 없는 행:",
        visit_zero,
        f"({visit_zero / total_rows * 100:.2f}%)",
    )

    # ------------------------------------------------
    # 4. 행별 활성화 특성 개수
    # ------------------------------------------------

    print("\n[행별 활성화 특성 개수]")

    purpose_count = X[purpose_columns].sum(axis=1)
    motive_count = X[motive_columns].sum(axis=1)
    visit_count = X[visit_columns].sum(axis=1)

    print("\n여행 목적:")
    print(purpose_count.value_counts().sort_index().to_string())

    print("\n여행 동기:")
    print(motive_count.value_counts().sort_index().to_string())

    print("\n방문 유형:")
    print(visit_count.value_counts().sort_index().to_string())

    print("\n" + "=" * 60)

    # ------------------------------------------------
    # 5. 여행 목적 6개 이상 선택된 행의 원본 데이터 확인
    # ------------------------------------------------

    print("\n[여행 목적 6개 이상 선택된 행의 원본 데이터 확인]")

    many_purpose_index = purpose_count[purpose_count >= 6].index

    print("해당 행 수:", len(many_purpose_index))

    print(train_data.loc[many_purpose_index, ["TRAVEL_PURPOSE"]].head(20).to_string())


# ============================================================
# DGSTFN 원점수 분포 확인
# ============================================================


def analyze_satisfaction_distribution(train_data):
    """
    DGSTFN의 1~5점 원점수 분포를 확인한다.

    전체 데이터와 실제 추천 대상 방문 유형을 구분해서 확인한다.
    """

    spec = get_feature_spec()

    def print_distribution(data, title):

        scores = pd.to_numeric(data["DGSTFN"], errors="coerce")

        valid_scores = scores[scores.isin([1, 2, 3, 4, 5])]

        counts = (
            valid_scores.value_counts()
            .reindex([1, 2, 3, 4, 5], fill_value=0)
            .sort_index()
        )

        total_valid = len(valid_scores)

        result = pd.DataFrame(
            {
                "건수": counts,
                "비율(%)": (counts / total_valid * 100 if total_valid > 0 else 0),
            }
        )

        print("\n" + "=" * 50)
        print(f"[{title}]")
        print("전체 행 수:", len(data))
        print("유효 점수(1~5):", total_valid)
        print("결측 또는 숫자 변환 실패:", scores.isna().sum())
        print("범위 밖 점수:", (scores.notna() & ~scores.isin([1, 2, 3, 4, 5])).sum())

        print("\n[점수별 분포]")
        print(result.round(2).to_string())

        print(
            "\n평균 만족도:",
            round(valid_scores.mean(), 3) if total_valid > 0 else "계산 불가",
        )

        print("중앙값:", valid_scores.median() if total_valid > 0 else "계산 불가")

    # 1. 조인된 전체 데이터
    print_distribution(train_data, "전체 방문지 데이터")

    # 2. 실제 모델 추천 대상 데이터
    filtered = train_data.copy()

    filtered["VISIT_AREA_TYPE_CD"] = pd.to_numeric(
        filtered["VISIT_AREA_TYPE_CD"], errors="coerce"
    )

    filtered = filtered[
        filtered["VISIT_AREA_TYPE_CD"].isin(spec["visit_type_codes"])
    ].copy()

    filtered = filtered.dropna(subset=["TRAVELER_ID"])

    print_distribution(filtered, "모델 추천 대상 방문지 데이터")
    
def analyze_feature_satisfaction(X_train, y_train):
    """
    각 특성이 활성화된 경우와 비활성화된 경우의
    만족도 비율을 비교한다.
    """

    result = []

    for column in X_train.columns:

        active = X_train[column] == 1
        inactive = X_train[column] == 0

        active_count = int(active.sum())
        inactive_count = int(inactive.sum())

        active_rate = y_train[active].mean() * 100
        inactive_rate = y_train[inactive].mean() * 100

        result.append({
            "특성": column,
            "활성 건수": active_count,
            "활성 만족률(%)": round(active_rate, 2),
            "비활성 건수": inactive_count,
            "비활성 만족률(%)": round(inactive_rate, 2),
            "만족률 차이(%p)": round(
                active_rate - inactive_rate, 2
            ),
        })

    result = pd.DataFrame(result)

    result = result.sort_values(
        "만족률 차이(%p)",
        ascending=False
    )

    print("\n[특성별 만족도 차이 - 높은 순]")
    print(result.head(20).to_string(index=False))

    print("\n[특성별 만족도 차이 - 낮은 순]")
    print(
        result.tail(20)
        .sort_values("만족률 차이(%p)")
        .to_string(index=False)
    )

    return result


# ============================================================
# 3. 학습 데이터 전처리
# ============================================================


def prepare_train_data(train_data, dataset_name="데이터"):
    """정답과 방문 유형을 검증한 뒤 공통 64개 특성을 생성한다."""

    data = train_data.copy()
    original_count = len(data)

    # 만족도는 숫자 변환 후 1~5의 정수만 유효한 정답으로 인정한다.
    data["DGSTFN"] = pd.to_numeric(data["DGSTFN"], errors="coerce")
    valid_satisfaction = (
        data["DGSTFN"].notna()
        & data["DGSTFN"].between(1, 5)
        & (data["DGSTFN"] % 1 == 0)
    )
    missing_or_invalid_satisfaction = int((~valid_satisfaction).sum())
    data = data.loc[valid_satisfaction].copy()

    # 방문 유형은 공통 특성 정의에 있는 1~13 코드만 사용한다.
    spec = get_feature_spec()
    data["VISIT_AREA_TYPE_CD"] = pd.to_numeric(
        data["VISIT_AREA_TYPE_CD"], errors="coerce"
    )
    valid_visit_type = data["VISIT_AREA_TYPE_CD"].notna() & data[
        "VISIT_AREA_TYPE_CD"
    ].isin(spec["visit_type_codes"])
    invalid_visit_type = int((~valid_visit_type).sum())
    data = data.loc[valid_visit_type].copy()

    # 그룹 분리에 필요한 여행자 ID가 없는 행은 사용할 수 없다.
    missing_traveler_id = int(data["TRAVELER_ID"].isna().sum())
    data = data.dropna(subset=["TRAVELER_ID"]).copy()

    if data.empty:
        raise ValueError(
            f"{dataset_name}: 정답·방문 유형·여행자 ID 검증 후 데이터가 없습니다."
        )

    # 만족도 4~5는 만족(1), 1~3은 불만족(0)
    y = (data["DGSTFN"] >= SATISFACTION_THRESHOLD).astype(int)

    # ID와 정답 컬럼은 preprocess_features에서 입력 특성으로 사용하지 않는다.
    X = preprocess_features(data)

    if not X.index.equals(y.index):
        raise ValueError("X와 y의 인덱스가 일치하지 않습니다.")
    if X.isna().any().any():
        raise ValueError("전처리 결과에 결측값이 존재합니다.")
    if len(X.columns) != 64:
        raise ValueError(f"특성 개수가 64개가 아닙니다: {len(X.columns)}")
    if "TRAVELER_ID" in X.columns or "TRAVEL_ID" in X.columns or "DGSTFN" in X.columns:
        raise ValueError("ID 또는 정답 컬럼이 모델 입력 특성에 포함되어 있습니다.")

    print(f"\n[{dataset_name} 전처리 결과]")
    print("처리 전 행 수:", original_count)
    print("정답 결측/범위 오류/소수값 제외:", missing_or_invalid_satisfaction)
    print("방문 유형 오류/범위 밖 제외:", invalid_visit_type)
    print("여행자 ID 결측 제외:", missing_traveler_id)
    print("최종 데이터:", data.shape)
    print("X 크기:", X.shape)
    print("y 크기:", y.shape)
    print("특성 개수:", len(X.columns))
    print("정답 분포 (0=불만족, 1=만족):")
    print(y.value_counts().sort_index().to_string())
    print("만족 비율:", round(float(y.mean()), 4))

    if y.nunique() < 2:
        raise ValueError(
            f"{dataset_name}: 만족/불만족 중 한 클래스만 존재하여 분류 평가를 할 수 없습니다."
        )

    return data, X, y


# ============================================================
# 4. 여행자 단위 학습/테스트 분리
# ============================================================


def split_by_traveler(train_data, X, y):
    """동일 TRAVELER_ID가 학습/테스트 양쪽에 섞이지 않게 분리한다."""

    groups = train_data["TRAVELER_ID"]
    if not (X.index.equals(y.index) and y.index.equals(groups.index)):
        raise ValueError("X, y, TRAVELER_ID의 인덱스가 일치하지 않습니다.")

    splitter = GroupShuffleSplit(
        n_splits=50,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )

    total_positive_ratio = y.mean()
    selected_split = None
    selected_difference = float("inf")

    for train_idx, test_idx in splitter.split(X, y, groups=groups):
        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        if y_train.nunique() < 2 or y_test.nunique() < 2:
            continue

        difference = abs(y_test.mean() - total_positive_ratio)
        if difference < selected_difference:
            selected_difference = difference
            selected_split = (train_idx, test_idx)

    if selected_split is None:
        raise ValueError(
            "두 클래스가 모두 포함된 여행자 그룹 분할을 찾지 못했습니다. "
            "여행자별 데이터와 정답 분포를 확인하세요."
        )

    train_idx, test_idx = selected_split
    X_train = X.iloc[train_idx].copy()
    X_test = X.iloc[test_idx].copy()
    y_train = y.iloc[train_idx].copy()
    y_test = y.iloc[test_idx].copy()

    train_ids = set(groups.iloc[train_idx].dropna())
    test_ids = set(groups.iloc[test_idx].dropna())
    overlap = train_ids.intersection(test_ids)

    if overlap:
        raise ValueError(
            f"학습/테스트에 동일한 TRAVELER_ID가 있습니다: {len(overlap)}명"
        )

    print("\n[여행자 그룹 분리 결과]")
    print("학습 데이터:", X_train.shape)
    print("테스트 데이터:", X_test.shape)
    print("학습 여행자 수:", len(train_ids))
    print("테스트 여행자 수:", len(test_ids))
    print("중복 여행자 수:", len(overlap))
    print("학습 정답 분포:", y_train.value_counts().sort_index().to_dict())
    print("테스트 정답 분포:", y_test.value_counts().sort_index().to_dict())
    print("학습 만족 비율:", round(float(y_train.mean()), 4))
    print("테스트 만족 비율:", round(float(y_test.mean()), 4))

    return X_train, X_test, y_train, y_test


# ============================================================
# 5. 공통 모델 평가
# ============================================================


def analyze_prediction_probability(y_true, y_proba, dataset_name="평가"):
    result = pd.DataFrame(
        {"actual": y_true.to_numpy(), "probability": y_proba},
        index=y_true.index,
    )

    print(f"\n[{dataset_name} 예측 확률 분포]")
    print(result["probability"].describe())
    print("\n[실제 만족 여부별 예측 확률]")
    print(
        result.groupby("actual")["probability"].agg(
            ["count", "mean", "std", "min", "max"]
        )
    )

    result["probability_group"] = pd.cut(
        result["probability"],
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        include_lowest=True,
    )
    print("\n[예측 확률 구간별 실제 만족 비율]")
    print(
        result.groupby("probability_group", observed=False)["actual"].agg(
            ["count", "mean"]
        )
    )
    return result


def evaluate_model(model, X_eval, y_eval, dataset_name="평가"):
    """이미 학습된 모델을 평가한다. 이 함수에서는 fit을 호출하지 않는다."""

    if len(X_eval) == 0:
        raise ValueError(f"{dataset_name}: 평가할 데이터가 없습니다.")
    if X_eval.columns.tolist() != list(model.feature_names_in_):
        raise ValueError(
            f"{dataset_name}: 모델 학습 특성과 평가 특성의 컬럼/순서가 다릅니다."
        )
    if y_eval.nunique() < 2:
        print(
            f"\n[{dataset_name}] 두 클래스 중 하나가 없어 ROC-AUC 등 이진 분류 평가를 생략합니다."
        )
        print("평가 행 수:", len(y_eval))
        print("정답 분포:", y_eval.value_counts().sort_index().to_dict())
        return None

    y_pred = model.predict(X_eval)
    positive_class_index = list(model.classes_).index(1)
    y_proba = model.predict_proba(X_eval)[:, positive_class_index]

    print("\n" + "=" * 55)
    print(f"[{dataset_name} 모델 평가]")
    print("평가 행 수:", len(y_eval))
    print("정답 분포:", y_eval.value_counts().sort_index().to_dict())
    print("Accuracy:", round(accuracy_score(y_eval, y_pred), 5))
    print("F1:", round(f1_score(y_eval, y_pred, zero_division=0), 5))
    print("Precision:", round(precision_score(y_eval, y_pred, zero_division=0), 5))
    print("Recall:", round(recall_score(y_eval, y_pred, zero_division=0), 5))
    print("Balanced Accuracy:", round(balanced_accuracy_score(y_eval, y_pred), 5))
    print("ROC-AUC:", round(roc_auc_score(y_eval, y_proba), 5))
    print("Average Precision:", round(average_precision_score(y_eval, y_proba), 5))
    print("\n혼동 행렬 (행=실제, 열=예측 / 순서 0, 1):")
    print(confusion_matrix(y_eval, y_pred, labels=[0, 1]))
    print("\n분류 보고서:")
    print(classification_report(y_eval, y_pred, labels=[0, 1], zero_division=0))

    # 전부 만족(1)으로 예측하는 단순 기준선도 동일 평가 데이터에서 비교한다.
    baseline_pred = [1] * len(y_eval)
    print(
        "항상 만족(1) 기준선 Accuracy:", round(accuracy_score(y_eval, baseline_pred), 5)
    )
    print(
        "항상 만족(1) 기준선 F1:",
        round(f1_score(y_eval, baseline_pred, zero_division=0), 5),
    )
    print(
        "항상 만족(1) 기준선 Balanced Accuracy:",
        round(balanced_accuracy_score(y_eval, baseline_pred), 5),
    )
    print("=" * 55)

    probability_result = analyze_prediction_probability(y_eval, y_proba, dataset_name)
    return {
        "y_pred": y_pred,
        "y_proba": y_proba,
        "probability_result": probability_result,
    }


# ============================================================
# 6. 모델 학습
# ============================================================


def train_and_evaluate(X_train, X_test, y_train, y_test):
    """TN 학습 데이터로 RandomForest를 학습하고 TN 검증 데이터로 평가한다."""

    model = RandomForestClassifier(
        n_estimators=100,
        class_weight="balanced_subsample",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    evaluate_model(model, X_test, y_test, dataset_name="TN 내부 검증")
    return model


# ============================================================
# 7. 특성 중요도 및 방문 유형 분석
# ============================================================


def analyze_feature_importance(model, X):
    """RandomForest가 사용한 특성 중요도를 출력한다."""

    importance = pd.DataFrame(
        {
            "feature": X.columns,
            "importance": model.feature_importances_,
        }
    ).sort_values(by="importance", ascending=False)

    print("\n[상위 20개 특성 중요도]")
    print(importance.head(20).to_string(index=False))

    importance["group"] = importance["feature"].apply(
        lambda name: (
            "여행 목적"
            if name.startswith("PURPOSE_")
            else (
                "여행 동기"
                if name.startswith("MOTIVE")
                else "방문 유형" if name.startswith("VISIT_TYPE_") else "기타"
            )
        )
    )
    print("\n[특성 그룹별 중요도]")
    print(importance.groupby("group")["importance"].sum().sort_values(ascending=False))
    return importance


def analyze_visit_type(train_data):
    """방문 유형별 만족도 비율을 확인한다."""

    data = train_data.copy()
    data["high_satisfaction"] = (data["DGSTFN"] >= SATISFACTION_THRESHOLD).astype(int)

    result = (
        data.groupby("VISIT_AREA_TYPE_CD")
        .agg(
            total=("high_satisfaction", "size"),
            high_count=("high_satisfaction", "sum"),
            high_rate=("high_satisfaction", "mean"),
        )
        .sort_values("high_rate", ascending=False)
    )

    result["high_rate"] = (result["high_rate"] * 100).round(2)
    print("\n[방문 유형별 만족도]")
    print(result.to_string())
    return result


# ============================================================
# 여행 목적 + 방문 유형 조합별 만족도 분석
# ============================================================

def analyze_purpose_visit_combination(
    X_train,
    y_train,
    min_samples=30
):
    """
    여행 목적과 방문 유형이 함께 나타나는 경우의
    만족도 비율을 분석한다.

    학습 데이터만 사용한다.

    min_samples:
        분석 결과에 포함할 최소 조합 건수
    """

    # 학습 입력과 정답의 인덱스 일치 확인
    if not X_train.index.equals(y_train.index):
        raise ValueError(
            "X_train과 y_train의 인덱스가 일치하지 않습니다."
        )

    # 여행 목적 특성 목록
    purpose_columns = [
        column
        for column in X_train.columns
        if column.startswith("PURPOSE_")
    ]

    # 방문 유형 특성 목록
    visit_columns = [
        column
        for column in X_train.columns
        if column.startswith("VISIT_TYPE_")
    ]

    if not purpose_columns or not visit_columns:
        raise ValueError(
            "여행 목적 또는 방문 유형 특성을 찾을 수 없습니다."
        )

    # 학습 데이터 전체 만족률
    baseline_rate = y_train.mean() * 100

    results = []

    # 모든 여행 목적과 방문 유형 조합 확인
    for purpose in purpose_columns:

        for visit_type in visit_columns:

            # 두 특성이 모두 활성화된 행
            condition = (
                (X_train[purpose] == 1)
                & (X_train[visit_type] == 1)
            )

            # 해당 조합의 정답 데이터
            combination_y = y_train.loc[condition]

            total_count = len(combination_y)

            # 해당 조합의 데이터가 없으면 제외
            if total_count == 0:
                continue

            satisfaction_rate = (
                combination_y.mean() * 100
            )

            difference = (
                satisfaction_rate - baseline_rate
            )

            results.append({
                "여행 목적": purpose,
                "방문 유형": visit_type,
                "조합 건수": total_count,
                "만족 건수": int(combination_y.sum()),
                "만족률(%)": round(satisfaction_rate, 2),
                "전체 만족률(%)": round(baseline_rate, 2),
                "만족률 차이(%p)": round(difference, 2)
            })

    result = pd.DataFrame(results)

    if result.empty:
        print("\n분석할 수 있는 조합이 없습니다.")
        return result

    # 최소 표본 수 기준 적용
    valid_result = result[
        result["조합 건수"] >= min_samples
    ].copy()

    excluded_count = len(result) - len(valid_result)

    print("\n" + "=" * 60)
    print("[여행 목적 + 방문 유형 조합별 만족도 분석]")
    print("=" * 60)

    print("전체 조합 수:", len(result))
    print("최소 표본 수:", min_samples)
    print("분석 대상 조합 수:", len(valid_result))
    print("표본 부족으로 제외된 조합 수:", excluded_count)
    print("학습 데이터 전체 만족률:", round(baseline_rate, 2), "%")

    if valid_result.empty:
        print("최소 표본 수를 충족하는 조합이 없습니다.")
        return valid_result

    # 만족률 차이가 높은 조합
    high_result = valid_result.sort_values(
        "만족률 차이(%p)",
        ascending=False
    )

    print("\n[전체 대비 만족률이 높은 조합 TOP 20]")
    print(
        high_result.head(20).to_string(index=False)
    )

    # 만족률 차이가 낮은 조합
    low_result = valid_result.sort_values(
        "만족률 차이(%p)",
        ascending=True
    )

    print("\n[전체 대비 만족률이 낮은 조합 TOP 20]")
    print(
        low_result.head(20).to_string(index=False)
    )

    # 표본 수가 많은 조합
    count_result = valid_result.sort_values(
        "조합 건수",
        ascending=False
    )

    print("\n[조합 건수가 많은 조합 TOP 20]")
    print(
        count_result.head(20).to_string(index=False)
    )

    return valid_result



# ============================================================
# 8. 모델 저장
# ============================================================


def save_model(model, X):
    """모델과 예측에 필요한 설정을 저장한다. 기존 모델은 먼저 백업한다."""

    spec = get_feature_spec()
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    if MODEL_PATH.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = MODEL_PATH.with_name(
            f"{MODEL_PATH.stem}_{timestamp}{MODEL_PATH.suffix}.bak"
        )
        MODEL_PATH.replace(backup_path)
        print("기존 모델 백업:", backup_path)

    model_package = {
        "model": model,
        "feature_columns": list(X.columns),
        "feature_spec": spec,
        "visit_type_codes": spec["visit_type_codes"],
        "satisfaction_threshold": SATISFACTION_THRESHOLD,
    }

    with open(MODEL_PATH, "wb") as file:
        pickle.dump(model_package, file)

    print("새 모델 저장 완료:", MODEL_PATH)
    return MODEL_PATH


# ============================================================
# 9. 실행
# ============================================================


def main():
    # TN만 학습 및 내부 검증에 사용한다.
    tn_raw = get_train_data("TN")

    analyze_purpose_raw_format(tn_raw)

    # DGSTFN 원점수 분포 확인
    analyze_satisfaction_distribution(tn_raw)

    tn_data, X, y = prepare_train_data(tn_raw, dataset_name="TN")

    # 입력 특성 품질 진단
    analyze_feature_input_quality(tn_data, X, dataset_name="TN")

    analyze_feature_distribution(X, tn_data)

    X_train, X_test, y_train, y_test = split_by_traveler(tn_data, X, y)
    
    # 여행 목적 + 방문 유형 조합별 만족도 분석
    combination_result = analyze_purpose_visit_combination(
        X_train,
        y_train,
        min_samples=30
    )
    
    analyze_feature_satisfaction(X_train, y_train)
    
    model = train_and_evaluate(X_train, X_test, y_train, y_test)

    analyze_feature_importance(model, X_train)
    analyze_visit_type(tn_data)

    # VL은 학습하지 않고, 이미 학습된 TN 모델로만 보조 평가한다.
    vl_raw = get_train_data("VL")
    vl_data, X_vl, y_vl = prepare_train_data(vl_raw, dataset_name="VL 보조 평가")

    tn_traveler_ids = set(tn_data["TRAVELER_ID"].dropna())
    vl_traveler_ids = set(vl_data["TRAVELER_ID"].dropna())
    id_overlap = tn_traveler_ids.intersection(vl_traveler_ids)

    print("\n[TN/VL 여행자 ID 교집합]")
    print("중복 여행자 수:", len(id_overlap))

    if id_overlap:
        print(
            "주의: TN과 VL에 같은 TRAVELER_ID가 있어 해당 여행자의 VL 행은 "
            "보조 평가에서 제외합니다."
        )
        vl_keep = ~vl_data["TRAVELER_ID"].isin(id_overlap)
        vl_data = vl_data.loc[vl_keep].copy()
        X_vl = X_vl.loc[vl_keep].copy()
        y_vl = y_vl.loc[vl_keep].copy()

    if len(X_vl) == 0:
        print("VL 보조 평가 생략: 중복 ID 제거 후 평가 데이터가 없습니다.")
    else:
        evaluate_model(model, X_vl, y_vl, dataset_name="VL 보조 평가")

    # 모든 평가가 끝난 뒤 모델 저장
    save_model(model, X)


if __name__ == "__main__":
    main()
