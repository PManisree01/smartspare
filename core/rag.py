
from pathlib import Path
from datetime import date
import pandas as pd
import re

BASE_DIR = Path(__file__).resolve().parent.parent
RAG_FILE = BASE_DIR / "rag" / "rag_document_chunks.csv"


def load_rag_data():
    """Load and validate policy document chunks."""

    df = pd.read_csv(RAG_FILE)

    required_columns = [
        "chunk_id",
        "source_file",
        "category",
        "effective_from",
        "effective_to",
        "heading",
        "text",
        "search_text"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(f"Missing RAG columns: {missing}")

    df["effective_from"] = pd.to_datetime(
        df["effective_from"], errors="coerce"
    )

    df["effective_to"] = pd.to_datetime(
        df["effective_to"], errors="coerce"
    )

    return df


def normalize_text(value):
    """Normalize text for keyword matching."""

    if pd.isna(value):
        return ""

    return re.sub(
        r"[^a-z0-9]+", " ", str(value).lower()
    ).strip()


def retrieve_policy_chunks(query, request_date=None, limit=5):
    """
    Retrieve relevant policy chunks applicable on request_date.
    Uses lexical keyword overlap, not an LLM.
    """

    if not query or not query.strip():
        return []

    if request_date is None:
        request_date = date.today()

    request_date = pd.Timestamp(request_date)

    df = load_rag_data()

    # Keep only policies effective on the requested date.
    df = df[
        (df["effective_from"].notna()) &
        (df["effective_from"] <= request_date) &
        (
            df["effective_to"].isna() |
            (df["effective_to"] >= request_date)
        )
    ].copy()

    query_words = set(normalize_text(query).split())

    if not query_words:
        return []

    results = []

    for _, row in df.iterrows():

        searchable_text = normalize_text(
            str(row["search_text"]) + " " +
            str(row["heading"]) + " " +
            str(row["text"])
        )

        document_words = set(searchable_text.split())

        matched_words = query_words.intersection(document_words)

        if not matched_words:
            continue

        score = len(matched_words) / len(query_words)

        results.append({
            "chunk_id": row["chunk_id"],
            "source_file": row["source_file"],
            "category": row["category"],
            "heading": row["heading"],
            "text": row["text"],
            "effective_from": (
                row["effective_from"].strftime("%Y-%m-%d")
            ),
            "effective_to": (
                row["effective_to"].strftime("%Y-%m-%d")
                if pd.notna(row["effective_to"])
                else None
            ),
            "matched_keywords": sorted(matched_words),
            "relevance_score": round(score, 3)
        })

    results.sort(
        key=lambda item: item["relevance_score"],
        reverse=True
    )

    return results[:limit]


def get_policy_sources(query, request_date=None, limit=5):
    """Return retrieved policy chunks with their source references."""

    return retrieve_policy_chunks(
        query=query,
        request_date=request_date,
        limit=limit
    )
