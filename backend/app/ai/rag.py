"""Document chunking and TF-IDF retrieval for RAG over ingested company data.

Chunks source documents into overlapping segments and provides search
functionality using TF-IDF vectors + cosine similarity (scikit-learn).
"""

import logging

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models.financials import SourceDocument
from app.models.reports import DocumentChunk

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1500
CHUNK_OVERLAP = 300


def _split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping chunks, breaking at sentence boundaries."""
    if not text or len(text) <= chunk_size:
        return [text] if text else []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        if end < len(text):
            search_start = max(end - 200, start)
            last_period = text.rfind(".", search_start, end)
            last_newline = text.rfind("\n", search_start, end)
            break_point = max(last_period, last_newline)
            if break_point > start:
                end = break_point + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap
        if start >= len(text):
            break

    return chunks


def chunk_and_index(ticker: str, db: Session) -> dict:
    """Chunk all source documents for a company and store in document_chunks table."""
    docs = db.query(SourceDocument).filter(
        SourceDocument.company_ticker == ticker
    ).all()

    if not docs:
        return {"chunks_created": 0, "warning": "No source documents found"}

    db.query(DocumentChunk).filter(DocumentChunk.company_ticker == ticker).delete()

    total_chunks = 0
    for doc in docs:
        if not doc.raw_text:
            continue

        chunks = _split_text(doc.raw_text)
        for i, chunk_text in enumerate(chunks):
            chunk = DocumentChunk(
                company_ticker=ticker,
                source_doc_id=doc.id,
                chunk_text=chunk_text,
                chunk_index=i,
                doc_type=doc.doc_type,
                source_url=doc.source_url,
            )
            db.add(chunk)
            total_chunks += 1

    db.commit()
    logger.info(f"Created {total_chunks} chunks from {len(docs)} documents for {ticker}")

    return {
        "chunks_created": total_chunks,
        "source_documents": len(docs),
    }


def search_chunks(query: str, ticker: str, db: Session, top_k: int = 5) -> list[dict]:
    """Search document chunks using TF-IDF + cosine similarity."""
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.company_ticker == ticker
    ).all()

    if not chunks:
        return []

    texts = [c.chunk_text for c in chunks]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=5000,
        ngram_range=(1, 2),
    )

    tfidf_matrix = vectorizer.fit_transform(texts + [query])
    query_vector = tfidf_matrix[-1]
    doc_vectors = tfidf_matrix[:-1]

    similarities = cosine_similarity(query_vector, doc_vectors).flatten()

    top_indices = similarities.argsort()[::-1][:top_k]

    results = []
    for idx in top_indices:
        if similarities[idx] < 0.01:
            continue
        chunk = chunks[idx]
        results.append({
            "text": chunk.chunk_text,
            "score": round(float(similarities[idx]), 4),
            "doc_type": chunk.doc_type,
            "source_url": chunk.source_url,
            "chunk_index": chunk.chunk_index,
        })

    return results
