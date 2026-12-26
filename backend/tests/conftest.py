import copy
import re
from typing import Any, Dict, List, Optional

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient
from pymongo.errors import DuplicateKeyError

from app.core.config import get_settings
from app.core.database import get_db
from app.main import create_app


@pytest.fixture(autouse=True)
def force_mock_providers(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TEXT_PROVIDER", "mock")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "mock")
    monkeypatch.setenv("IMAGE_PROVIDER", "mock")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


class _InsertOneResult:
    def __init__(self, inserted_id: ObjectId) -> None:
        self.inserted_id = inserted_id


class _DeleteResult:
    def __init__(self, deleted_count: int) -> None:
        self.deleted_count = deleted_count


class _InMemoryCursor:
    def __init__(self, docs: List[dict]) -> None:
        self._docs = docs

    def sort(self, key: str, direction: int) -> "_InMemoryCursor":
        self._docs.sort(key=lambda d: d.get(key), reverse=(direction < 0))
        return self

    def limit(self, n: int) -> "_InMemoryCursor":
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: Optional[int] = None) -> List[dict]:
        if length is not None:
            return [copy.deepcopy(d) for d in self._docs[:length]]
        return [copy.deepcopy(d) for d in self._docs]


class _InMemoryCollection:
    def __init__(self, unique_fields: Optional[List[str]] = None) -> None:
        self._docs: List[dict] = []
        self._unique_fields = unique_fields or []

    def _matches(self, doc: dict, query: Dict[str, Any]) -> bool:
        for k, v in query.items():
            if k == "$or":
                if not any(self._matches(doc, clause) for clause in v):
                    return False
                continue
            if k == "$and":
                if not all(self._matches(doc, clause) for clause in v):
                    return False
                continue
            val = doc.get(k)
            if isinstance(v, dict):
                if "$regex" in v:
                    flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                    if not re.search(v["$regex"], str(val or ""), flags):
                        return False
                elif "$in" in v:
                    if val not in v["$in"]:
                        return False
            elif val != v:
                return False
        return True

    async def create_index(self, *args: Any, **kwargs: Any) -> str:
        return "ok"

    async def find_one(self, query: Dict[str, Any]) -> Optional[dict]:
        for d in self._docs:
            if self._matches(d, query):
                return copy.deepcopy(d)
        return None

    async def count_documents(self, query: Dict[str, Any]) -> int:
        return sum(1 for d in self._docs if self._matches(d, query))

    def find(self, query: Dict[str, Any]) -> _InMemoryCursor:
        matched = [copy.deepcopy(d) for d in self._docs if self._matches(d, query)]
        return _InMemoryCursor(matched)

    async def insert_one(self, doc: dict) -> _InsertOneResult:
        item = copy.deepcopy(doc)
        item.setdefault("_id", ObjectId())
        for uf in self._unique_fields:
            for existing in self._docs:
                if existing.get(uf) == item.get(uf):
                    raise DuplicateKeyError(f"Duplicate {uf}")
        self._docs.append(item)
        return _InsertOneResult(item["_id"])

    async def update_one(self, query: Dict[str, Any], update: Dict[str, Any]) -> None:
        for d in self._docs:
            if self._matches(d, query):
                if "$set" in update:
                    d.update(copy.deepcopy(update["$set"]))
                return

    async def delete_one(self, query: Dict[str, Any]) -> _DeleteResult:
        for idx, d in enumerate(self._docs):
            if self._matches(d, query):
                self._docs.pop(idx)
                return _DeleteResult(1)
        return _DeleteResult(0)

    async def delete_many(self, query: Dict[str, Any]) -> _DeleteResult:
        before = len(self._docs)
        self._docs = [d for d in self._docs if not self._matches(d, query)]
        return _DeleteResult(before - len(self._docs))


class InMemoryAsyncDB:
    def __init__(self) -> None:
        self._cols: Dict[str, _InMemoryCollection] = {
            "users": _InMemoryCollection(unique_fields=["email"]),
            "knowledge_chunks": _InMemoryCollection(unique_fields=["faiss_id"]),
        }

    def __getitem__(self, name: str) -> _InMemoryCollection:
        if name not in self._cols:
            self._cols[name] = _InMemoryCollection()
        return self._cols[name]


@pytest.fixture
def fake_db() -> InMemoryAsyncDB:
    return InMemoryAsyncDB()


@pytest.fixture
async def client(fake_db: InMemoryAsyncDB):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()
