"""TN/VL 원본 CSV를 JOIN하여 학습용 CSV로 저장한다.

실행 위치와 관계없이 assets/data를 기준으로 동작하며,
원본 CSV는 수정하지 않는다.
"""
from pathlib import Path

import pandas as pd


# ============================================================
# 1. 경로 및 공통 설정
# ============================================================

# 파일 위치: 프로젝트루트/assets/ml/prepare_data.py
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

ALLOWED_PREFIXES = {"TN", "VL"}

ID_COLUMNS = {
    "travel": ["TRAVEL_ID", "TRAVELER_ID"],
    "traveller": ["TRAVELER_ID"],
    "visit": ["TRAVEL_ID"],
}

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


def validate_prefix(prefix):
    """파일명에 사용할 데이터 구분값을 TN 또는 VL로 제한한다."""
    if not isinstance(prefix, str):
        raise TypeError("prefix는 문자열이어야 합니다. ('TN' 또는 'VL')")

    prefix = prefix.strip().upper()
    if prefix not in ALLOWED_PREFIXES:
        raise ValueError(
            f"지원하지 않는 prefix입니다: {prefix!r}. 'TN' 또는 'VL'만 가능합니다."
        )
    return prefix


def clean_id_column(data, column):
    """ID를 문자열로 유지하고 앞뒤 공백 및 빈 문자열을 정리한다."""
    if column not in data.columns:
        raise ValueError(f"필요한 ID 컬럼이 없습니다: {column}")

    # StringDtype을 사용해 결측값이 문자열 'nan'으로 바뀌지 않게 한다.
    data[column] = data[column].astype("string").str.strip()
    data[column] = data[column].replace("", pd.NA)


def print_key_status(label, data, column):
    """JOIN 전 키의 결측/중복/고유 개수를 출력한다."""
    print(
        f"{label}.{column} | "
        f"결측: {data[column].isna().sum():,} | "
        f"중복 행: {data[column].duplicated(keep='first').sum():,} | "
        f"고유 ID: {data[column].nunique():,}"
    )


def print_unmatched_ids(label, left, right, column):
    """양쪽 데이터에만 존재하는 ID 개수를 출력한다."""
    left_ids = set(left[column].dropna().unique())
    right_ids = set(right[column].dropna().unique())

    print(f"\n[{label} 미매칭 ID]")
    print(f"왼쪽에만 존재: {len(left_ids - right_ids):,}")
    print(f"오른쪽에만 존재: {len(right_ids - left_ids):,}")


# ============================================================
# 2. TN/VL 원본 CSV 읽기
# ============================================================


def load_data(prefix):
    """prefix 한 개를 받아 여행/여행자/방문지 DataFrame 세 개를 반환한다.

    반환 순서: df_travel, df_traveller, df_visit
    """
    prefix = validate_prefix(prefix)

    travel_path = DATA_DIR / f"{prefix}_TRAVEL.csv"
    traveller_path = DATA_DIR / f"{prefix}_TRAVELLER_MASTER.csv"
    visit_path = DATA_DIR / f"{prefix}_VISIT_AREA_INFO.csv"

    for path in (travel_path, traveller_path, visit_path):
        if not path.is_file():
            raise FileNotFoundError(f"원본 CSV 파일을 찾을 수 없습니다: {path}")

    # ID 컬럼은 처음부터 문자열로 읽어 숫자형/문자형 혼합으로 인한 손상을 방지한다.
    df_travel = pd.read_csv(
        travel_path,
        dtype={"TRAVEL_ID": "string", "TRAVELER_ID": "string"},
    )
    df_traveller = pd.read_csv(
        traveller_path,
        dtype={"TRAVELER_ID": "string"},
    )
    df_visit = pd.read_csv(
        visit_path,
        dtype={"TRAVEL_ID": "string"},
    )

    # ID 공백 정리. 결측은 pd.NA로 유지한다.
    for data, columns in (
        (df_travel, ID_COLUMNS["travel"]),
        (df_traveller, ID_COLUMNS["traveller"]),
        (df_visit, ID_COLUMNS["visit"]),
    ):
        for column in columns:
            clean_id_column(data, column)

    print("\n" + "=" * 60)
    print(f"[{prefix} 원본 데이터]")
    print(f"{prefix}_TRAVEL:          {df_travel.shape}")
    print(f"{prefix}_TRAVELLER_MASTER: {df_traveller.shape}")
    print(f"{prefix}_VISIT_AREA_INFO:  {df_visit.shape}")

    print("\n[ID 컬럼 상태]")
    print_key_status("TRAVEL", df_travel, "TRAVELER_ID")
    print_key_status("TRAVEL", df_travel, "TRAVEL_ID")
    print_key_status("TRAVELLER_MASTER", df_traveller, "TRAVELER_ID")
    print_key_status("VISIT_AREA_INFO", df_visit, "TRAVEL_ID")

    return df_travel, df_traveller, df_visit


# ============================================================
# 3~4. INNER JOIN 및 학습에 필요한 컬럼 선택
# ============================================================


def join_data(prefix):
    """여행자 → 여행 → 방문지 순서로 INNER JOIN한 8개 컬럼을 반환한다."""
    prefix = validate_prefix(prefix)
    df_travel, df_traveller, df_visit = load_data(prefix)

    # 결측 키는 JOIN 대상에서 제외한다. pandas merge는 양쪽 결측 키끼리
    # 연결할 수 있으므로, 이를 방지하기 위해 merge 전에 제거한다.
    df_travel = df_travel.dropna(subset=["TRAVELER_ID", "TRAVEL_ID"]).copy()
    df_traveller = df_traveller.dropna(subset=["TRAVELER_ID"]).copy()
    df_visit = df_visit.dropna(subset=["TRAVEL_ID"]).copy()

    print("\n[JOIN 전 미매칭 ID 확인]")
    print_unmatched_ids(
        "TRAVELER_ID", df_traveller, df_travel, "TRAVELER_ID"
    )
    print_unmatched_ids("TRAVEL_ID", df_travel, df_visit, "TRAVEL_ID")

    # 첫 번째 JOIN: 여행자 1명에게 여행 기록이 여러 개일 수 있다.
    # 왼쪽(TRAVELLER_MASTER)의 TRAVELER_ID는 고유해야 한다.
    if df_traveller["TRAVELER_ID"].duplicated().any():
        duplicated = df_traveller.loc[
            df_traveller["TRAVELER_ID"].duplicated(keep=False), "TRAVELER_ID"
        ].unique()[:10]
        raise ValueError(
            "TRAVELLER_MASTER의 TRAVELER_ID가 중복됩니다. "
            f"중복 예시: {duplicated.tolist()}"
        )

    first_join = pd.merge(
        df_traveller,
        df_travel,
        on="TRAVELER_ID",
        how="inner",
        validate="one_to_many",
    )
    print("\n[1차 JOIN: 여행자 + 여행]")
    print("결과 크기:", first_join.shape)
    print("고유 TRAVELER_ID:", first_join["TRAVELER_ID"].nunique())
    print("고유 TRAVEL_ID:", first_join["TRAVEL_ID"].nunique())

    # 두 번째 JOIN: 하나의 여행(TRAVEL_ID)에 방문지가 여러 개일 수 있다.
    # 첫 JOIN 결과에서 TRAVEL_ID는 고유해야 하며 방문지 쪽 반복은 정상이다.
    if first_join["TRAVEL_ID"].duplicated().any():
        duplicated = first_join.loc[
            first_join["TRAVEL_ID"].duplicated(keep=False), "TRAVEL_ID"
        ].unique()[:10]
        raise ValueError(
            "1차 JOIN 결과의 TRAVEL_ID가 중복됩니다. "
            f"중복 예시: {duplicated.tolist()}"
        )

    second_join = pd.merge(
        first_join,
        df_visit,
        on="TRAVEL_ID",
        how="inner",
        validate="one_to_many",
    )

    print("\n[2차 JOIN: 여행 + 방문지]")
    print("결과 크기:", second_join.shape)
    print("고유 TRAVELER_ID:", second_join["TRAVELER_ID"].nunique())
    print("고유 TRAVEL_ID:", second_join["TRAVEL_ID"].nunique())

    # 정답(DGSTFN)과 그룹 분리용 ID는 보존하되, 모델 입력 X에서는
    # train_model.prepare_train_data()에서 제외한다.
    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in second_join.columns
    ]
    if missing_columns:
        raise ValueError(
            f"JOIN 결과에 학습 필수 컬럼이 없습니다: {missing_columns}"
        )

    train_data = second_join[REQUIRED_COLUMNS].copy()

    print("\n[학습용 컬럼 선택 결과]")
    print("크기:", train_data.shape)
    print("컬럼:", train_data.columns.tolist())
    print("DGSTFN 결측:", train_data["DGSTFN"].isna().sum())
    print("=" * 60)

    return train_data


# ============================================================
# 5. JOIN 결과 저장 및 재확인
# ============================================================


def save_joined(prefix):
    """JOIN 결과를 TN_JOINED.csv 또는 VL_JOINED.csv로 저장하고 재검증한다."""
    prefix = validate_prefix(prefix)
    joined_data = join_data(prefix)

    output_path = DATA_DIR / f"{prefix}_JOINED.csv"
    joined_data.to_csv(output_path, index=False, encoding="utf-8-sig")

    # 저장한 파일을 다시 읽어 행 수/컬럼/ID 고유 개수가 보존됐는지 확인한다.
    saved_data = pd.read_csv(
        output_path,
        dtype={"TRAVELER_ID": "string", "TRAVEL_ID": "string"},
    )

    if joined_data.shape != saved_data.shape:
        raise RuntimeError(
            f"저장 전후 데이터 크기가 다릅니다: "
            f"{joined_data.shape} != {saved_data.shape}"
        )

    if joined_data.columns.tolist() != saved_data.columns.tolist():
        raise RuntimeError("저장 전후 컬럼 이름 또는 순서가 달라졌습니다.")

    for column in ("TRAVELER_ID", "TRAVEL_ID"):
        before_count = joined_data[column].nunique(dropna=True)
        after_count = saved_data[column].nunique(dropna=True)
        if before_count != after_count:
            raise RuntimeError(
                f"{column} 고유 개수가 저장 전후 다릅니다: "
                f"{before_count} != {after_count}"
            )

    print(f"\n[{prefix} JOIN CSV 저장 완료]")
    print("저장 경로:", output_path)
    print("저장 전 크기:", joined_data.shape)
    print("저장 후 크기:", saved_data.shape)
    print("TRAVELER_ID 고유 개수:", saved_data["TRAVELER_ID"].nunique())
    print("TRAVEL_ID 고유 개수:", saved_data["TRAVEL_ID"].nunique())

    return output_path


if __name__ == "__main__":
    print("BASE_DIR:", BASE_DIR)
    print("DATA_DIR:", DATA_DIR)
    print("DATA_DIR 존재 여부:", DATA_DIR.exists())
    print("DATA_DIR 폴더 여부:", DATA_DIR.is_dir())

    if not DATA_DIR.is_dir():
        raise FileNotFoundError(f"데이터 폴더가 없습니다: {DATA_DIR}")

    for data_prefix in ("TN", "VL"):
        save_joined(data_prefix)
