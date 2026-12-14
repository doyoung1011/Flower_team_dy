import pandas as pd

from assets.ml.preprocess import preprocess_features

# JOIN 완료 데이터 불러오기
df = pd.read_csv("assets/data/TN_JOINED.csv")

# 전처리 실행
X = preprocess_features(df)

# 결과 확인
print("=" * 50)
print("[전처리 테스트 결과]")
print("원본 데이터 크기:", df.shape)
print("전처리 데이터 크기:", X.shape)
print("특성 개수:", len(X.columns))
print("결측값 개수:", X.isna().sum().sum())
print("중복 컬럼 개수:", X.columns.duplicated().sum())
print("모든 특성이 0인 행:", (X.sum(axis=1) == 0).sum())
print("=" * 50)

print("\n[전처리 결과 샘플]")
print(X.head())