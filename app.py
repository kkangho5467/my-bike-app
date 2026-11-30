"""실습 13.3 - 서울 공공자전거 대여소 현황 앱 (Streamlit).

실행:  streamlit run app.py
인증키: .env 에 SEOUL_API_KEY=발급받은키 를 적는다(.env.example 참고).
        Streamlit Community Cloud 에서는 Secrets 칸에 SEOUL_API_KEY = "발급받은키" 를 적는다.
        키가 없으면 sample 키로 대여소 5곳만 받는다.
"""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv

from bike_api import SAMPLE_KEY, BikeApiError, fetch_stations, search, summarize

# ===================== 학생이 바꿔 볼 값 =====================
APP_TITLE = "지금 따릉이 남은 대여소 찾기"
APP_LIMITS = [
    "화면의 자전거 수는 아래에 적힌 '받은 시각'의 값이다. 지금과 다를 수 있으니 '새로 받기'를 눌러 확인한다.",
    "AI가 예측한 숫자가 아니라 서울시 API가 보내 준 값을 그대로 보여 준다.",
    "자전거가 남아 있다고 표시돼도 도착했을 때 빌릴 수 있다는 보장은 없다(그사이 대여, 고장 등).",
    "남은 자전거가 거치대 수보다 많게 표시되는 대여소가 있다. 이 앱은 값을 고치지 않는다.",
]
# ============================================================

st.set_page_config(page_title=APP_TITLE, page_icon="🚲")
st.title(APP_TITLE)

load_dotenv(Path(__file__).parent / ".env")       # .env 의 값을 환경변수로 읽는다
key = os.getenv("SEOUL_API_KEY") or SAMPLE_KEY   # 키가 없으면 5곳만 받는다


@st.cache_data(ttl=60)  # 1분 동안은 API를 다시 호출하지 않는다
def load(api_key: str):
    return fetch_stations(api_key), datetime.now(ZoneInfo("Asia/Seoul"))


if st.button("새로 받기"):
    load.clear()

try:
    df, fetched_at = load(key)
except BikeApiError as exc:
    st.error(f"데이터를 받지 못했다. {exc}")
    st.stop()

if key == SAMPLE_KEY:
    st.warning("인증키가 없어 sample 키로 대여소 5곳만 받았다.")

word = st.text_input("대여소 이름 검색 (예: 합정역)", help="대여소 이름만 적는다. 이름·전화번호 같은 개인정보는 적지 않는다.")
found = search(df, word)
if st.checkbox("남은 자전거가 0대인 대여소만 보기"):
    found = found[found["남은 자전거"] == 0]

cols = st.columns(3)
for col, (label, value) in zip(cols, summarize(found).items()):
    col.metric(label, value)

st.dataframe(found[["대여소", "남은 자전거", "거치대 수"]], hide_index=True, width="stretch")
if found.empty:
    st.info("조건에 맞는 대여소가 없다.")
else:
    st.map(found, latitude="lat", longitude="lon", size=30)

st.caption(f"받은 시각: {fetched_at:%Y-%m-%d %H:%M:%S} (한국 시각)")
st.caption("출처: 서울 열린데이터광장, 서울시 공공자전거 실시간 대여정보")
with st.expander("이 화면의 한계"):
    for line in APP_LIMITS:
        st.write("- " + line)
