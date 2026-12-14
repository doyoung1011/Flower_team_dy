from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
VALID_SCORES = [1, 2, 3, 4, 5]


def analyze_one_dataset(prefix: str) -> None:
    file_path = DATA_DIR / f"{prefix}_JOINED.csv"

    print("\n" + "=" * 65)
    print(f"[{prefix} 만족도 정답 단위 진단]")
    print("파일:", file_path)

    if not file_path.exists():
        print("파일이 없어 분석을 건너뜁니다.")
        return

    data = pd.read_csv(
        file_path,
        dtype={"TRAVELER_ID": "string", "TRAVEL_ID": "string"}
    )

    required = {"TRAVEL_ID", "DGSTFN"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"필수 컬럼이 없습니다: {sorted(missing)}")

    data["TRAVEL_ID"] = data["TRAVEL_ID"].astype("string").str.strip()
    data["DGSTFN_NUM"] = pd.to_numeric(data["DGSTFN"], errors="coerce")

    # 1~5 사이 정수 점수만 유효한 만족도 값으로 취급
    valid_score = (
        data["DGSTFN_NUM"].isin(VALID_SCORES)
    )
    data["DGSTFN_VALID"] = data["DGSTFN_NUM"].where(valid_score)

    print("전체 방문 행 수:", len(data))
    print("고유 여행 수:", data["TRAVEL_ID"].nunique(dropna=True))
    print("DGSTFN 원본 결측 수:", data["DGSTFN"].isna().sum())
    print("DGSTFN 유효 점수 행 수:", int(data["DGSTFN_VALID"].notna().sum()))

    # TRAVEL_ID별 방문 행 수 및 만족도 값의 고유 개수
    trip_summary = (
        data.dropna(subset=["TRAVEL_ID"])
        .groupby("TRAVEL_ID")
        .agg(
            visit_rows=("TRAVEL_ID", "size"),
            valid_score_rows=("DGSTFN_VALID", "count"),
            distinct_scores=("DGSTFN_VALID", "nunique"),
            score_min=("DGSTFN_VALID", "min"),
            score_max=("DGSTFN_VALID", "max")
        )
    )

    trip_count = len(trip_summary)
    no_score = int((trip_summary["distinct_scores"] == 0).sum())
    one_score = int((trip_summary["distinct_scores"] == 1).sum())
    multiple_scores = int((trip_summary["distinct_scores"] > 1).sum())
    multi_visit = trip_summary["visit_rows"] >= 2

    print("\n[여행(TRAVEL_ID) 단위 집계]")
    print("여행 수:", trip_count)
    print("방문 행이 2개 이상인 여행:", int(multi_visit.sum()))
    print("유효 만족도 값이 없는 여행:", no_score)
    print("유효 만족도 값이 1종류로 일치하는 여행:", one_score)
    print("유효 만족도 값이 2종류 이상인 여행:", multiple_scores)

    labeled_trip_count = trip_count - no_score
    if labeled_trip_count:
        print(
            "만족도 값이 있는 여행 중 값이 1종류로 일치하는 비율:",
            f"{one_score / labeled_trip_count * 100:.2f}%"
        )

    print("\n[여행별 DGSTFN 고유값 개수]")
    print(
        trip_summary["distinct_scores"]
        .value_counts()
        .sort_index()
        .rename_axis("DGSTFN 고유값 개수")
        .to_string()
    )

    print("\n[방문 행 기준 DGSTFN 분포]")
    print(
        data["DGSTFN_VALID"]
        .value_counts(dropna=True)
        .sort_index()
        .rename_axis("DGSTFN")
        .to_string()
    )

    # 한 여행 안에서 유효 DGSTFN 값이 정확히 하나인 경우만 여행 단위 분포에 포함
    consistent_trip_ids = trip_summary.index[
        trip_summary["distinct_scores"] == 1
    ]
    trip_level_scores = (
        data[data["TRAVEL_ID"].isin(consistent_trip_ids)]
        .dropna(subset=["DGSTFN_VALID"])
        .groupby("TRAVEL_ID")["DGSTFN_VALID"]
        .first()
    )

    print("\n[값이 일치하는 여행만 집계한 여행 단위 DGSTFN 분포]")
    if trip_level_scores.empty:
        print("집계 가능한 여행이 없습니다.")
    else:
        print(
            trip_level_scores.value_counts()
            .sort_index()
            .rename_axis("DGSTFN")
            .to_string()
        )

    # 서로 다른 점수가 섞인 여행의 수와 비율을 방문 행 수 조건별로 추가 확인
    conflicting_multi_visit = trip_summary[
        multi_visit & (trip_summary["distinct_scores"] > 1)
    ]
    print("\n[방문 행이 2개 이상이면서 만족도 값이 서로 다른 여행]")
    print("해당 여행 수:", len(conflicting_multi_visit))
    if len(conflicting_multi_visit):
        print("예시(최대 10건):")
        print(conflicting_multi_visit.head(10).to_string())

    print("\n[해석 안내]")
    print("- 대부분의 여행에서 DGSTFN이 한 값으로 반복되면 여행 단위 정답일 가능성이 있습니다.")
    print("- 한 여행 안에서 여러 점수가 나타나면 방문지 단위 점수일 가능성이 있지만, 데이터 정의서 확인이 필요합니다.")
    print("- 이 통계만으로 DGSTFN의 공식 의미를 확정하지 않습니다.")


def main() -> None:
    analyze_one_dataset("TN")
    analyze_one_dataset("VL")


if __name__ == "__main__":
    main()
