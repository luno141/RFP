import os
import hashlib
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

from app.kb.chunking import chunk_text

# Local persistent Chroma folder
CHROMA_DIR = os.getenv("CHROMA_DIR", "./chroma_store")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "rfp_kb")

_vectorizer: TfidfVectorizer | None = None

def get_chroma():
    return chromadb.PersistentClient(
        path=CHROMA_DIR,
        settings=Settings(anonymized_telemetry=False),
    )

def get_collection():
    return get_chroma().get_or_create_collection(name=COLLECTION_NAME)

def _hash_id(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:24]

def _fit_vectorizer(texts: List[str]) -> TfidfVectorizer:
    """
    MVP choice: fit vectorizer on the current ingestion batch.
    This avoids needing a big global corpus and keeps it fast.
    """
    global _vectorizer
    _vectorizer = TfidfVectorizer(max_features=4096, stop_words="english")
    _vectorizer.fit(texts)
    return _vectorizer

def _embed(texts: List[str]) -> List[List[float]]:
    global _vectorizer
    if _vectorizer is None:
        _fit_vectorizer(texts)

    X = _vectorizer.transform(texts).astype(np.float32)

    # L2 normalize rows so cosine-ish similarity works better
    norms = np.sqrt(X.multiply(X).sum(axis=1)).A1 + 1e-8
    X = X.multiply(1.0 / norms[:, None])

    return X.toarray().tolist()

def ingest_rfp_text(*, rfp_id: str, filename: str, text: str) -> Dict[str, Any]:
    chunks = chunk_text(text)
    if not chunks:
        return {"ok": False, "error": "No text to ingest", "chunks_added": 0}

    # Fit on this document’s chunks (simple + fast)
    _fit_vectorizer(chunks)
    embeddings = _embed(chunks)

    col = get_collection()

    ids = []
    metadatas = []
    for i, c in enumerate(chunks):
        cid = _hash_id(f"{rfp_id}:{i}:{c[:80]}")
        ids.append(cid)
        metadatas.append({
            "rfp_id": rfp_id,
            "filename": filename,
            "chunk_index": i,
        })

    col.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    return {"ok": True, "chunks_added": len(chunks), "rfp_id": rfp_id}

def search_kb(query: str, top_k: int = 5, rfp_id: str | None = None) -> List[Dict[str, Any]]:
    global _vectorizer
    if _vectorizer is None:
        # If server restarted and no doc ingested yet, fit on query to avoid crash
        _fit_vectorizer([query])

    q_emb = _embed([query])

    col = get_collection()
    where = {"rfp_id": rfp_id} if rfp_id else None

    res = col.query(
        query_embeddings=q_emb,
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    out = []
    # Chroma returns lists-of-lists
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]

    for i in range(len(docs)):
        out.append({
            "text": docs[i],
            "metadata": metas[i],
            "distance": dists[i],
        })
    return out
