
import pickle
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
    roc_auc_score
)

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


# ============================================================
# 2. 학습 데이터 로드 및 조인
# ============================================================

def get_train_data():
    """
    TN 여행 데이터 3개를 조인한다.

    TRAVELER_ID는 그룹 분리를 위해 유지한다.
    """

    df_travel = pd.read_csv(
        DATA_DIR / "TN_TRAVEL.csv",
        sep=","
    )

    df_traveller = pd.read_csv(
        DATA_DIR / "TN_TRAVELLER_MASTER.csv",
        sep=","
    )

    df_visit = pd.read_csv(
        DATA_DIR / "TN_VISIT_AREA_INFO.csv",
        sep=","
    )

    # ----------------------------------------
    # 원본 데이터 건수 확인
    # ----------------------------------------

    print("=" * 50)
    print("[원본 데이터]")
    print("TN_TRAVEL:", df_travel.shape)
    print("TN_TRAVELLER_MASTER:", df_traveller.shape)
    print("TN_VISIT_AREA_INFO:", df_visit.shape)

    # ----------------------------------------
    # 조인 키 중복 확인
    # ----------------------------------------

    print("\n[조인 키 중복 확인]")
    print(
        "TRAVELLER_MASTER의 TRAVELER_ID 중복:",
        df_traveller["TRAVELER_ID"].duplicated().sum()
    )

    print(
        "TN_TRAVEL의 TRAVEL_ID 중복:",
        df_travel["TRAVEL_ID"].duplicated().sum()
    )

    print(
        "TN_VISIT_AREA_INFO의 TRAVEL_ID 중복:",
        df_visit["TRAVEL_ID"].duplicated().sum()
    )

    # ----------------------------------------
    # 1차 조인
    # 여행자 정보 + 여행 정보
    # ----------------------------------------

    first_join = pd.merge(
        df_traveller,
        df_travel,
        on="TRAVELER_ID",
        how="inner"
    )

    print("\n1차 조인 결과:", first_join.shape)

    # ----------------------------------------
    # 2차 조인
    # 여행 정보 + 방문지 정보
    # ----------------------------------------

    second_join = pd.merge(
        first_join,
        df_visit,
        on="TRAVEL_ID",
        how="inner"
    )

    print("2차 조인 결과:", second_join.shape)

    # ----------------------------------------
    # 조인 후 데이터 확인
    # ----------------------------------------

    print(
        "조인 후 고유 TRAVELER_ID:",
        second_join["TRAVELER_ID"].nunique()
    )

    print(
        "조인 후 고유 TRAVEL_ID:",
        second_join["TRAVEL_ID"].nunique()
    )

    print("=" * 50)

    # ----------------------------------------
    # 모델 및 그룹 분리에 필요한 컬럼 선택
    # ----------------------------------------

    required_columns = [
        "TRAVELER_ID",
        "TRAVEL_ID",
        "TRAVEL_PURPOSE",
        "TRAVEL_MOTIVE_1",
        "TRAVEL_MOTIVE_2",
        "TRAVEL_MOTIVE_3",
        "VISIT_AREA_TYPE_CD",
        "DGSTFN"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in second_join.columns
    ]

    if missing_columns:
        raise ValueError(
            f"학습 데이터에 필요한 컬럼이 없습니다: {missing_columns}"
        )

    train_data = second_join[required_columns].copy()

    return train_data


# ============================================================
# 3. 학습 데이터 전처리
# ============================================================

def prepare_train_data(train_data):
    """
    만족도 정답을 만들고 공통 전처리 함수를 적용한다.
    """

    spec = get_feature_spec()

    # 만족도 숫자 변환
    train_data["DGSTFN"] = pd.to_numeric(
        train_data["DGSTFN"],
        errors="coerce"
    )

    # 만족도 결측값 제거
    train_data = train_data.dropna(
        subset=["DGSTFN"]
    ).copy()

    # 방문 유형 숫자 변환
    train_data["VISIT_AREA_TYPE_CD"] = pd.to_numeric(
        train_data["VISIT_AREA_TYPE_CD"],
        errors="coerce"
    )

    # 추천 대상 방문 유형만 유지
    train_data = train_data[
        train_data["VISIT_AREA_TYPE_CD"].isin(
            spec["visit_type_codes"]
        )
    ].copy()

    # 그룹 분리에 필요한 여행자 ID 결측값 제거
    train_data = train_data.dropna(
        subset=["TRAVELER_ID"]
    ).copy()

    # 정답 데이터
    y = (
        train_data["DGSTFN"] >= SATISFACTION_THRESHOLD
    ).astype(int)

    # 모델 입력 데이터
    X = preprocess_features(train_data)

    # 입력과 정답의 인덱스 일치 확인
    if not X.index.equals(y.index):
        raise ValueError(
            "X와 y의 인덱스가 일치하지 않습니다."
        )

    if X.isnull().sum().sum() > 0:
        raise ValueError(
            "전처리 결과에 결측값이 존재합니다."
        )

    print("\n[전처리 결과]")
    print("X 크기:", X.shape)
    print("y 크기:", y.shape)
    print("특성 개수:", len(X.columns))
    print("중복 컬럼:", X.columns.duplicated().sum())
    print("결측값:", X.isnull().sum().sum())
    print("정답 분포:")
    print(y.value_counts())

    return train_data, X, y


# ============================================================
# 4. 여행자 단위 학습/테스트 분리
# ============================================================

def split_by_traveler(train_data, X, y):
    """
    동일한 TRAVELER_ID가 학습/테스트에 동시에
    들어가지 않도록 그룹 단위로 분리한다.

    양쪽 데이터에 정답 클래스 0과 1이 모두 존재하는
    분할을 찾는다.
    """

    groups = train_data["TRAVELER_ID"]

    splitter = GroupShuffleSplit(
        n_splits=50,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    total_positive_ratio = y.mean()

    selected_split = None
    selected_difference = float("inf")

    for train_idx, test_idx in splitter.split(
        X,
        y,
        groups=groups
    ):

        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        # 학습과 테스트 양쪽에 0과 1이 있는지 확인
        if y_train.nunique() < 2 or y_test.nunique() < 2:
            continue

        # 전체 정답 비율과 테스트 정답 비율의 차이
        difference = abs(
            y_test.mean() - total_positive_ratio
        )

        if difference < selected_difference:
            selected_difference = difference
            selected_split = (train_idx, test_idx)

    if selected_split is None:
        raise ValueError(
            "두 클래스가 모두 포함된 그룹 분할을 찾지 못했습니다. "
            "데이터 건수와 여행자별 정답 분포를 확인하세요."
        )

    train_idx, test_idx = selected_split

    X_train = X.iloc[train_idx].copy()
    X_test = X.iloc[test_idx].copy()

    y_train = y.iloc[train_idx].copy()
    y_test = y.iloc[test_idx].copy()

    train_ids = set(groups.iloc[train_idx])
    test_ids = set(groups.iloc[test_idx])

    overlap = train_ids.intersection(test_ids)

    if overlap:
        raise ValueError(
            "학습/테스트에 동일한 TRAVELER_ID가 존재합니다."
        )

    print("\n[그룹 분리 결과]")
    print("학습 데이터:", X_train.shape)
    print("테스트 데이터:", X_test.shape)
    print("학습 여행자 수:", len(train_ids))
    print("테스트 여행자 수:", len(test_ids))
    print("중복 여행자 수:", len(overlap))
    print("학습 정답 비율:", round(y_train.mean(), 4))
    print("테스트 정답 비율:", round(y_test.mean(), 4))

    return X_train, X_test, y_train, y_test


# ============================================================
# 5. 모델 학습 및 평가
# ============================================================

def train_and_evaluate(X_train, X_test, y_train, y_test):
    """
    기본 RandomForest 모델을 학습하고 평가한다.

    이 단계에서는 GridSearchCV를 사용하지 않는다.
    """

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=RANDOM_STATE,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    # 예측
    y_pred = model.predict(X_test)

    # 양성 클래스(만족도 4점 이상)의 확률
    positive_class_index = list(model.classes_).index(1)

    y_proba = model.predict_proba(X_test)[
        :, positive_class_index
    ]

    # 평가
    print("\n" + "=" * 50)
    print("[모델 평가 결과]")

    print("F1:", round(f1_score(y_test, y_pred), 5))

    print(
        "Precision:",
        round(precision_score(y_test, y_pred), 5)
    )

    print(
        "Recall:",
        round(recall_score(y_test, y_pred), 5)
    )

    print(
        "ROC-AUC:",
        round(roc_auc_score(y_test, y_proba), 5)
    )

    print("\n혼동 행렬:")
    print(confusion_matrix(y_test, y_pred))

    print("\n분류 보고서:")
    print(classification_report(y_test, y_pred))

    # 항상 만족(1)이라고 예측하는 기준선
    baseline_pred = [1] * len(y_test)

    baseline_f1 = f1_score(
        y_test,
        baseline_pred
    )

    print(
        "항상 양성으로 예측하는 기준선 F1:",
        round(baseline_f1, 5)
    )

    print("=" * 50)
    
    analyze_prediction_probability(y_test, y_proba)

    return model


from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score
)


# ============================================================
# 예측 확률 분포 분석
# ============================================================

def analyze_prediction_probability(y_test, y_proba):

    result = pd.DataFrame({
        "actual": y_test.values,
        "probability": y_proba
    })

    print("\n[예측 확률 전체 분포]")
    print(result["probability"].describe())

    print("\n[실제 만족 여부별 예측 확률]")
    print(
        result.groupby("actual")["probability"]
        .agg(["count", "mean", "std", "min", "max"])
    )

    print("\n[평가 지표 추가]")
    print(
        "Balanced Accuracy:",
        round(
            balanced_accuracy_score(
                y_test,
                (y_proba >= 0.5).astype(int)
            ),
            5
        )
    )

    print(
        "Average Precision:",
        round(
            average_precision_score(y_test, y_proba),
            5
        )
    )

    # 확률 구간별 실제 만족 비율
    result["probability_group"] = pd.cut(
        result["probability"],
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        include_lowest=True
    )

    print("\n[예측 확률 구간별 실제 만족 비율]")
    print(
        result.groupby(
            "probability_group",
            observed=False
        )["actual"]
        .agg(["count", "mean"])
    )

    return result


# ============================================================
# 8. 모델 특성 중요도 확인
# ============================================================

def analyze_feature_importance(model, X):
    """
    RandomForest가 어떤 특성을 중요하게 사용했는지 확인한다.
    """

    importance = pd.DataFrame({
        "feature": X.columns,
        "importance": model.feature_importances_
    })

    importance = importance.sort_values(
        by="importance",
        ascending=False
    )

    print("\n[상위 20개 특성 중요도]")
    print(importance.head(20).to_string(index=False))

    print("\n[특성 그룹별 중요도]")

    importance["group"] = importance["feature"].apply(
        lambda x:
            "여행 목적" if x.startswith("PURPOSE_")
            else "여행 동기" if x.startswith("MOTIVE")
            else "방문 유형" if x.startswith("VISIT_TYPE_")
            else "기타"
    )

    print(
        importance.groupby("group")["importance"]
        .sum()
        .sort_values(ascending=False)
    )

    return importance


# ============================================================
# 9. 방문 유형별 만족도 분포 확인
# ============================================================

def analyze_visit_type(train_data):
    """
    방문 유형마다 만족도 비율이 어떻게 다른지 확인한다.
    """

    data = train_data.copy()

    data["high_satisfaction"] = (
        data["DGSTFN"] >= SATISFACTION_THRESHOLD
    ).astype(int)

    result = (
        data.groupby("VISIT_AREA_TYPE_CD")
        .agg(
            total=("high_satisfaction", "size"),
            high_count=("high_satisfaction", "sum"),
            high_rate=("high_satisfaction", "mean")
        )
        .sort_values("high_rate", ascending=False)
    )

    result["high_rate"] = (
        result["high_rate"] * 100
    ).round(2)

    print("\n[방문 유형별 만족도]")
    print(result.to_string())

    return result

# ============================================================
# 6. 모델 저장
# ============================================================

def save_model(model, X):
    """
    모델과 예측에 필요한 정보를 하나의 pickle 파일로 저장한다.
    """

    spec = get_feature_spec()

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    model_package = {
        "model": model,
        "feature_columns": list(X.columns),
        "feature_spec": spec,
        "visit_type_codes": spec["visit_type_codes"],
        "satisfaction_threshold": SATISFACTION_THRESHOLD
    }

    with open(MODEL_PATH, "wb") as file:
        pickle.dump(model_package, file)

    print("\n모델 저장 완료:", MODEL_PATH)

    return MODEL_PATH


# ============================================================
# 7. 실행
# ============================================================

def main():

    # 데이터 로드 및 조인
    train_data = get_train_data()

    # 전처리
    train_data, X, y = prepare_train_data(
        train_data
    )

    # 여행자 단위 분리
    X_train, X_test, y_train, y_test = split_by_traveler(
        train_data,
        X,
        y
    )

    # 학습 및 평가
    model = train_and_evaluate(
        X_train,
        X_test,
        y_train,
        y_test
    )
    
    importance = analyze_feature_importance(model, X_train)

    visit_type_result = analyze_visit_type(train_data)

    # 모델 저장
    save_model(model, X)


if __name__ == "__main__":
    main()