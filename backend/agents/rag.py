import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import faiss
import numpy as np
from django.conf import settings
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load and cache the Hugging Face Sentence Transformer model."""
    from sentence_transformers import SentenceTransformer

    model_name = settings.EMBEDDING_MODEL
    logger.info("Loading embedding model: %s", model_name)
    return SentenceTransformer(model_name)


class ResearchVectorStore:
    """FAISS-backed vector store scoped per research project for grounded RAG retrieval."""

    def __init__(self, research_id: str, embedding_fn=None):
        self.research_id = str(research_id)
        self.base_dir = Path(settings.FAISS_INDEX_DIR) / self.research_id
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.base_dir / "index.faiss"
        self.meta_path = self.base_dir / "chunks.json"
        self.embedding_fn = embedding_fn
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=900,
            chunk_overlap=150,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def _embed(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 384), dtype="float32")
        if self.embedding_fn is not None:
            vectors = self.embedding_fn(texts)
        else:
            model = get_embedding_model()
            vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        arr = np.asarray(vectors, dtype="float32")
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        faiss.normalize_L2(arr)
        return arr

    def index_documents(self, documents: List[Dict[str, Any]]) -> int:
        """Chunk documents, generate embeddings, and store them in FAISS."""
        chunks: List[Dict[str, Any]] = []
        existing_texts = set()

        if self.meta_path.exists():
            try:
                chunks = json.loads(self.meta_path.read_text(encoding="utf-8"))
                existing_texts = {c.get("text", "") for c in chunks}
            except Exception:
                chunks = []

        new_chunks: List[Dict[str, Any]] = []
        for doc in documents:
            content = (doc.get("content") or "").strip()
            if not content:
                continue
            pieces = self.splitter.split_text(content)
            for idx, piece in enumerate(pieces):
                if piece in existing_texts:
                    continue
                existing_texts.add(piece)
                new_chunks.append(
                    {
                        "text": piece,
                        "url": doc.get("url", ""),
                        "title": doc.get("title", ""),
                        "source_type": doc.get("source_type", "web"),
                        "publication_date": doc.get("publication_date", ""),
                        "chunk_index": idx,
                    }
                )

        all_chunks = chunks + new_chunks
        if not all_chunks:
            return 0

        vectors = self._embed([c["text"] for c in all_chunks])
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors)

        faiss.write_index(index, str(self.index_path))
        self.meta_path.write_text(json.dumps(all_chunks, ensure_ascii=False), encoding="utf-8")
        logger.info("Indexed %d chunks in FAISS for research %s", len(all_chunks), self.research_id)
        return len(all_chunks)

    def search(self, query: str, top_k: int = 6) -> List[Dict[str, Any]]:
        """Retrieve the most relevant chunks from FAISS for a query."""
        if not self.index_path.exists() or not self.meta_path.exists():
            return []

        index = faiss.read_index(str(self.index_path))
        chunks = json.loads(self.meta_path.read_text(encoding="utf-8"))
        if not chunks or index.ntotal == 0:
            return []

        query_vec = self._embed([query])
        k = min(top_k, len(chunks))
        scores, indices = index.search(query_vec, k)

        results: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(chunks):
                continue
            chunk = dict(chunks[idx])
            chunk["similarity_score"] = round(float(score), 4)
            results.append(chunk)
        return results
