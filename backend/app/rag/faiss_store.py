from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import faiss
import numpy as np
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import FAISS_DIR
from app.providers.base import EmbeddingProvider


class FaissKnowledgeStore:
    """FAISS IndexIDMap2(IndexFlatIP) backed by MongoDB `knowledge_chunks`."""

    def __init__(self, index_path: Optional[Path] = None) -> None:
        self.index_path = index_path or (FAISS_DIR / "atelier.index")
        self._index: Optional[faiss.IndexIDMap2] = None
        self._dim: Optional[int] = None

    def _ensure_index(self, dim: int) -> faiss.IndexIDMap2:
        if self._index is not None and self._dim == dim:
            return self._index
        if self.index_path.exists():
            loaded = faiss.read_index(str(self.index_path))
            if loaded.d == dim:
                self._index = loaded
                self._dim = dim
                return self._index
        base = faiss.IndexFlatIP(dim)
        self._index = faiss.IndexIDMap2(base)
        self._dim = dim
        return self._index

    @staticmethod
    def _normalize(vectors: List[List[float]]) -> np.ndarray:
        arr = np.array(vectors, dtype="float32")
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        faiss.normalize_L2(arr)
        return arr

    def persist(self) -> None:
        if self._index is not None:
            self.index_path.parent.mkdir(parents=True, exist_ok=True)
            faiss.write_index(self._index, str(self.index_path))

    async def rebuild_from_db(self, db: AsyncDatabase, embedder: EmbeddingProvider) -> int:
        docs = await db["knowledge_chunks"].find({}).to_list(length=5000)
        base = faiss.IndexFlatIP(embedder.dimension)
        self._index = faiss.IndexIDMap2(base)
        self._dim = embedder.dimension

        if not docs:
            self.persist()
            return 0

        texts = [f"{d['title']}\n{d['content']}" for d in docs]
        vecs = await embedder.embed_texts(texts)
        arr = self._normalize(vecs)
        ids = np.array([int(d["faiss_id"]) for d in docs], dtype="int64")
        self._index.add_with_ids(arr, ids)
        self.persist()
        return len(docs)

    async def add_chunk(
        self,
        db: AsyncDatabase,
        embedder: EmbeddingProvider,
        *,
        user_id: Optional[ObjectId],
        scope: str,
        source_type: str,
        title: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> int:
        last = await db["knowledge_chunks"].find({}).sort("faiss_id", -1).limit(1).to_list(length=1)
        next_id = (int(last[0]["faiss_id"]) + 1) if last else 1

        doc = {
            "faiss_id": next_id,
            "user_id": user_id,
            "scope": scope,
            "source_type": source_type,
            "title": title,
            "content": content,
            "metadata": metadata or {},
            "created_at": datetime.now(timezone.utc),
        }
        await db["knowledge_chunks"].insert_one(doc)

        vecs = await embedder.embed_texts([f"{title}\n{content}"])
        idx = self._ensure_index(embedder.dimension)
        arr = self._normalize(vecs)
        idx.add_with_ids(arr, np.array([next_id], dtype="int64"))
        self.persist()
        return next_id

    async def delete_chunk(self, db: AsyncDatabase, faiss_id: int, user_id: Optional[ObjectId]) -> bool:
        query = {"faiss_id": faiss_id, "user_id": user_id}
        res = await db["knowledge_chunks"].delete_one(query)
        if res.deleted_count == 0:
            return False
        if self._index is not None:
            self._index.remove_ids(np.array([faiss_id], dtype="int64"))
            self.persist()
        return True

    async def retrieve(
        self,
        db: AsyncDatabase,
        embedder: EmbeddingProvider,
        query_text: str,
        user_id: Optional[ObjectId],
        top_k: int = 4,
    ) -> List[dict]:
        idx = self._ensure_index(embedder.dimension)
        if idx.ntotal == 0:
            await self.rebuild_from_db(db, embedder)
            idx = self._ensure_index(embedder.dimension)
        if idx.ntotal == 0:
            return []

        vecs = await embedder.embed_texts([query_text])
        q_arr = self._normalize(vecs)
        fetch_k = min(max(top_k * 5, 20), int(idx.ntotal))
        scores, id_matrix = idx.search(q_arr, fetch_k)

        candidate_ids = [int(fid) for fid in id_matrix[0] if int(fid) >= 0]
        if not candidate_ids:
            return []

        allowed_filter = {
            "faiss_id": {"$in": candidate_ids},
            "$or": [{"scope": "seed", "user_id": None}]
            + ([{"user_id": user_id}] if user_id is not None else []),
        }
        docs = await db["knowledge_chunks"].find(allowed_filter).to_list(length=len(candidate_ids))
        by_id = {int(d["faiss_id"]): d for d in docs}

        results: List[dict] = []
        for score, fid in zip(scores[0], id_matrix[0]):
            fid_int = int(fid)
            if fid_int in by_id:
                chunk = by_id[fid_int]
                # Strict double-check on user isolation
                if chunk["scope"] == "seed" and chunk["user_id"] is None:
                    pass
                elif user_id is not None and chunk["user_id"] == user_id:
                    pass
                else:
                    continue
                results.append(
                    {
                        "faiss_id": fid_int,
                        "title": chunk["title"],
                        "content": chunk["content"],
                        "source_type": chunk["source_type"],
                        "score": float(score),
                    }
                )
                if len(results) >= top_k:
                    break
        return results
