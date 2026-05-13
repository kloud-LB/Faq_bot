import json
import logging
from typing import List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import FAQ

logger = logging.getLogger(__name__)

_embedding_model: Optional[SentenceTransformer] = None
_chroma_client: Optional[chromadb.PersistentClient] = None
_collection: Optional[chromadb.Collection] = None


def _get_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        settings = get_settings()
        logger.info("Loading embedding model: %s", settings.embedding_model)
        _embedding_model = SentenceTransformer(settings.embedding_model)
    return _embedding_model


def _get_collection() -> chromadb.Collection:
    global _chroma_client, _collection
    if _chroma_client is None:
        settings = get_settings()
        _chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _collection = _chroma_client.get_or_create_collection("faq_questions")
    return _collection


def embed_text(text: str) -> list[float]:
    model = _get_model()
    return model.encode(text, normalize_embeddings=True).tolist()


def add_faq_to_index(faq: FAQ):
    """Index all question variants of a published FAQ."""
    col = _get_collection()
    variants = faq.get_variants()
    if not variants:
        return
    for variant in variants:
        emb = embed_text(variant)
        col.upsert(
            ids=[f"faq_{faq.id}_{hash(variant) & 0x7FFFFFFF}"],
            embeddings=[emb],
            metadatas=[{
                "faq_id": faq.id,
                "question": variant,
                "category_id": faq.category_id,
            }],
        )


def remove_faq_from_index(faq: FAQ):
    col = _get_collection()
    variants = faq.get_variants()
    ids_to_delete = [
        f"faq_{faq.id}_{hash(v) & 0x7FFFFFFF}"
        for v in variants
    ]
    try:
        col.delete(ids=ids_to_delete)
    except Exception:
        pass


def update_faq_index(faq: FAQ):
    col = _get_collection()
    # Remove old entries for this FAQ
    try:
        existing = col.get(where={"faq_id": faq.id})
        if existing and existing["ids"]:
            col.delete(ids=existing["ids"])
    except Exception:
        pass
    if faq.status == "published":
        add_faq_to_index(faq)


class SearchResult:
    def __init__(self, faq_id: int, question: str, answer: str, score: float):
        self.faq_id = faq_id
        self.question = question
        self.answer = answer
        self.score = score


def search_faqs(
    db: Session,
    query: str,
    category_id: int,
    top_n: int | None = None,
) -> List[SearchResult]:
    """
    Search FAQ by embedding similarity within a category.
    Returns list of SearchResult sorted by descending score.
    """
    settings = get_settings()
    if top_n is None:
        top_n = settings.retrieval_top_n

    col = _get_collection()
    model = _get_model()
    query_emb = model.encode(query, normalize_embeddings=True).tolist()

    results = col.query(
        query_embeddings=[query_emb],
        n_results=top_n * 2,
        where={"category_id": category_id},
    )

    if not results or not results["ids"] or not results["ids"][0]:
        return []

    distances = results.get("distances", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    out = []
    for dist, meta in zip(distances, metadatas):
        faq_id = meta["faq_id"]
        score = 1.0 - (dist / 2.0)
        if score < settings.retrieval_threshold:
            continue
        faq = db.query(FAQ).filter(FAQ.id == faq_id, FAQ.status == "published").first()
        if faq:
            out.append(SearchResult(
                faq_id=faq.id,
                question=meta.get("question", ""),
                answer=faq.answer_rich_text,
                score=score,
            ))
        if len(out) >= top_n:
            break

    return out


def sync_all_faqs_to_index(db: Session):
    """Rebuild the entire vector index from published FAQs."""
    col = _get_collection()
    # Clear and rebuild
    try:
        all_ids = col.get()
        if all_ids and all_ids["ids"]:
            col.delete(ids=all_ids["ids"])
    except Exception:
        pass

    faqs = db.query(FAQ).filter(FAQ.status == "published").all()
    for faq in faqs:
        add_faq_to_index(faq)
    logger.info("Synced %d FAQs to vector index", len(faqs))
