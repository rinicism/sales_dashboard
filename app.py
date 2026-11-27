import streamlit as st  # 웹 화면을 만드는 라이브러리
import pandas as pd      # 표 형태 데이터를 다루는 라이브러리

# 페이지 설정: 브라우저 탭 제목과 넓은 화면(wide) 레이아웃 사용
st.set_page_config(page_title="지역별 카테고리 추천 서비스", layout="wide")

# 화면 맨 위 제목과 캡션(작은 설명 글) - 데이터에 문제가 있어도 제목은 보이도록 먼저 그린다
st.title("지역별 카테고리 추천 서비스")
st.caption("특정 지역에 어떤 상품을 판매하는 것이 유리할까?")

FILE_NAME = "sales_sample.csv"                                  # 읽을 파일 이름
NEED_COLUMNS = ["date", "region", "category", "sales", "quantity"]  # 꼭 있어야 하는 열


# 데이터 불러오기 함수
# @st.cache_data: 처음 한 번 읽은 결과를 기억해 두고, 조건을 바꿔 화면이 다시 그려져도 파일을 또 읽지 않는다
@st.cache_data
def load_data():
    try:
        # utf-8-sig: 일반 UTF-8 파일과 엑셀에서 저장한 UTF-8 파일을 모두 읽을 수 있다
        return pd.read_csv(FILE_NAME, encoding="utf-8-sig")
    except UnicodeDecodeError:
        # 한국어 윈도우 엑셀에서 저장한 파일(cp949)이면 다시 시도
        return pd.read_csv(FILE_NAME, encoding="cp949")


# ---------- 1. 파일 읽기: 실패하면 안내 문구만 보여주고 멈춘다 ----------
try:
    raw = load_data()
except FileNotFoundError:  # 파일이 없을 때
    st.error(
        f"데이터 파일을 찾을 수 없습니다. "
        f"파일 이름이 '{FILE_NAME}'인지, app.py와 같은 폴더에 있는지 확인해 주세요."
    )
    st.stop()
except Exception:  # 그 밖에 파일을 읽다가 생긴 모든 문제 (빈 파일, 깨진 파일 등)
    st.error(f"'{FILE_NAME}' 파일을 읽을 수 없습니다. 파일이 비어 있거나 CSV 형식이 맞는지 확인해 주세요.")
    st.stop()

# ---------- 2. 필요한 열이 다 있는지 확인 ----------
raw.columns = [str(c).strip() for c in raw.columns]  # 열 이름 앞뒤 공백 제거
missing = [c for c in NEED_COLUMNS if c not in raw.columns]  # 없는 열 목록
if missing:
    st.error(
        f"데이터 파일에 필요한 열이 없습니다: {', '.join(missing)}. "
        f"CSV 파일 첫 줄(열 이름)에 이 열을 추가해 주세요."
    )
    st.stop()

# ---------- 3. 데이터 정리: 잘못된 값은 빈칸으로 바꾼 뒤 그 행을 뺀다 ----------
df = raw[NEED_COLUMNS].copy()
# errors="coerce": 날짜·숫자로 바꿀 수 없는 값은 에러 대신 빈칸(NaN)으로 만든다
df["date"] = pd.to_datetime(df["date"], errors="coerce")
# "1,000"처럼 쉼표가 들어간 숫자도 읽을 수 있도록 쉼표를 먼저 지운다
df["sales"] = pd.to_numeric(df["sales"].astype(str).str.replace(",", ""), errors="coerce")
df["quantity"] = pd.to_numeric(df["quantity"].astype(str).str.replace(",", ""), errors="coerce")
df = df.replace([float("inf"), float("-inf")], float("nan"))  # 무한대 값도 빈칸으로
df = df.dropna()  # 빈칸이 하나라도 있는 행은 빼기

# 지역·카테고리 글자의 앞뒤 공백을 지우고, 글자가 비어 있는 행은 빼기
df["region"] = df["region"].astype(str).str.strip()
df["category"] = df["category"].astype(str).str.strip()
df = df[(df["region"] != "") & (df["category"] != "")]

# 금액과 수량을 정수로 맞추기 (쉼표 서식이 깔끔하게 나오도록)
df["sales"] = df["sales"].round().astype(int)
df["quantity"] = df["quantity"].round().astype(int)

# 정리하면서 빠진 행이 있으면 알려주기
dropped = len(raw) - len(df)
if dropped > 0:
    st.info(
        f"날짜·숫자가 잘못되었거나 빈칸이 있는 {dropped:,}건은 제외하고 보여 줍니다. "
        f"모든 주문을 포함하려면 파일에서 해당 행을 고쳐 주세요."
    )

# 쓸 수 있는 데이터가 한 건도 없으면 멈추기
if df.empty:
    st.warning("화면에 보여줄 수 있는 데이터가 없습니다. 파일에 날짜와 숫자가 올바르게 들어 있는지 확인해 주세요.")
    st.stop()

# ---------- 4. 왼쪽 사이드바: 조건(필터)을 고르는 곳 ----------
st.sidebar.header("조건 선택")

# 지역 목록 만들기: unique()로 중복 없이 뽑고 sorted()로 가나다순 정렬
region_list = sorted(df["region"].unique())
# selectbox: 목록 중 하나를 고르는 드롭다운 상자, 고른 값이 selected_region에 담긴다
selected_region = st.sidebar.selectbox("지역", region_list)

# 기간: 데이터의 가장 이른 날짜 ~ 가장 늦은 날짜
min_date = df["date"].min().date()  # .date(): 시각을 빼고 날짜만 남기기
max_date = df["date"].max().date()
if min_date == max_date:
    # 날짜가 하루뿐이면 슬라이더를 만들 수 없으므로 글자로만 보여준다
    start_date, end_date = min_date, max_date
    st.sidebar.write(f"기간: {min_date} (하루치 데이터)")
else:
    # 기간 슬라이더: 시작일과 종료일을 고른다
    start_date, end_date = st.sidebar.slider(
        "기간",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date),  # 처음에는 전체 기간이 선택된 상태
        format="YYYY-MM-DD",         # 화면에 날짜를 보여주는 모양
    )

# 조건으로 걸러낸 데이터 만들기: 지역이 같고, 날짜가 기간 안에 있는 주문만 남긴다
is_region = df["region"] == selected_region
is_period = (df["date"].dt.date >= start_date) & (df["date"].dt.date <= end_date)
filtered = df[is_region & is_period]

# 필터 아래에 몇 건이 선택됐는지 표시
st.sidebar.write(f"선택 조건: {len(filtered):,}건 / 전체 {len(df):,}건")

# 조건에 맞는 주문이 하나도 없으면 안내를 띄우고 멈춘다
# st.stop()이 아래의 탭·지표·그래프·표 코드보다 먼저 실행되므로 그것들은 그려지지 않는다
if filtered.empty:
    st.warning("선택한 조건에 맞는 데이터가 없습니다. 왼쪽 사이드바에서 기간을 늘리거나 다른 지역을 골라 조건을 넓혀 보세요.")
    st.stop()

# ---------- 5. 요약 숫자 계산 ----------
total_sales = filtered["sales"].sum()        # 지역 총 판매액 (매출 합계)
total_quantity = filtered["quantity"].sum()  # 지역 총 판매 수량 (수량 합계)
# 인기 카테고리: 카테고리별 판매 수량 합계를 구한 뒤 가장 큰 값의 이름(idxmax)을 고른다
top_category = filtered.groupby("category")["quantity"].sum().idxmax()

# 본문 탭 두 개 만들기
tab_summary, tab_detail = st.tabs(["요약", "상세 데이터"])

with tab_summary:  # '요약' 탭 안의 내용
    # 화면을 가로로 3칸 나누기
    col1, col2, col3 = st.columns(3)
    # st.metric: 큰 숫자 카드, {:,}는 천 단위마다 쉼표를 넣는 서식
    col1.metric(f"{selected_region} 총 판매액", f"{total_sales:,}원")
    col2.metric(f"{selected_region} 총 판매 수량", f"{total_quantity:,}개")
    col3.metric("인기 카테고리 (수량 기준)", top_category)

    # 카테고리별 합계 계산: groupby로 카테고리끼리 묶고 sum()으로 더하기
    quantity_by_category = filtered.groupby("category")["quantity"].sum()  # 수량 합계
    sales_by_category = filtered.groupby("category")["sales"].sum()        # 매출 합계

    # 그래프 두 개를 가로로 나란히 놓기 위해 2칸으로 나누기
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:  # 왼쪽 칸
        st.subheader("카테고리별 판매 수량 비교")  # 그래프 소제목
        # st.bar_chart: 막대그래프, x_label/y_label은 가로·세로 축 이름
        st.bar_chart(quantity_by_category, x_label="카테고리", y_label="판매 수량(개)")

    with chart_col2:  # 오른쪽 칸
        st.subheader("카테고리별 판매 금액 비교")
        st.bar_chart(sales_by_category, x_label="카테고리", y_label="판매 금액(원)")


# 평균 판매 단가 계산 함수: 수량이 0 이하이면 나눌 수 없으므로 None(값 없음)을 돌려준다
def calc_avg_price(row):
    if row["quantity"] <= 0:
        return None
    return round(row["sales"] / row["quantity"])


# 평균 판매 단가를 화면용 글자로 바꾸는 함수: 값이 없으면 '-'로 표시
def format_price(value):
    if pd.isna(value):
        return "-"
    return f"{int(value):,}원"


with tab_detail:  # '상세 데이터' 탭 안의 내용
    st.subheader(f"{selected_region} 카테고리 판매 분석 및 추천 순위")

    # 카테고리별로 수량 합계와 매출 합계를 한 번에 구하기
    # reset_index(): 카테고리 이름을 일반 열로 꺼내기
    rank_df = filtered.groupby("category")[["quantity", "sales"]].sum().reset_index()

    # 평균 판매 단가 = 판매 금액 / 판매 수량 (axis=1: 한 행씩 함수에 넣어 계산)
    rank_df["avg_price"] = rank_df.apply(calc_avg_price, axis=1)

    # 추천 순위: 판매 수량이 많은 순서, 수량이 같으면 판매 금액이 큰 순서
    rank_df = rank_df.sort_values(["quantity", "sales"], ascending=False)
    rank_df["rank"] = range(1, len(rank_df) + 1)  # 정렬된 순서대로 1, 2, 3... 번호 붙이기

    # 화면에 보여줄 표: 열 순서를 정하고 한국어 이름으로 바꾸기
    show_df = pd.DataFrame({
        "순위": rank_df["rank"],
        "카테고리": rank_df["category"],
        "판매수량": rank_df["quantity"].map(lambda x: f"{x:,}개"),  # 쉼표 + '개'
        "판매금액": rank_df["sales"].map(lambda x: f"{x:,}원"),     # 쉼표 + '원'
        "평균판매단가": rank_df["avg_price"].map(format_price),     # 쉼표 + '원', 계산 불가면 '-'
    })

    # width="stretch": 화면 폭에 맞추기, hide_index=True: 왼쪽 행 번호 숨기기
    st.dataframe(show_df, width="stretch", hide_index=True)
