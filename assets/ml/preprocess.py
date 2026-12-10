
import pandas as pd


def get_feature_spec():
    """학습과 예측에서 공통으로 사용할 특성 설정."""

    purpose_codes = [
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13,
        21, 22, 23, 24, 25, 26, 27, 28
    ]

    motive_codes = list(range(1, 11))

    # 일반 관광 유형만 추천 대상으로 설정
    visit_type_codes = list(range(1, 14))

    return {
        "purpose_column": "TRAVEL_PURPOSE",
        "motive_columns": [
            "TRAVEL_MOTIVE_1",
            "TRAVEL_MOTIVE_2",
            "TRAVEL_MOTIVE_3"
        ],
        "visit_type_column": "VISIT_AREA_TYPE_CD",

        "purpose_codes": purpose_codes,
        "motive_codes": motive_codes,
        "visit_type_codes": visit_type_codes,

        "purpose_features": [
            f"PURPOSE_{code}" for code in purpose_codes
        ],
        "motive_features": [
            f"MOTIVE{index}_{code}"
            for index in range(1, 4)
            for code in motive_codes
        ],
        "visit_type_features": [
            f"VISIT_TYPE_{code}"
            for code in visit_type_codes
        ]
    }


def convert_code(value, valid_codes):
    """코드값을 정수로 변환하고 유효하지 않으면 0 반환."""

    if pd.isna(value):
        return 0

    try:
        code = int(float(value))
    except (ValueError, TypeError):
        return 0

    return code if code in valid_codes else 0


def parse_travel_purpose(value, purpose_codes):
    """세미콜론으로 구분된 여행 목적을 멀티핫으로 변환."""

    result = {
        f"PURPOSE_{code}": 0
        for code in purpose_codes
    }

    if isinstance(value, (list, tuple, set)):
        values = value
    elif isinstance(value, str):
        values = value.split(";")
    elif pd.isna(value):
        values = []
    else:
        values = [value]

    for item in values:
        code = convert_code(item, purpose_codes)

        if code:
            result[f"PURPOSE_{code}"] = 1

    return result


def preprocess_features(data):
    """
    학습 데이터와 예측 데이터에 공통으로 적용하는 전처리.

    반환:
        64개 특성으로 구성된 DataFrame
    """

    spec = get_feature_spec()

    required_columns = [
        spec["purpose_column"],
        *spec["motive_columns"],
        spec["visit_type_column"]
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"필요한 컬럼이 없습니다: {missing_columns}"
        )

    result = []

    for _, row in data.iterrows():

        features = {}

        # 1. 여행 목적
        features.update(
            parse_travel_purpose(
                row[spec["purpose_column"]],
                spec["purpose_codes"]
            )
        )

        # 2. 여행 동기 1~3
        for index, column in enumerate(
            spec["motive_columns"], start=1
        ):
            motive_code = convert_code(
                row[column],
                spec["motive_codes"]
            )

            for code in spec["motive_codes"]:
                features[f"MOTIVE{index}_{code}"] = (
                    1 if motive_code == code else 0
                )

        # 3. 방문 유형
        visit_type = convert_code(
            row[spec["visit_type_column"]],
            spec["visit_type_codes"]
        )

        for code in spec["visit_type_codes"]:
            features[f"VISIT_TYPE_{code}"] = (
                1 if visit_type == code else 0
            )

        result.append(features)

    feature_columns = (
        spec["purpose_features"]
        + spec["motive_features"]
        + spec["visit_type_features"]
    )

    processed = pd.DataFrame(
        result,
        index=data.index
    )

    return processed.reindex(
        columns=feature_columns,
        fill_value=0
    )
