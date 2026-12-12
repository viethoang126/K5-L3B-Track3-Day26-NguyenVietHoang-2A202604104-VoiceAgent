"""Retrieval bằng embedding, giữ nguyên interface ``KnowledgeBase.search``.

Vector của các mục tài liệu được cache ra file để không gọi API lại mỗi phiên. Vector câu
hỏi chỉ giữ trong bộ nhớ. Điểm là cosine similarity, nên ngưỡng "tìm thấy" khác hẳn
ngưỡng của tìm kiếm từ khoá (``KB_EMBED_MIN_SCORE`` thay cho ``KB_MIN_SCORE``).
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from pathlib import Path

from .config import PROJECT_ROOT, AgentConfig
from .knowledge import Entry, Hit, KnowledgeBase, parse_markdown

CACHE_PATH = PROJECT_ROOT / ".cache" / "embeddings.json"

Embedder = Callable[[Sequence[str]], list[list[float]]]


def openai_embedder(api_key: str, model: str) -> Embedder:
    from openai import OpenAI

    client = OpenAI(api_key=api_key, timeout=10)

    def embed(texts: Sequence[str]) -> list[list[float]]:
        response = client.embeddings.create(model=model, input=list(texts))
        return [item.embedding for item in response.data]

    return embed


def _unit(vector: Sequence[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


class EmbeddingKnowledgeBase(KnowledgeBase):
    def __init__(
        self,
        entries: list[Entry],
        embed: Embedder,
        model: str,
        cache_path: Path | None = None,
    ):
        super().__init__(entries)
        self._embed = embed
        self._queries: dict[str, list[float]] = {}
        self._vectors = self._load_vectors(model, cache_path)

    def _load_vectors(self, model: str, cache_path: Path | None) -> list[list[float]]:
        texts = [f"{e.question}\n{e.answer}" for e in self.entries]
        keys = [hashlib.sha256(f"{model}\n{t}".encode()).hexdigest() for t in texts]
        cache: dict[str, list[float]] = {}
        if cache_path and cache_path.is_file():
            try:
                cache = json.loads(cache_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                cache = {}  # cache hỏng thì tính lại
        missing = [(k, t) for k, t in zip(keys, texts, strict=True) if k not in cache]
        if missing:
            vectors = self._embed([t for _, t in missing])
            cache.update({k: v for (k, _), v in zip(missing, vectors, strict=True)})
            if cache_path:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(json.dumps({k: cache[k] for k in keys}), encoding="utf-8")
        return [_unit(cache[k]) for k in keys]

    def search(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list[Hit]:
        query = query.strip()
        if not query:
            return []
        if query not in self._queries:
            self._queries[query] = _unit(self._embed([query])[0])
        q = self._queries[query]
        hits = []
        for entry, vector in zip(self.entries, self._vectors, strict=True):
            score = sum(a * b for a, b in zip(q, vector, strict=True))
            if score >= min_score:
                hits.append(Hit(entry, score))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]


def build_knowledge_base(cfg: AgentConfig) -> KnowledgeBase:
    """Chọn kiểu tìm kiếm theo ``KB_RETRIEVER``."""
    if cfg.kb_retriever != "embedding":
        return KnowledgeBase.from_file(cfg.knowledge_path)
    entries = parse_markdown(Path(cfg.knowledge_path).read_text(encoding="utf-8"))
    return EmbeddingKnowledgeBase(
        entries,
        openai_embedder(cfg.api_key("openai"), cfg.kb_embed_model),
        cfg.kb_embed_model,
        CACHE_PATH,
    )
