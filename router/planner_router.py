"""planner 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score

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

# 2-4. TRAVEL_PURPOSE를 TRAVEL_PURPOSE_1, ... TRAVEL_PURPOSE_21로 분리
# TRAVEL_PURPOSE 분리
purpose_split = (
    # TRAVEL_PURPOSE 컬럼의
    df_selected['TRAVEL_PURPOSE']
    # 제일 마지막의 ;을 제거
    .str.rstrip(';')
    # 그 뒤 ;을 기준으로 split. split한 것을 여러 컬럼으로 구성
    .str.split(';', expand=True)
)

# 분리된 데이터에 컬럼명 지정
purpose_split.columns = [
    # for comprehension. 'TRAVEL_PURPOSE_{i+1}'의 이름으로 생성.
    f'TRAVEL_PURPOSE_{i+1}'
    for i in range(purpose_split.shape[1])
]

# 기존 데이터에 추가
df_selected[purpose_split.columns] = purpose_split

# 3. 학습.
# 3-1. 정답 데이터 생성.
df_selected['gaechoo'] = ((df_selected['DGSTFN'] >= 4 )
                                &(df_selected['REVISIT_INTENTION'] >= 4)
                                &(df_selected['RCMDTN_INTENTION'] >= 4)).astype(int)
y = df_selected['gaechoo']

# 3-2. 문제 데이터 만들기
# TRAVEL_PURPOSE는 ;로 여러 값이 들어가있어
# model.fit에서 ValueError가 나므로 drop해줌.
X = df_selected.drop(
    columns=['TRAVEL_PURPOSE','DGSTFN','REVISIT_INTENTION', 'RCMDTN_INTENTION', 'gaechoo']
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


model.fit(X_train, y_train) # 학습
# fit() : 머신러닝 모델을 실제 데이터에 학습시키기
# 실제 데이터를 학습시키기
# X_train : 입력(문제) 데이터
# y_train : 정답 데이터
# 학습이 끝나면 model 안에 저장된다

y_pred = model.predict(X_test)
print('예측 결과:', y_pred)

print("실제 정답:", y_test.values[:10])
print("모델 예측:", y_pred[:10])

# 4. 모델 성능 평가
# train 데이터로 학습한 모델에
# 모의고사 문제인 test 데이터를 예측하라고 한다
pred = model.predict(X_test)

# 실제 정답y_test과 예측 답pred으로 f1 점수를 낸다
f1 = f1_score(y_test, pred)
# f1은 정밀도와 재현율을 함께 고려하는 지표다
# 단지 답만 점검하는 것이 아니라 실제 좋은 와인(1)을 잘 찾았는지도 고려한다.
# 점수는 0~1까지 1이 좋은 것
print("f1 평가 점수:", f1)

# 0~1
# 1: 완벽, 0.5는 랜덤, 0.5 미만 좋지 않음
proba = model.predict_proba(X_test)[:, 1]
# [:, 1] 전체 행에서 두번째 컬럼(좋은 와인의 확률)만 추출
auc = roc_auc_score(y_test, proba)
print("roc_auc 평가 점수:", auc)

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
