import pandas as pd

def get_feature_spec():
    # 사용할 column들
    """
    TRAVELER_ID
    AGE_GRP
    GENDER
    TRAVEL_STYL_1~8
    TRAVEL_MOTIVE_1~3
    TRAVEL_PURPOSE
    TRAVEL_COMPANIONS_NUM
    VISIT_AREA_TYPE_CD

    ---정답으로 사용할 것---
    DGSTFN
    """
    df_selected = [
            "TRAVELER_ID",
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
            "TRAVEL_MOTIVE_1",
            "TRAVEL_MOTIVE_2",
            "TRAVEL_MOTIVE_3",
            "TRAVEL_PURPOSE",
            "TRAVEL_COMPANIONS_NUM",
            "VISIT_AREA_TYPE_CD",
            "DGSTFN",
            "REVISIT_INTENTION",
            "RCMDTN_INTENTION",
        ].copy()
    
    # 문자열로 돼있는 성별 컬럼 변환
    # map 활용.
    # '남': 1
    # '여': 2

    df_selected["GENDER"] = df_selected["GENDER"].map({"남": 1, "여": 2})
    df_selected["TRAVELER_ID"] = df_selected["TRAVELER_ID"].map({"a":97, "b": 98, "c": 99, "d": 100})
    
    # TRAVEL_PURPOSE를 TRAVEL_PURPOSE_1, ... TRAVEL_PURPOSE_21로 분리
    # TRAVEL_PURPOSE 분리
    purpose_split = (
        # TRAVEL_PURPOSE 컬럼의
        df_selected["TRAVEL_PURPOSE"]
        # 제일 마지막의 ;을 제거
        .str.rstrip(";")
        # 그 뒤 ;을 기준으로 split. split한 것을 여러 컬럼으로 구성
        .str.split(";", expand=True)
    )

    # 분리된 데이터에 컬럼명 지정
    purpose_split.columns = [
        # for comprehension. 'TRAVEL_PURPOSE_{i+1}'의 이름으로 생성.
        f"TRAVEL_PURPOSE_{i+1}"
        for i in range(purpose_split.shape[1])
    ]

    # 기존 데이터에 추가
    df_selected[purpose_split.columns] = purpose_split
    
    return df_selected
    
def get_model_input(dataFrame : pd.DataFrame):
    "columns" = [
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
        "TRAVEL_MOTIVE_1",
        "TRAVEL_MOTIVE_2",
        "TRAVEL_MOTIVE_3",
        "TRAVEL_PURPOSE",
        "TRAVEL_COMPANIONS_NUM",
        "VISIT_AREA_TYPE_CD",
    ]
    return dataFrame["columns"]