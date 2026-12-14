import streamlit as st
import plotly.express as px
from analysis import (load_data, extract_nouns, word_freq, DEFAULT_STOP,
                      monthly_trend, articles_with)

st.set_page_config(page_title="뉴스 텍스트마이닝", layout="wide")
st.title("뉴스 텍스트마이닝")


@st.cache_data
def prepare(file):
    df = load_data(file)
    df["토큰"] = df["텍스트"].apply(extract_nouns)
    return df


file = st.file_uploader("빅카인즈 엑셀 파일을 올려 주세요", type=["xlsx"])
if file is None:
    st.stop()

with st.spinner("형태소 분석 중이에요. 처음 한 번만 오래 걸려요..."):
    df = prepare(file)

# ── 왼쪽 사이드바: 분석 설정 (모든 탭에 공통) ──
st.sidebar.header("분석 설정")
keyword = st.sidebar.text_input("검색어", "딥페이크")
title_only = st.sidebar.checkbox("제목에 검색어가 들어간 기사만 보기")
extra = st.sidebar.text_area("추가 불용어 (쉼표로 구분)", "")
stopwords = DEFAULT_STOP | {w.strip() for w in extra.split(",") if w.strip()}

view = df[df["제목"].str.contains(keyword, na=False)] if title_only else df

st.write(
    f"분석 대상 기사: **{len(view):,}건** / 전체 {len(df):,}건 "
    f"({view['날짜'].min():%Y-%m-%d} ~ {view['날짜'].max():%Y-%m-%d})"
)

tab1, tab2, tab3 = st.tabs(["단어 빈도", "월별 추이", "기사 찾기"])

# ── 탭 1: 단어 빈도 ──
with tab1:
    n = st.slider("상위 몇 개 단어를 볼까요?", 10, 50, 30)
    top = word_freq(view["토큰"], stopwords, n)
    fig = px.bar(top.sort_values("빈도"), x="빈도", y="단어",
                 orientation="h", height=25 * n + 100)
    st.plotly_chart(fig, use_container_width=True)
    st.download_button("결과 CSV 받기",
                       top.to_csv(index=False).encode("utf-8-sig"),
                       "word_freq.csv")

# ── 탭 2: 월별 추이 ──
with tab2:
    words_in = st.text_input("비교할 단어 (쉼표로 구분)", "선거, 성범죄")
    words = [w.strip() for w in words_in.split(",") if w.strip()]
    mode = st.radio("세로축", ["기사 수", "비율(%)"], horizontal=True)
    if words:
        trend = monthly_trend(view, words)
        fig2 = px.line(trend, x="월", y=mode, color="단어", markers=True)
        st.plotly_chart(fig2, use_container_width=True)
        st.caption("비율(%) = 그 달 분석 대상 기사 중 그 단어가 나온 기사의 비율. "
                   "달마다 전체 기사 수가 다르니, 흐름을 비교할 땐 비율이 더 정확해요.")

# ── 탭 3: 기사 찾기 ──
with tab3:
    word = st.text_input("찾을 단어", "박완수")
    if word:
        found = articles_with(view, word.strip())
        st.write(f"'{word}'가 나온 기사: **{len(found):,}건**")
        st.dataframe(
            found, use_container_width=True, hide_index=True,
            column_config={
                "날짜": st.column_config.DateColumn("날짜", format="YYYY-MM-DD"),
                "URL": st.column_config.LinkColumn("원문"),
            },
        )