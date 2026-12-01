"""실습 13.3 - 서울 공공자전거 대여소 현황 앱 (Streamlit).

실행:  streamlit run app.py
인증키: .env 에 SEOUL_API_KEY=발급받은키 를 적는다.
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
    "실시간 데이터 확인을 위해 '새로 받기' 버튼을 눌러주세요 ! (1분에 한번만 가능합니다)",
    "본 데이터는 서울 열린데이터광장 API를 통해 제공되는 실시간 대여소 현황입니다.",
    "실제 대여소 현황과 다를 수 있습니다. ",
    "본 앱은 서울 열린데이터광장 API를 이용한 실습용 과제입니다. ",
    "수원삼성 블루윙즈 내년엔 우승해보자"]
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
    st.warning("인증키가 없어 샘플 데이터만 불러왔습니다.")

word = st.text_input("대여소 이름 검색 (예: 합정역)", help="대여소 이름에 포함된 단어를 입력하세요. 대소문자 구분하지 않습니다.")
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
    colors = found["남은 자전거"].map(lambda n: "#E53935" if n == 0 else "#43A047")  # 0대 빨강, 그 외 초록
    st.map(found.assign(color=colors), latitude="lat", longitude="lon", size=30, color="color")
    st.caption("🔴 빨강: 남은 자전거 0대  ·  🟢 초록: 1대 이상")

st.caption(f"받은 시각: {fetched_at:%Y-%m-%d %H:%M:%S} (한국 시각)")
st.caption("출처: 서울 열린데이터광장, 서울시 공공자전거 실시간 대여정보")
with st.expander("이 화면의 한계"):
    for line in APP_LIMITS:
        st.write("- " + line)
