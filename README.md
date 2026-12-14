# News Text Mining App

A Streamlit app for exploring Korean news coverage with text mining.
Built to analyze how Korean media reports on **deepfakes**, as part of my criminology research on AI-enabled crime.

## Features
- **Word frequency**: top nouns from news titles and summaries (Korean morphological analysis with Kiwi)
- **Monthly trends**: compare how often selected words appear over time (count or share of articles)
- **Article search**: list articles containing a given word, with links to the original source
- **Filters**: title-only filtering, custom stopwords, user dictionary for compound terms

## Data
News data was downloaded from [BigKinds](https://www.bigkinds.or.kr) (Korea Press Foundation).
Raw data is **not included** in this repository due to copyright. Download an Excel file from BigKinds and upload it in the app.

## How to run
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Tech
Python, Streamlit, pandas, kiwipiepy, Plotly