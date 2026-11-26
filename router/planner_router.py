"""planner 화면 반환 전용. 인증·검색·저장 비즈니스 로직 없음."""
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

import pandas as pd

<<<<<<< HEAD
# 1.단 데이터를 읽어와.
df_train_travel = pd.read_csv('./assets/data/TN_TRAVEL.csv', sep=',')
df_train_traveller_master = pd.read_csv('./assets/data/TN_TRAVELLER_MASTER.csv', sep=',')
df_visit_area_info = pd.read_csv('./assets/data/TN_VISIT_AREA_INFO.csv', sep=',')
df_test_travel = pd.read_csv('./assets/data/VL_TRAVEL.csv', sep=',')
df_test_traveller_master = pd.read_csv('./assets/data/VL_TRAVELLER_MASTER.csv', sep=',')
df_test_area_info = pd.read_csv('./assets/data/VL_VISIT_AREA_INFO.csv', sep=',')
=======
import typing as Literal


# # 1.단 데이터를 읽어와.
# df_train_travel = pd.read_csv('./assets/data/TN_TRAVEL.csv', sep=',')
# df_train_traveller_master = pd.read_csv('./assets/data/TN_TRAVELLER_MASTER.csv', sep=',')
# df_visit_area_info = pd.read_csv('./assets/data/TN_VISIT_AREA_INFO.csv', sep=',')
# df_test_travel = pd.read_csv('./assets/data/VL_TRAVEL.csv', sep=',')
# df_test_traveller_master = pd.read_csv('./assets/data/VL_TRAVELLER_MASTER.csv', sep=',')
# df_test_area_info = pd.read_csv('./assets/data/VL_VISIT_AREA_INFO.csv', sep=',')
>>>>>>> work/용준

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

<<<<<<< HEAD
# 2.제 데이터를 전처리해.

df_first_join = pd.merge(
    df_train_travel,
    df_train_traveller_master,
    on='TRAVELER_ID',
    how='inner'
)

# join 체크
print('1차 전처리:', df_first_join, '1차 전처리 끝')

df_train_join = pd.merge(
    df_first_join,
    df_visit_area_info,
    on='TRAVEL_ID',
    how='inner'
)

# join 체크
print('2차 전처리:', df_train_join, '2차 전처리 끝')

# 3차 전처리
df_selected = df_visit_area_info[
    ['VISIT_AREA_ID', 'DGSTFN', 'REVISIT_INTENTION', 'RCMDTN_INTENTION']
]

df_selected['gaechoo'] = ((df_selected['DGSTFN'] >= 4 )
                                &(df_selected['REVISIT_INTENTION'] >= 4)
                                &(df_selected['RCMDTN_INTENTION'] >= 4)).astype(int)
# df_visit_area_info['gaechoo'] = (df_visit_area_info['REVISIT_INTENTION'] >= 4).astype(int)
y = df_selected['gaechoo']

# 문제 데이터 만들기
X = df_selected.drop(
    columns=['DGSTFN','REVISIT_INTENTION', 'RCMDTN_INTENTION', 'gaechoo']
)
# 깊은 복사 : 원본이 지워지는 게 아니다.
# 문제지에서 정답을 지운 상태

# 데이터 쪼개기
# 학습 데이터와 테스트 데이터 분리
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y 
)
=======
# # 2.제 데이터를 학습시켜.

# df_visit_area_info['gaechoo'] = ((df_visit_area_info['DGSTFN'] >= 4 )
#                                 &(df_visit_area_info['REVISIT_INTENTION'] >= 4)
#                                 &(df_visit_area_info['RCMDTN_INTENTION'] >= 4)).astype(int)
# # df_visit_area_info['gaechoo'] = (df_visit_area_info['REVISIT_INTENTION'] >= 4).astype(int)
# y = df_visit_area_info['gaechoo']

# # 문제 데이터 만들기
# X = df_visit_area_info.drop(
#     columns=['DGSTFN','REVISIT_INTENTION', 'RCMDTN_INTENTION', 'gaechoo']
# )
# # 깊은 복사 : 원본이 지워지는 게 아니다.
# # 문제지에서 정답을 지운 상태

# # 전처리
# X = X.drop(
#     columns=[
#         'VISIT_AREA_ID',
#         'TRAVEL_ID',
#         'VISIT_AREA_NM',
#         'ROAD_NM_ADDR',
#         'LOTNO_ADDR',
#         'ROAD_NM_CD',
#         'LOTNO_CD',
#         'POI_ID',
#         'RESIDENCE_TIME_MIN',
#         'REVISIT_YN'
#         ]
# )

# # 데이터 쪼개기
# # 학습 데이터와 테스트 데이터 분리
# X_train, X_test, y_train, y_test = train_test_split(
#     X, y,
#     test_size=0.2,
#     random_state=42,
#     stratify=y 
# )
>>>>>>> work/용준

# print('-' * 20,'개추 출력','-'*20)
# # print(df_visit_area_info['gaechoo'])
# print("문제지:", X_train, "문제지 끝")
# print("정답지:", y_train, "정답지 끝")

# # 어떻게 할지 선언
# model = RandomForestClassifier(
#     n_estimators=100,
#     random_state=42
# )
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
