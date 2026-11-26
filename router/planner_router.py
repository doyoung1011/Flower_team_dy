"""planner 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

import pandas as pd

import typing as Literal


# 최종 파일 2

# 1.단 데이터를 읽어와.
df_train_travel = pd.read_csv('./assets/data/TN_TRAVEL.csv', sep=',')
df_train_traveller_master = pd.read_csv('./assets/data/TN_TRAVELLER_MASTER.csv', sep=',')
df_visit_area_info = pd.read_csv('./assets/data/TN_VISIT_AREA_INFO.csv', sep=',')
# df_test_travel = pd.read_csv('./assets/data/VL_TRAVEL.csv', sep=',')
# df_test_traveller_master = pd.read_csv('./assets/data/VL_TRAVELLER_MASTER.csv', sep=',')
# df_test_area_info = pd.read_csv('./assets/data/VL_VISIT_AREA_INFO.csv', sep=',')

# print(df_visit_area_info.head(2))
# print('-'* 30)

# # shape : 데이터프레임의 크기 (행의 개수, 열의 개수)
# print('df_visit_area_info.shape: ', df_visit_area_info.shape)

# print('전체 데이터 수:', df_visit_area_info.shape[0])
# print('-'* 30)


# # info : 요약 정보
# # 출력 결과 : 데이터 개수, 컬럼 이름들, 타입, 결측치(null) 유무 메모리 사용량 등
# df_visit_area_info.info()
# print('-'* 30)

# 2.제 전처리해.

# 2-1. 데이터 join - 여행객 master, 여행, 방문지 정보 3가지 csv 활용
# 2-1-1. 여행객 master, 여행 join = 첫 번째 조인
first_join = pd.merge(
    df_train_traveller_master,
    df_train_travel,
    on="TRAVELER_ID",
    how="inner"
)

# 2-1-2. 첫 번째 조인 결과물과 방문지 정보 join
second_join = pd.merge(
    first_join,
    df_visit_area_info,
    on="TRAVEL_ID",
    how="inner"
)

# 2-2. 사용할 column들
'''
AGE_GRP
GENDER
TRAVEL_STYL_1~8
TRAVEL_PURPOSE
TRAVEL_COMPANIONS_NUM
VISIT_AREA_ID
VISIT_AREA_TYPE_CD

---정답으로 사용할 것들---
DGSTFN
REVISIT_INTENTION
RCMDTN_INTENTION
'''
df_selected = second_join[
    [
    'AGE_GRP',
    'GENDER',
    'TRAVEL_STYL_1',
    'TRAVEL_STYL_2',
    'TRAVEL_STYL_3',
    'TRAVEL_STYL_4',
    'TRAVEL_STYL_5',
    'TRAVEL_STYL_6',
    'TRAVEL_STYL_7',
    'TRAVEL_STYL_8',
    'TRAVEL_PURPOSE',
    'TRAVEL_COMPANIONS_NUM',
    'VISIT_AREA_ID',
    'VISIT_AREA_TYPE_CD',
    'DGSTFN',
    'REVISIT_INTENTION',
    'RCMDTN_INTENTION'
    ]
]

# 2-3. 문자열로 돼있는 성별 컬럼 변환
# map 활용.
# '남': 1
# '여': 0

df_selected['GENDER'] = df_selected['GENDER'].map({
    '남': 1,
    '여': 0
})

# 3. 학습.
# 3-1. 정답 데이터 생성.
df_selected['gaechoo'] = ((df_selected['DGSTFN'] >= 4 )
                                &(df_selected['REVISIT_INTENTION'] >= 4)
                                &(df_selected['RCMDTN_INTENTION'] >= 4)).astype(int)
y = df_selected['gaechoo']

# 3-2. 문제 데이터 만들기
X = df_selected.drop(
    columns=['DGSTFN','REVISIT_INTENTION', 'RCMDTN_INTENTION', 'gaechoo']
)
# 깊은 복사 : 원본이 지워지는 게 아니다.
# 문제지에서 정답을 지운 상태

# 3-3. 데이터 쪼개기
# 학습 데이터와 테스트 데이터 분리
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y 
)

print('-' * 20,'개추 출력','-'*20)
print(df_selected['gaechoo'])
print("문제지:", X_train, "문제지 끝")
print("정답지:", y_train, "정답지 끝")

# 3-4. 학습
# 어떻게 할지 선언
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)
# n_estimators=100 : decision tree 100개를 사용해라
# 나무가 많아지면 안정적인데 시간이 늘어난다 (안정적이다와 품질이 좋아지는 건 별개다)


# model.fit(X_train, y_train) # 학습
# # fit() : 머신러닝 모델을 실제 데이터에 학습시키기
# # 실제 데이터를 학습시키기
# # X_train : 입력(문제) 데이터
# # y_train : 정답 데이터
# # 학습이 끝나면 model 안에 저장된다

# y_pred = model.predict(X_test)
# print('예측 결과:', y_pred)

# print("실제 정답:", y_test.values[:10])
# print("모델 예측:", y_pred[:10])

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR))

@router.get("/planner")
def planner_input(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/input.html")

@router.get("/planner/result")
def planner_result(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/result.html")

@router.get("/planner/personalized")
def planner_personalized(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/personalized.html")

@router.get("/planner/edit")
def planner_edit(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit.html")

@router.get("/planner/edit-result")
def planner_edit_result(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result.html")

@router.get("/preview/result-2")
def preview_result_2(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/result_2.html")

@router.get("/preview/result-3")
def preview_result_3(request: Request):
    return templates.TemplateResponse(request=request, name="pages/preview/result_3.html")

@router.get("/planner/edit/jeju")
def planner_edit_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_jeju.html")

@router.get("/planner/edit-result/jeju")
def planner_edit_result_jeju(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result_jeju.html")

@router.get("/planner/edit/seoul")
def planner_edit_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_seoul.html")

@router.get("/planner/edit-result/seoul")
def planner_edit_result_seoul(request: Request):
    return templates.TemplateResponse(request=request, name="pages/planner/edit_result_seoul.html")
