import base64
from collections import Counter
import math
import os
import re
import pandas as pd
from pypdf import PdfReader
import requests
import streamlit as st

st.set_page_config(page_title="Guideline PDF Keyword Discovery", page_icon="📚", layout="wide")
st.title("📚 Multi-Guideline PDF Keyword Discovery & Recalculator")
st.caption("Upload official guidelines (NCDC, SAPCCHH, NDMA, WHO) — recalculates term relevance across all uploaded PDFs")

STOPWORDS = {
    "the", "and", "for", "that", "with", "from", "this", "are", "was", "were", "will", "have",
    "has", "had", "not", "but", "what", "all", "when", "can", "said", "there", "use", "each",
    "which", "their", "other", "about", "out", "many", "then", "them", "these", "some", "would",
    "into", "more", "could", "such", "also", "should", "may", "during", "within", "between",
    "under", "over", "after", "before", "through", "page", "section", "table", "figure", "annexure",
    "government", "department", "state", "district", "india", "national", "ministry", "health"
}

CORPUS_FILE = "data/guideline_term_index.csv"
MASTER_KW_FILE = "data/custom_keywords.csv"

def extract_pdf_terms(uploaded_file) -> pd.DataFrame:
    reader = PdfReader(uploaded_file)
    page_texts = [re.sub(r"\s+", " ", (p.extract_text() or "").lower()) for p in reader.pages]
    page_texts = [t for t in page_texts if len(t.strip()) > 30]
    num_pages = max(1, len(page_texts))

    doc_freq, total_tf = Counter(), Counter()
    for txt in page_texts:
        words = [w for w in re.findall(r"\b[a-z][a-z0-9\-°]{2,22}\b", txt) if w not in STOPWORDS]
        bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words) - 1) if words[i] not in STOPWORDS and words[i+1] not in STOPWORDS]
        terms = words + bigrams
        total_tf.update(terms)
        doc_freq.update(set(terms))

    rows = []
    for term, tf in total_tf.items():
        if num_pages > 3 and (doc_freq[term] / num_pages) > 0.75:
            continue
        idf = math.log((num_pages + 1) / (doc_freq[term] + 1)) + 1.0
        boost = 1.6 if " " in term else 1.0
        rows.append({
            "Source PDF": uploaded_file.name,
            "Keyword": term,
            "Raw Count": tf,
            "Doc Score": round((1 + math.log(tf)) * idf * boost, 2)
        })
    return pd.DataFrame(rows).sort_values(by="Doc Score", ascending=False).head(80).reset_index(drop=True)

def recalculate_guideline_master(new_doc_df: pd.DataFrame) -> pd.DataFrame:
    """Appends the new PDF's terms and recalculates cross-guideline relevance across all uploaded PDFs."""
    os.makedirs("data", exist_ok=True)
    if os.path.exists(CORPUS_FILE) and os.path.getsize(CORPUS_FILE) > 0:
        old_df = pd.read_csv(CORPUS_FILE)
        old_df = old_df[old_df["Source PDF"] != new_doc_df["Source PDF"].iloc[0]]
        corpus_df = pd.concat([old_df, new_doc_df], ignore_index=True)
    else:
        corpus_df = new_doc_df.copy()

    corpus_df.to_csv(CORPUS_FILE, index=False)
    total_pdfs = max(1, corpus_df["Source PDF"].nunique())

    agg = corpus_df.groupby("Keyword").agg(
        Guidelines_Found=("Source PDF", "nunique"),
        Total_Occurrences=("Raw Count", "sum"),
        Avg_Doc_Score=("Doc Score", "mean")
    ).reset_index()

    agg["Consensus_Pct"] = ((agg["Guidelines_Found"] / total_pdfs) * 100).round(1)
    agg["Master_Relevance_Score"] = (agg["Avg_Doc_Score"] * (1 + 0.35 * (agg["Guidelines_Found"] - 1))).round(2)
    agg["Category"] = "TN IMD Heatwave Alerts & Urban Heat"
    agg["Core Anchor"] = agg["Keyword"].str.contains(" ") & (agg["Master_Relevance_Score"] >= 3.2)
    agg = agg.sort_values(by=["Master_Relevance_Score", "Guidelines_Found"], ascending=False).reset_index(drop=True)
    agg.to_csv(MASTER_KW_FILE, index=False)
    return agg

def _push_csv_github(local_path: str, msg: str) -> None:
    token, repo = st.secrets.get("GITHUB_TOKEN", ""), st.secrets.get("GITHUB_REPO", "")
    if not token or not repo or not os.path.exists(local_path):
        return
    api_base = "".join(["https://", "api.github.", "com/repos/"])
    url = f"{api_base}{repo.strip()}/contents/{local_path}"
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/vnd.github+json"}
    r_get = requests.get(url, headers=headers, timeout=10)
    sha = r_get.json().get("sha") if r_get.status_code == 200 else None
    with open(local_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    payload = {"message": msg, "content": b64, "branch": "main"}
    if sha:
        payload["sha"] = sha
    requests.put(url, headers=headers, json=payload, timeout=12)

uploaded_pdfs = st.file_uploader("Upload One or More Guideline PDFs", type=["pdf"], accept_multiple_files=True)
if uploaded_pdfs:
    master_df = pd.DataFrame()
    for pdf in uploaded_pdfs:
        doc_terms = extract_pdf_terms(pdf)
        if not doc_terms.empty:
            master_df = recalculate_guideline_master(doc_terms)

    if not master_df.empty:
        _push_csv_github(CORPUS_FILE, "chore(guidelines): update guideline term index")
        _push_csv_github(MASTER_KW_FILE, "chore(guidelines): recalculate master keywords CSV")
        st.success(f"Recalculated across **{master_df['Guidelines_Found'].max()} guideline PDF(s)** — **{len(master_df):,}** ranked terms saved to `{MASTER_KW_FILE}`!")
        st.dataframe(master_df, use_container_width=True, hide_index=True)
        st.download_button("📥 Download Master Guideline Keywords (CSV)", master_df.to_csv(index=False).encode("utf-8"), "master_guideline_keywords.csv", "text/csv", type="primary")
