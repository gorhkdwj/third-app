# 📊 매출 대시보드 (Streamlit)

온라인·오프라인 매출 엑셀 2개를 병합하고, 실시간 환율 API로 USD 환산을 더한 인터랙티브 대시보드입니다.

## 한눈에 보기

- **형식이 다른 엑셀 2개 병합** — 컬럼명·날짜형식·금액표기가 서로 다른 두 파일을 표준 스키마로 통일
- **외부 API 연동** — 키 없는 환율 API(Frankfurter)로 원화 매출을 달러로 환산 (3단계 안전장치)
- **인터랙티브 필터** — 기간·카테고리·채널로 즉시 재집계
- **시각화** — 월별 추이, 채널 비중, 카테고리·상품별 매출, 상세 테이블 + CSV 다운로드

## 폴더 구조

```
day2/
├── app.py                  # 대시보드 본체
├── generate_data.py        # 더미 엑셀 2개 생성 스크립트
├── requirements.txt        # 필요한 패키지
├── README.md
├── .gitignore
└── data/
    ├── online_sales.xlsx   # 온라인(주문일자/단가/결제수단)
    └── offline_sales.xlsx  # 오프라인(판매일 문자열/판매금액/매장)
```

## 로컬 실행

```bash
# 1) 패키지 설치
pip install -r requirements.txt

# 2) (선택) 더미 데이터 다시 만들기
python generate_data.py

# 3) 실행
streamlit run app.py
```

실행하면 브라우저에 `http://localhost:8501` 이 열립니다.

## Streamlit Cloud 배포

1. 이 폴더를 GitHub 저장소에 올립니다 (`data/` 의 엑셀 2개 포함).
2. [share.streamlit.io](https://share.streamlit.io) 에서 GitHub 계정으로 로그인합니다.
3. **New app** → 저장소·브랜치 선택 → Main file path 에 `app.py` 입력 → **Deploy**.
4. 1~2분 뒤 `https://<앱이름>.streamlit.app` 공유 URL이 생성됩니다.

## 데이터 안내

모든 데이터는 학습용 **더미 데이터**이며 실제 거래·개인정보가 아닙니다.
환율만 공개 API에서 실시간으로 가져옵니다.
