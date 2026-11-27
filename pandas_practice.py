import pandas as pd  # 표 형태 데이터를 다루는 라이브러리

# CSV 파일을 읽어서 df(데이터프레임, 엑셀 표 같은 것)에 담기
df = pd.read_csv("sales_sample.csv")

# 1. 행/열 개수: shape는 (행 개수, 열 개수) 묶음을 돌려준다
rows, cols = df.shape
print("=== 1. 행/열 개수 ===")
print(f"행: {rows}개, 열: {cols}개")

# 2. 열 이름과 자료형: dtypes는 각 열이 숫자인지 글자인지 알려준다
print("\n=== 2. 열 이름과 자료형 ===")
print(df.dtypes)

# 3. 빈칸 개수: isna()로 빈칸이면 True, sum()으로 열마다 True 개수를 센다
print("\n=== 3. 열별 빈칸 개수 ===")
print(df.isna().sum())

# 4. 숫자 열 요약: describe()는 개수, 평균, 최솟값, 최댓값 등을 한 번에 보여준다
print("\n=== 4. 숫자 열 요약 ===")
print(df.describe())

# 5. 조건으로 골라내기: 서울 지역 + 매출 10만 원 이상
print("\n=== 5. 서울 & 매출 10만 원 이상 주문 ===")
is_seoul = df["region"] == "서울"          # 지역이 서울이면 True, 아니면 False
is_big = df["sales"] >= 100000            # 매출이 10만 원 이상이면 True
seoul_big = df[is_seoul & is_big]         # 두 조건이 모두 True인 행만 남기기
print(f"해당 주문: {len(seoul_big)}건")     # len()으로 남은 행 개수 세기
