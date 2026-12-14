from collections import Counter
from itertools import combinations
import pandas as pd
import networkx as nx
from networkx.algorithms.community import greedy_modularity_communities
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation
from kiwipiepy import Kiwi

kiwi = Kiwi()

# 사용자 사전: 한 단어로 인식시킬 말
USER_WORDS = ["딥페이크", "인공지능", "생성형", "성착취물", "허위영상물",
              "합성물", "불법촬영", "디지털성범죄", "텔레그램"]
for w in USER_WORDS:
    kiwi.add_user_word(w, "NNP")

# 기본 불용어
DEFAULT_STOP = {"기자", "뉴스", "오늘", "이번", "관련", "지난", "통해", "위해", "대해"}


def load_data(file):
    """빅카인즈 엑셀을 읽고 분석용으로 정리한다."""
    df = pd.read_excel(file)
    if "분석제외 여부" in df.columns:          # 중복·예외 기사 빼기
        df = df[df["분석제외 여부"].isna()]
    df["텍스트"] = df["제목"].fillna("") + " " + df["본문"].fillna("")
    df["날짜"] = pd.to_datetime(df["일자"].astype(str), format="%Y%m%d")
    return df


def extract_nouns(text):
    """문장에서 두 글자 이상 명사만 뽑는다. (불용어는 나중에 뺀다)"""
    return [
        t.form for t in kiwi.tokenize(text)
        if t.tag in ("NNG", "NNP") and len(t.form) > 1
    ]


def word_freq(token_lists, stopwords, n=30):
    """불용어를 뺀 뒤 단어 빈도 상위 n개를 표로 돌려준다."""
    counter = Counter(
        w for tokens in token_lists for w in tokens if w not in stopwords
    )
    return pd.DataFrame(counter.most_common(n), columns=["단어", "빈도"])


def monthly_trend(df, words):
    """단어별로, 그 단어가 나온 기사 수와 비율을 월별로 센다."""
    month = df["날짜"].dt.to_period("M").astype(str)
    total = df.groupby(month).size()
    rows = []
    for w in words:
        has = df["토큰"].apply(lambda toks: w in toks)
        cnt = has.groupby(month).sum()
        for m in total.index:
            c = int(cnt.get(m, 0))
            rows.append({"월": m, "단어": w, "기사 수": c,
                         "비율(%)": round(c / total[m] * 100, 1)})
    return pd.DataFrame(rows)


def articles_with(df, word):
    """그 단어가 나온 기사 목록을 최신순으로 돌려준다."""
    mask = df["토큰"].apply(lambda toks: word in toks)
    cols = ["날짜", "언론사", "제목", "URL"]
    return df.loc[mask, cols].sort_values("날짜", ascending=False)


def cooccurrence(token_lists, stopwords, top_n=50, min_count=20):
    """상위 단어끼리 같은 기사에 함께 나온 횟수로 네트워크를 만든다."""
    doc_freq = Counter(
        w for tokens in token_lists for w in set(tokens) if w not in stopwords
    )
    top = {w for w, _ in doc_freq.most_common(top_n)}

    pairs = Counter()
    for tokens in token_lists:
        words = sorted(set(tokens) & top)
        pairs.update(combinations(words, 2))

    G = nx.Graph()
    for w in top:
        G.add_node(w, freq=doc_freq[w])
    for (a, b), c in pairs.items():
        if c >= min_count:
            G.add_edge(a, b, weight=c)
    G.remove_nodes_from(list(nx.isolates(G)))
    return G


def detect_groups(G):
    """서로 촘촘히 이어진 단어끼리 그룹(주제 덩어리)으로 묶는다."""
    groups = greedy_modularity_communities(G, weight="weight")
    return {w: i for i, g in enumerate(groups) for w in g}


def topic_model(token_lists, stopwords, k=5, n_words=10):
    """LDA로 기사들을 k개 토픽으로 나눈다.
    돌려주는 것: 토픽 요약표, 기사별 토픽 확률(기사 수 × k)"""
    docs = [" ".join(w for w in toks if w not in stopwords) for toks in token_lists]
    vec = CountVectorizer(max_features=2000, min_df=5)   # 5개 이상 기사에 나온 단어만
    X = vec.fit_transform(docs)
    lda = LatentDirichletAllocation(n_components=k, random_state=42)
    doc_topic = lda.fit_transform(X)

    vocab = vec.get_feature_names_out()
    main = doc_topic.argmax(axis=1)
    rows = []
    for i, comp in enumerate(lda.components_):
        top_words = [vocab[j] for j in comp.argsort()[-n_words:][::-1]]
        rows.append({"토픽": f"토픽 {i + 1}",
                     "주요 단어": ", ".join(top_words),
                     "기사 수": int((main == i).sum())})
    return pd.DataFrame(rows), doc_topic