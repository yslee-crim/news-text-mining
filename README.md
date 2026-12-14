# News Text Mining App

A Streamlit app for exploring Korean news coverage with text mining.
Built to analyze how Korean media reports on **deepfakes**, as part of my criminology research on AI-enabled crime.

![Word network](assets/network.png)

## What it does
| Tab | Description |
|---|---|
| **Word frequency** | Top nouns from titles and summaries (Korean morphological analysis with Kiwi, custom user dictionary) |
| **Monthly trends** | How often selected words appear each month, as article counts or share of articles |
| **Article search** | Articles containing a given word, with links to the original source |
| **Word network** | Co-occurrence network of top words, with automatic community detection |
| **Topic modeling** | LDA topics, monthly topic shares, and representative articles per topic |

Global filters: title-only filtering by keyword, custom stopwords.

## Example findings: deepfake coverage, Dec 2025 – Dec 2026
Using ~7,000 BigKinds articles mentioning "딥페이크":
- Coverage splits into **two distinct frames**: *election disinformation* and *youth deepfake sex crimes in schools*. Word frequency, the co-occurrence network, and LDA all point to the same split.
- The election frame was largely driven by **a single case** around a 2026 local election, with coverage peaking as the case developed. This shows how event-driven reporting can dominate a topic.
- About 80% of articles mention deepfakes only in passing (e.g., general AI policy news). **Title-based filtering** gives a much cleaner corpus for analysis.

![Word frequency](assets/word_freq.png)

| Monthly trends | Topic shares over time |
|---|---|
| ![Trends](assets/trend.png) | ![Topics](assets/topics.png) |

## Data
News data was downloaded from [BigKinds](https://www.bigkinds.or.kr) (Korea Press Foundation).
Raw data is **not included** in this repository due to copyright. Download an Excel file from BigKinds and upload it in the app.

**Limitations:** BigKinds exports provide only a 200-character summary of each article body. Multiple outlets covering the same event are counted separately.

## How to run
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Tech
Python · Streamlit · pandas · kiwipiepy · scikit-learn (LDA) · NetworkX · Plotly

## Author
Yoonseo Lee — MA student in Criminology, researching AI-enabled crime with computational methods.