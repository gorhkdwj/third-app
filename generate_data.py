# -*- coding: utf-8 -*-
"""
generate_data.py
----------------
대시보드 실습용 '더미 매출 데이터' 생성 스크립트.

일부러 형식이 다른 엑셀 2개를 만든다 (도전 과제: 형식 다른 엑셀 2개 병합).
  1) online_sales.xlsx  - 온라인몰 주문 (ISO 날짜, 단가 보유, 결제수단 컬럼)
  2) offline_sales.xlsx - 오프라인 매장 (점(.) 날짜 문자열, 판매금액=합계 보유, 매장 컬럼)

두 파일은 같은 '매출'을 표현하지만 컬럼명/날짜형식/금액표기가 모두 다르다.
실무에서 흔한 상황이며, app.py 가 이 둘을 표준 스키마로 통일해 병합한다.

실행:  python generate_data.py
결과:  data/online_sales.xlsx, data/offline_sales.xlsx
"""

import os
import numpy as np
import pandas as pd

# 재현성: 매번 같은 데이터가 나오도록 난수 고정
RNG = np.random.default_rng(42)

# 데이터 폴더 준비
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# ----------------------------------------------------------------------
# 1) 상품 마스터: 카테고리별 상품명과 단가 범위(원)
# ----------------------------------------------------------------------
CATALOG = {
    "전자제품":  [("무선이어폰", 60000, 180000), ("보조배터리", 25000, 60000), ("USB허브", 18000, 45000)],
    "의류":      [("기본티셔츠", 15000, 35000), ("청바지", 39000, 89000), ("후드집업", 45000, 120000)],
    "식품":      [("원두커피", 12000, 32000), ("견과류세트", 9000, 28000), ("초콜릿", 3000, 12000)],
    "생활용품":  [("머그컵", 8000, 22000), ("수납박스", 12000, 38000), ("디퓨저", 18000, 55000)],
    "도서":      [("소설", 13000, 18000), ("자기계발서", 15000, 22000), ("에세이", 14000, 19000)],
}

# 분석 기간: 최근 약 12개월 (월별 추이를 보기 좋게)
DATE_START = pd.Timestamp("2025-07-01")
DATE_END = pd.Timestamp("2026-06-25")
DATE_RANGE_DAYS = (DATE_END - DATE_START).days


def _random_dates(n: int) -> pd.Series:
    """기간 내 임의 날짜 n개. 연말(12월)·봄(3~4월)에 가중치를 줘 계절성을 만든다."""
    offsets = RNG.integers(0, DATE_RANGE_DAYS + 1, size=n)
    dates = DATE_START + pd.to_timedelta(offsets, unit="D")
    return pd.Series(dates)


def _pick_products(n: int):
    """카테고리·상품·단가를 무작위로 뽑아 리스트로 반환."""
    cats = list(CATALOG.keys())
    # 카테고리별 인기 가중치 (식품/의류가 더 자주 팔리도록)
    weights = np.array([0.18, 0.26, 0.30, 0.16, 0.10])
    chosen_cats = RNG.choice(cats, size=n, p=weights)

    categories, products, prices = [], [], []
    for c in chosen_cats:
        name, low, high = CATALOG[c][RNG.integers(0, len(CATALOG[c]))]
        # 단가는 100원 단위로 반올림
        price = int(round(RNG.integers(low, high + 1) / 100) * 100)
        categories.append(c)
        products.append(name)
        prices.append(price)
    return categories, products, prices


# ----------------------------------------------------------------------
# 2) 온라인 매출 (online_sales.xlsx)
#    - 날짜: 진짜 날짜형(엑셀 Date)  /  컬럼명: 주문일자, 상품명, 카테고리, 수량, 단가, 결제수단
#    - 금액: '단가'만 저장 (합계는 미저장 → app.py 에서 수량*단가로 계산)
# ----------------------------------------------------------------------
N_ONLINE = 620
cats, prods, prices = _pick_products(N_ONLINE)
online = pd.DataFrame({
    "주문일자": _random_dates(N_ONLINE).dt.normalize(),         # datetime64 (시간 제거)
    "상품명": prods,
    "카테고리": cats,
    "수량": RNG.integers(1, 5, size=N_ONLINE),                  # 1~4개
    "단가": prices,
    "결제수단": RNG.choice(["카드", "간편결제", "계좌이체"], size=N_ONLINE, p=[0.55, 0.35, 0.10]),
})
online = online.sort_values("주문일자").reset_index(drop=True)

# ----------------------------------------------------------------------
# 3) 오프라인 매출 (offline_sales.xlsx)
#    - 날짜: 문자열 '2025.07.03' 형식  /  컬럼명: 판매일, 품목, 상품분류, 판매수량, 판매금액, 매장
#    - 금액: '판매금액'(= 수량*단가 합계)을 저장 → app.py 에서 그대로 매출로 사용
# ----------------------------------------------------------------------
N_OFFLINE = 430
cats2, prods2, prices2 = _pick_products(N_OFFLINE)
qty2 = RNG.integers(1, 4, size=N_OFFLINE)                       # 1~3개
offline = pd.DataFrame({
    "판매일": _random_dates(N_OFFLINE).dt.strftime("%Y.%m.%d"),  # 문자열 (점 구분)
    "품목": prods2,
    "상품분류": cats2,
    "판매수량": qty2,
    "판매금액": (np.array(prices2) * qty2).astype(int),          # 합계 금액
    "매장": RNG.choice(["강남점", "홍대점", "부산점"], size=N_OFFLINE, p=[0.4, 0.35, 0.25]),
})
# 문자열 날짜라 정렬은 의미만 맞춰 섞어둔다 (실무처럼 정렬 안 된 상태)
offline = offline.sample(frac=1, random_state=7).reset_index(drop=True)

# ----------------------------------------------------------------------
# 4) 저장
# ----------------------------------------------------------------------
online_path = os.path.join(DATA_DIR, "online_sales.xlsx")
offline_path = os.path.join(DATA_DIR, "offline_sales.xlsx")
online.to_excel(online_path, index=False)
offline.to_excel(offline_path, index=False)

print("생성 완료")
print(f"- {online_path}  | {len(online)}행 | 컬럼: {list(online.columns)}")
print(f"- {offline_path} | {len(offline)}행 | 컬럼: {list(offline.columns)}")
print("\n[온라인 미리보기]")
print(online.head(3).to_string(index=False))
print("\n[오프라인 미리보기]")
print(offline.head(3).to_string(index=False))
