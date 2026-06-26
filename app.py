# -*- coding: utf-8 -*-
"""
매출 대시보드 (Streamlit)
=========================
도전 과제 3개를 한 화면에 담았다.
  1) 형식이 다른 엑셀 2개 병합  : online_sales.xlsx + offline_sales.xlsx
  2) 외부 API 한 칸 추가         : 환율 API로 원화 매출을 USD로 환산 (키 불필요)
  3) Streamlit Cloud 배포 대비   : data/ 폴더의 엑셀을 함께 커밋해 어디서나 동일 동작

실행:  streamlit run app.py
"""

import os
import pandas as pd
import requests
import plotly.express as px
import streamlit as st

# ----------------------------------------------------------------------
# 0. 페이지 기본 설정  (항상 스크립트 맨 위에서 한 번)
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="매출 대시보드",
    page_icon="📊",
    layout="wide",                 # 넓은 레이아웃
    initial_sidebar_state="expanded",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# Plotly 공통 색/템플릿 (한글은 브라우저가 렌더 → 폰트 설치 불필요)
PLOT_TEMPLATE = "plotly_white"
COLOR_SEQ = px.colors.qualitative.Set2


# ----------------------------------------------------------------------
# 1. 데이터 로딩 + '형식이 다른 엑셀 2개' 병합
#    @st.cache_data : 한 번 읽으면 캐시에 저장 → 필터를 바꿔도 매번 다시 안 읽음(빠름)
# ----------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    online = pd.read_excel(os.path.join(DATA_DIR, "online_sales.xlsx"))
    offline = pd.read_excel(os.path.join(DATA_DIR, "offline_sales.xlsx"))

    # (A) 온라인 → 표준 스키마로 변환
    #     - 주문일자: 이미 날짜형 / 매출: '단가'만 있으므로 수량*단가로 계산
    on = pd.DataFrame({
        "날짜": pd.to_datetime(online["주문일자"]),
        "채널": "온라인",
        "카테고리": online["카테고리"],
        "상품": online["상품명"],
        "수량": online["수량"].astype(int),
        "매출": (online["수량"] * online["단가"]).astype(int),
        "상세": online["결제수단"],          # 온라인은 결제수단
    })

    # (B) 오프라인 → 표준 스키마로 변환
    #     - 판매일: '2026.05.26' 문자열 → 날짜형으로 파싱 / 판매금액: 이미 합계
    off = pd.DataFrame({
        "날짜": pd.to_datetime(offline["판매일"], format="%Y.%m.%d"),
        "채널": "오프라인",
        "카테고리": offline["상품분류"],
        "상품": offline["품목"],
        "수량": offline["판매수량"].astype(int),
        "매출": offline["판매금액"].astype(int),
        "상세": offline["매장"],             # 오프라인은 매장
    })

    # (C) 같은 스키마가 됐으니 위아래로 합친다
    df = pd.concat([on, off], ignore_index=True)
    df["연월"] = df["날짜"].dt.to_period("M").astype(str)   # 2025-07 형태
    return df.sort_values("날짜").reset_index(drop=True)


# ----------------------------------------------------------------------
# 2. 외부 API: USD→KRW 환율 (키 불필요)
#    3단계 안전장치로 어떤 상황에서도 화면이 멈추지 않게 한다.
#    ttl=3600 : 1시간 동안 캐시(같은 환율 재사용) → API 호출 최소화
# ----------------------------------------------------------------------
@st.cache_data(ttl=3600)
def get_usd_krw():
    # 1순위: Frankfurter (유럽중앙은행 기준, 무료·무키)
    try:
        r = requests.get("https://api.frankfurter.app/latest?from=USD&to=KRW", timeout=5)
        r.raise_for_status()
        return float(r.json()["rates"]["KRW"]), "Frankfurter (ECB)", True
    except Exception:
        pass
    # 2순위: open.er-api.com (무료·무키)
    try:
        r = requests.get("https://open.er-api.com/v6/latest/USD", timeout=5)
        r.raise_for_status()
        return float(r.json()["rates"]["KRW"]), "open.er-api.com", True
    except Exception:
        pass
    # 3순위: 고정값 (네트워크가 막혀도 대시보드는 계속 동작)
    return 1380.0, "고정값(오프라인 대비)", False


def won(x) -> str:
    """원화 보기 좋게: 1,234,000원"""
    return f"{x:,.0f}원"


# ----------------------------------------------------------------------
# 3. 데이터 준비
# ----------------------------------------------------------------------
df = load_data()
usd_krw, fx_source, fx_live = get_usd_krw()

# ----------------------------------------------------------------------
# 4. 사이드바 필터
# ----------------------------------------------------------------------
st.sidebar.header("🔎 필터")

min_d, max_d = df["날짜"].min().date(), df["날짜"].max().date()
date_sel = st.sidebar.date_input(
    "기간",
    value=(min_d, max_d),
    min_value=min_d,
    max_value=max_d,
)
# date_input은 1개만 고르면 단일값을 반환 → 항상 (시작, 끝) 형태로 보정
if isinstance(date_sel, (list, tuple)) and len(date_sel) == 2:
    start_d, end_d = date_sel
else:
    start_d, end_d = min_d, max_d

cat_opts = sorted(df["카테고리"].unique())
cat_sel = st.sidebar.multiselect("카테고리", cat_opts, default=cat_opts)

ch_opts = ["온라인", "오프라인"]
ch_sel = st.sidebar.multiselect("판매 채널", ch_opts, default=ch_opts)

st.sidebar.divider()
st.sidebar.caption(f"💱 환율 출처: {fx_source}\n\n1 USD = {usd_krw:,.1f} KRW")
if not fx_live:
    st.sidebar.warning("환율 API에 연결하지 못해 고정값을 사용 중입니다.")

# 필터 적용
mask = (
    (df["날짜"].dt.date >= start_d)
    & (df["날짜"].dt.date <= end_d)
    & (df["카테고리"].isin(cat_sel))
    & (df["채널"].isin(ch_sel))
)
fdf = df[mask].copy()

# ----------------------------------------------------------------------
# 5. 본문 헤더
# ----------------------------------------------------------------------
st.title("📊 매출 대시보드")
st.caption(
    "온라인·오프라인 매출 엑셀 2개를 병합하고, 실시간 환율 API로 USD 환산을 더한 대시보드입니다."
)

if fdf.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다. 필터를 조정해 주세요.")
    st.stop()

# ----------------------------------------------------------------------
# 6. KPI 카드
# ----------------------------------------------------------------------
total_sales = int(fdf["매출"].sum())
total_qty = int(fdf["수량"].sum())
order_cnt = len(fdf)
avg_order = total_sales / order_cnt if order_cnt else 0
sales_usd = total_sales / usd_krw

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("총 매출", won(total_sales))
c2.metric("총 매출 (USD)", f"${sales_usd:,.0f}")
c3.metric("주문 건수", f"{order_cnt:,}건")
c4.metric("총 판매수량", f"{total_qty:,}개")
c5.metric("평균 객단가", won(avg_order))

st.divider()

# ----------------------------------------------------------------------
# 7. 차트
# ----------------------------------------------------------------------
# (1) 월별 매출 추이 — 채널별로 나눠 라인
left, right = st.columns((3, 2))
with left:
    st.subheader("월별 매출 추이")
    trend = fdf.groupby(["연월", "채널"], as_index=False)["매출"].sum()
    fig_trend = px.line(
        trend, x="연월", y="매출", color="채널",
        markers=True, template=PLOT_TEMPLATE, color_discrete_sequence=COLOR_SEQ,
    )
    fig_trend.update_layout(yaxis_title="매출(원)", xaxis_title="", legend_title="")
    st.plotly_chart(fig_trend, width="stretch")

# (2) 채널별 매출 비중 — 도넛
with right:
    st.subheader("채널별 매출 비중")
    by_ch = fdf.groupby("채널", as_index=False)["매출"].sum()
    fig_ch = px.pie(
        by_ch, names="채널", values="매출", hole=0.5,
        template=PLOT_TEMPLATE, color_discrete_sequence=COLOR_SEQ,
    )
    fig_ch.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig_ch, width="stretch")

# (3) 카테고리별 매출 — 막대 / (4) 상위 상품 — 가로 막대
left2, right2 = st.columns(2)
with left2:
    st.subheader("카테고리별 매출")
    by_cat = fdf.groupby("카테고리", as_index=False)["매출"].sum().sort_values("매출", ascending=False)
    fig_cat = px.bar(
        by_cat, x="카테고리", y="매출", color="카테고리",
        template=PLOT_TEMPLATE, color_discrete_sequence=COLOR_SEQ, text_auto=".2s",
    )
    fig_cat.update_layout(showlegend=False, yaxis_title="매출(원)", xaxis_title="")
    st.plotly_chart(fig_cat, width="stretch")

with right2:
    st.subheader("매출 상위 상품 TOP 10")
    by_prod = (
        fdf.groupby("상품", as_index=False)["매출"].sum()
        .sort_values("매출", ascending=True).tail(10)
    )
    fig_prod = px.bar(
        by_prod, x="매출", y="상품", orientation="h",
        template=PLOT_TEMPLATE, color_discrete_sequence=COLOR_SEQ, text_auto=".2s",
    )
    fig_prod.update_layout(yaxis_title="", xaxis_title="매출(원)")
    st.plotly_chart(fig_prod, width="stretch")

st.divider()

# ----------------------------------------------------------------------
# 8. 상세 데이터 + 다운로드
# ----------------------------------------------------------------------
st.subheader("상세 데이터")
show = fdf[["날짜", "채널", "카테고리", "상품", "수량", "매출", "상세"]].copy()
show["날짜"] = show["날짜"].dt.strftime("%Y-%m-%d")
st.dataframe(show, width="stretch", hide_index=True)

# CSV 다운로드 (utf-8-sig: 엑셀에서 한글 안 깨지게)
csv = show.to_csv(index=False).encode("utf-8-sig")
st.download_button("⬇️ 필터된 데이터 CSV로 받기", csv, "filtered_sales.csv", "text/csv")

st.caption(
    f"데이터: 더미(온라인 {int((df['채널']=='온라인').sum())}건 + 오프라인 "
    f"{int((df['채널']=='오프라인').sum())}건) · 환율 출처: {fx_source}"
)
