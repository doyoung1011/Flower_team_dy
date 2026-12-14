import math

import pandas as pd


# 학습과 예측에서 공통으로 사용할 특성 설정
# 공식 코드표의 의미를 임의로 붙이지 않고, 코드값 자체를 특성명에 사용한다.
def get_feature_spec():
    """학습/예측 공통 특성의 코드와 컬럼 순서를 반환한다."""

    purpose_codes = [
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13,
        21, 22, 23, 24, 25, 26, 27, 28
    ]
    motive_codes = list(range(1, 11))
    visit_type_codes = list(range(1, 14))

    return {
        "purpose_column": "TRAVEL_PURPOSE",
        "motive_columns": [
            "TRAVEL_MOTIVE_1",
            "TRAVEL_MOTIVE_2",
            "TRAVEL_MOTIVE_3",
        ],
        "visit_type_column": "VISIT_AREA_TYPE_CD",
        "purpose_codes": purpose_codes,
        "motive_codes": motive_codes,
        "visit_type_codes": visit_type_codes,
        "purpose_features": [f"PURPOSE_{code}" for code in purpose_codes],
        "motive_features": [
            f"MOTIVE{index}_{code}"
            for index in range(1, 4)
            for code in motive_codes
        ],
        "visit_type_features": [
            f"VISIT_TYPE_{code}" for code in visit_type_codes
        ],
    }


def convert_code(value, valid_codes):
    """코드값이 유효한 정수 코드일 때만 반환하고, 아니면 0 반환."""

    if pd.isna(value):
        return 0

    try:
        numeric_value = float(value)
    except (ValueError, TypeError, OverflowError):
        return 0

    # 소수점이 있는 코드는 유효하지 않은 값으로 처리
    if not numeric_value.is_integer():
        return 0

    code = int(numeric_value)

    return code if code in valid_codes else 0


def parse_travel_purpose(value, purpose_codes):
    """세미콜론으로 구분된 여행 목적을 멀티핫 특성으로 변환한다."""

    result = {f"PURPOSE_{code}": 0 for code in purpose_codes}

    if isinstance(value, (list, tuple, set)):
        values = value
    elif isinstance(value, str):
        values = value.split(";")
    elif value is None or value is pd.NA:
        values = []
    else:
        try:
            values = [] if pd.isna(value) else [value]
        except (TypeError, ValueError):
            values = []

    for item in values:
        code = convert_code(item, purpose_codes)
        if code:
            result[f"PURPOSE_{code}"] = 1

    return result


def preprocess_features(data):
    """입력 DataFrame을 학습/예측 공통 64개 특성 DataFrame으로 변환한다."""

    spec = get_feature_spec()
    required_columns = [
        spec["purpose_column"],
        *spec["motive_columns"],
        spec["visit_type_column"],
    ]

    missing_columns = [
        column for column in required_columns if column not in data.columns
    ]
    if missing_columns:
        raise ValueError(f"필요한 컬럼이 없습니다: {missing_columns}")

    result = []

    for _, row in data.iterrows():
        features = {}

        # 여행 목적: 여러 코드가 동시에 활성화될 수 있다.
        features.update(
            parse_travel_purpose(
                row[spec["purpose_column"]],
                spec["purpose_codes"],
            )
        )

        # 여행 동기 1~3: 각 항목은 하나의 코드만 활성화한다.
        for index, column in enumerate(spec["motive_columns"], start=1):
            motive_code = convert_code(
                row[column],
                spec["motive_codes"],
            )
            for code in spec["motive_codes"]:
                features[f"MOTIVE{index}_{code}"] = int(motive_code == code)

        # 방문 유형: 하나의 코드만 활성화한다.
        visit_type = convert_code(
            row[spec["visit_type_column"]],
            spec["visit_type_codes"],
        )
        for code in spec["visit_type_codes"]:
            features[f"VISIT_TYPE_{code}"] = int(visit_type == code)

        result.append(features)

    feature_columns = (
        spec["purpose_features"]
        + spec["motive_features"]
        + spec["visit_type_features"]
    )

    processed = pd.DataFrame(result, index=data.index)
    processed = processed.reindex(columns=feature_columns, fill_value=0)

    # 학습과 예측에서 동일한 특성 구조를 보장한다.
    if len(feature_columns) != 64:
        raise ValueError(
            f"특성 개수가 64개가 아닙니다: {len(feature_columns)}"
        )
    if processed.columns.duplicated().any():
        raise ValueError("전처리 결과에 중복 특성 컬럼이 있습니다.")
    if processed.isna().any().any():
        raise ValueError("전처리 결과에 결측값이 존재합니다.")

    return processed
