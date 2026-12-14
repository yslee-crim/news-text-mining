import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx
from analysis import (load_data, extract_nouns, word_freq, DEFAULT_STOP,
                      monthly_trend, articles_with, cooccurrence, detect_groups,
                      topic_model)

st.set_page_config(page_title="뉴스 텍스트마이닝", layout="wide")
st.title("뉴스 텍스트마이닝")


@st.cache_data
def prepare(file):
    df = load_data(file)
    df["토큰"] = df["텍스트"].apply(extract_nouns)
    return df


@st.cache_data
def run_topics(token_tuple, stop_tuple, k):
    """같은 설정이면 다시 계산하지 않도록 결과를 기억해 둔다."""
    return topic_model(token_tuple, set(stop_tuple), k)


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

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["단어 빈도", "월별 추이", "기사 찾기", "단어 네트워크", "토픽 모델링"])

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

# ── 탭 4: 단어 네트워크 ──
with tab4:
    c1, c2 = st.columns(2)
    top_n = c1.slider("네트워크에 넣을 단어 수", 20, 100, 50)
    min_c = c2.slider("최소 동시출현 기사 수 (이보다 적으면 선을 안 그림)", 2, 200, 20)

    G = cooccurrence(view["토큰"], stopwords, top_n, min_c)

    if G.number_of_nodes() == 0:
        st.info("연결된 단어가 없어요. '최소 동시출현 기사 수'를 낮춰 보세요.")
    else:
        groups = detect_groups(G)
        pos = nx.spring_layout(G, k=0.6, seed=42, weight="weight")
        palette = px.colors.qualitative.Set2

        edge_x, edge_y = [], []
        for a, b in G.edges():
            edge_x += [pos[a][0], pos[b][0], None]
            edge_y += [pos[a][1], pos[b][1], None]
        fig4 = go.Figure()
        fig4.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines",
                                  line=dict(width=0.5, color="#bbbbbb"),
                                  hoverinfo="none"))

        nodes = list(G.nodes())
        freqs = [G.nodes[w]["freq"] for w in nodes]
        max_f = max(freqs)
        fig4.add_trace(go.Scatter(
            x=[pos[w][0] for w in nodes], y=[pos[w][1] for w in nodes],
            mode="markers+text", text=nodes, textposition="top center",
            marker=dict(size=[10 + 30 * f / max_f for f in freqs],
                        color=[palette[groups[w] % len(palette)] for w in nodes],
                        line=dict(width=1, color="white")),
            hovertext=[f"{w}: {f:,}건" for w, f in zip(nodes, freqs)],
            hoverinfo="text",
        ))
        fig4.update_layout(showlegend=False, height=700,
                           xaxis=dict(visible=False), yaxis=dict(visible=False),
                           margin=dict(l=0, r=0, t=20, b=0))
        st.plotly_chart(fig4, use_container_width=True)
        st.caption("점 크기 = 그 단어가 나온 기사 수, 선 = 같은 기사에 함께 나온 단어, "
                   "색 = 서로 촘촘히 이어진 단어 그룹")

        st.subheader("단어 그룹")
        for gid in sorted(set(groups.values())):
            members = sorted([w for w in nodes if groups[w] == gid],
                             key=lambda w: -G.nodes[w]["freq"])
            st.markdown(f"**그룹 {gid + 1}** ({len(members)}개): " + ", ".join(members))

# ── 탭 5: 토픽 모델링 ──
with tab5:
    k = st.slider("토픽 수", 3, 10, 5)
    st.caption("LDA는 함께 자주 나오는 단어 묶음으로 기사들을 k개 주제로 나눠요. "
               "토픽 이름은 자동으로 붙지 않아요. 주요 단어를 보고 직접 해석해야 해요.")

    with st.spinner("토픽 모델링 중이에요. 설정을 바꾸면 수십 초 걸릴 수 있어요..."):
        topics, doc_topic = run_topics(
            tuple(tuple(t) for t in view["토큰"]), tuple(sorted(stopwords)), k)

    # 1) 토픽 요약표
    st.subheader("토픽별 주요 단어")
    st.dataframe(topics, use_container_width=True, hide_index=True)

    # 기사마다 가장 확률이 높은 토픽을 붙인다
    tdf = view[["날짜", "언론사", "제목", "URL"]].copy()
    tdf["토픽"] = [f"토픽 {i + 1}" for i in doc_topic.argmax(axis=1)]
    tdf["확률"] = doc_topic.max(axis=1).round(2)
    tdf["월"] = tdf["날짜"].dt.to_period("M").astype(str)

    # 2) 월별 토픽 비중
    st.subheader("월별 토픽 비중")
    share = tdf.groupby(["월", "토픽"]).size().reset_index(name="기사 수")
    share["비율(%)"] = (share["기사 수"]
                       / share.groupby("월")["기사 수"].transform("sum") * 100).round(1)
    fig5 = px.area(share, x="월", y="비율(%)", color="토픽")
    st.plotly_chart(fig5, use_container_width=True)

    # 3) 토픽별 대표 기사
    st.subheader("토픽별 대표 기사")
    pick = st.selectbox("토픽 선택", topics["토픽"])
    rep = (tdf[tdf["토픽"] == pick]
           .sort_values("확률", ascending=False)
           .head(10)[["날짜", "언론사", "제목", "확률", "URL"]])
    st.dataframe(
        rep, use_container_width=True, hide_index=True,
        column_config={
            "날짜": st.column_config.DateColumn("날짜", format="YYYY-MM-DD"),
            "URL": st.column_config.LinkColumn("원문"),
        },
    )