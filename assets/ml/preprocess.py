
import pandas as pd


# ============================================================
# 1. 모델에서 공통으로 사용할 전처리 설정
# ============================================================

def get_feature_spec():
    """
    학습과 예측에서 공통으로 사용할 특성 정보를 반환한다.

    이 함수에는 데이터를 직접 수정하는 코드가 들어가지 않는다.
    어떤 컬럼을 사용하고, 어떤 코드값을 변환할지만 정의한다.
    """

    # 숫자 형태로 그대로 사용할 기본 특성
    numeric_features = [
        "AGE_GRP",
        "TRAVEL_COMPANIONS_NUM",
        "TRAVEL_STYL_1",
        "TRAVEL_STYL_2",
        "TRAVEL_STYL_3",
        "TRAVEL_STYL_4",
        "TRAVEL_STYL_5",
        "TRAVEL_STYL_6",
        "TRAVEL_STYL_7",
        "TRAVEL_STYL_8",
    ]

    # 성별 코드
    gender_mapping = {
        "남": 1,
        "여": 2,
        1: 1,
        2: 2,
    }

    # 여행 목적 코드
    # 실제 코드북에 존재하는 21개 코드만 사용한다.
    purpose_codes = [
        *range(1, 14),
        *range(21, 29),
    ]

    # 여행 목적별로 생성할 컬럼 이름
    purpose_features = [
        f"TRAVEL_PURPOSE_{code}"
        for code in purpose_codes
    ]

    # 관광지 유형 코드
    # 코드값 자체를 숫자 크기로 비교하지 않도록
    # 각 유형을 별도의 컬럼으로 변환한다.
    visit_area_type_codes = [
        *range(1, 14),
        *range(21, 25),
    ]

    visit_area_type_features = [
        f"VISIT_AREA_TYPE_CD_{code}"
        for code in visit_area_type_codes
    ]

    # 최종 모델 입력 컬럼 순서
    feature_columns = (
        numeric_features
        + ["GENDER"]
        + purpose_features
        + visit_area_type_features
    )

    return {
        "numeric_features": numeric_features,
        "gender_mapping": gender_mapping,
        "purpose_codes": purpose_codes,
        "purpose_features": purpose_features,
        "visit_area_type_codes": visit_area_type_codes,
        "visit_area_type_features": visit_area_type_features,
        "feature_columns": feature_columns,
    }


# ============================================================
# 2. 여행 목적 문자열을 코드 목록으로 변환
# ============================================================

def parse_travel_purpose(value, purpose_codes):
    """
    세미콜론으로 구분된 여행 목적을 개별 코드 목록으로 변환한다.

    예시:
        "1;3;11;21;" -> ["1", "3", "11", "21"]

    주의:
        "1"과 "11"을 서로 다른 코드로 정확하게 구분한다.
    """

    # 여행 목적이 비어 있으면 선택된 목적이 없는 것으로 처리한다.
    if pd.isna(value):
        return []

    # 입력값이 문자열인 경우
    if isinstance(value, str):
        purpose_list = value.split(";")

    # 입력값이 리스트인 경우에도 처리할 수 있도록 한다.
    elif isinstance(value, (list, tuple, set)):
        purpose_list = list(value)

    else:
        raise TypeError(
            f"TRAVEL_PURPOSE는 문자열 또는 리스트여야 합니다. "
            f"현재 입력값: {value}"
        )

    # 공백 제거 및 문자열 변환
    purpose_list = [
        str(code).strip()
        for code in purpose_list
        if str(code).strip() != ""
    ]

    # 실제 코드북에 없는 값이 있는지 확인
    allowed_codes = {str(code) for code in purpose_codes}

    unknown_codes = [
        code
        for code in purpose_list
        if code not in allowed_codes
    ]

    if unknown_codes:
        raise ValueError(
            f"코드북에 없는 여행 목적 코드가 발견되었습니다: "
            f"{unknown_codes}"
        )

    return purpose_list


# ============================================================
# 3. 성별 데이터 변환
# ============================================================

def convert_gender(value, gender_mapping):
    """
    성별 데이터를 숫자로 변환한다.

    남 -> 1
    여 -> 2
    """

    if pd.isna(value):
        return pd.NA

    # 문자열 앞뒤 공백 제거
    if isinstance(value, str):
        value = value.strip()

    if value not in gender_mapping:
        raise ValueError(
            f"알 수 없는 성별 코드입니다: {value}"
        )

    return gender_mapping[value]


# ============================================================
# 4. 관광지 유형 데이터 변환
# ============================================================

def convert_visit_area_type(value, allowed_codes):
    """
    관광지 유형을 정수 코드로 변환한다.

    예:
        1 -> 1
        "1" -> 1
        "1.0" -> 1

    코드북에 없는 유형은 오류로 처리한다.
    """

    if pd.isna(value):
        return pd.NA

    try:
        code = int(float(value))
    except (ValueError, TypeError):
        raise ValueError(
            f"관광지 유형 코드가 올바르지 않습니다: {value}"
        )

    if code not in allowed_codes:
        raise ValueError(
            f"코드북에 없는 관광지 유형입니다: {code}"
        )

    return code


# ============================================================
# 5. 실제 모델 입력 데이터 생성
# ============================================================

def get_model_input(dataframe, feature_spec=None):
    """
    원본 데이터프레임을 모델이 사용할 수 있는 형태로 변환한다.

    학습 데이터와 예측 데이터 모두 이 함수를 사용한다.

    반환값:
        전처리가 완료된 모델 입력용 DataFrame
    """

    # 설정을 전달하지 않았다면 기본 설정을 사용한다.
    if feature_spec is None:
        feature_spec = get_feature_spec()

    # 원본 데이터가 변경되지 않도록 복사한다.
    data = dataframe.copy()

    # --------------------------------------------------------
    # 5-1. 필요한 원본 컬럼이 있는지 확인
    # --------------------------------------------------------

    required_columns = (
        feature_spec["numeric_features"]
        + ["GENDER", "TRAVEL_PURPOSE", "VISIT_AREA_TYPE_CD"]
    )

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"전처리에 필요한 컬럼이 없습니다: {missing_columns}"
        )

    # 최종 결과를 담을 데이터프레임
    # 원본 데이터의 인덱스를 그대로 유지한다.
    result = pd.DataFrame(index=data.index)

    # --------------------------------------------------------
    # 5-2. 숫자형 특성 변환
    # --------------------------------------------------------

    for column in feature_spec["numeric_features"]:

        # 숫자 형태의 문자열도 숫자로 변환한다.
        result[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    # --------------------------------------------------------
    # 5-3. 성별 변환
    # --------------------------------------------------------

    result["GENDER"] = data["GENDER"].apply(
        lambda value: convert_gender(
            value,
            feature_spec["gender_mapping"]
        )
    )

    # --------------------------------------------------------
    # 5-4. 여행 목적 멀티 핫 인코딩
    # --------------------------------------------------------

    # 각 행의 여행 목적을 코드 목록으로 변환한다.
    purpose_lists = data["TRAVEL_PURPOSE"].apply(
        lambda value: parse_travel_purpose(
            value,
            feature_spec["purpose_codes"]
        )
    )

    # 여행 목적 코드별 컬럼을 생성한다.
    for code in feature_spec["purpose_codes"]:

        column_name = f"TRAVEL_PURPOSE_{code}"

        # 해당 여행 목적이 선택되어 있으면 1, 아니면 0
        result[column_name] = purpose_lists.apply(
            lambda purpose_list: (
                1 if str(code) in purpose_list else 0
            )
        )

    # --------------------------------------------------------
    # 5-5. 관광지 유형 원-핫 인코딩
    # --------------------------------------------------------

    visit_area_types = data["VISIT_AREA_TYPE_CD"].apply(
        lambda value: convert_visit_area_type(
            value,
            feature_spec["visit_area_type_codes"]
        )
    )

    for code in feature_spec["visit_area_type_codes"]:

        column_name = f"VISIT_AREA_TYPE_CD_{code}"

        result[column_name] = (
            visit_area_types == code
        ).astype(int)

    # --------------------------------------------------------
    # 5-6. 결측값 검사
    # --------------------------------------------------------

    # 결측값을 임의로 0으로 채우지 않는다.
    # 어떤 컬럼에 문제가 있는지 확인할 수 있도록 오류를 발생시킨다.
    missing_counts = result.isnull().sum()

    missing_counts = missing_counts[
        missing_counts > 0
    ]

    if not missing_counts.empty:
        raise ValueError(
            "모델 입력 데이터에 결측값이 있습니다.\n"
            f"{missing_counts.to_dict()}"
        )

    # --------------------------------------------------------
    # 5-7. 최종 컬럼 순서 통일
    # --------------------------------------------------------

    # 학습과 예측에서 컬럼 순서가 달라지는 것을 방지한다.
    result = result[
        feature_spec["feature_columns"]
    ]

    return result
