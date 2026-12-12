"""Retrieval bằng embedding, dùng embedder giả nên chạy offline."""

from __future__ import annotations

from voice_agent.config import load_config
from voice_agent.embeddings import EmbeddingKnowledgeBase, build_knowledge_base
from voice_agent.knowledge import Entry, KnowledgeBase
from voice_agent.tools import make_knowledge_handler, search_knowledge

ENTRIES = [Entry("Buộc thôi học", "Quá cảnh báo."), Entry("Chuyển ngành", "Đủ năm nhất.")]


class FakeEmbedder:
    """Mỗi chiều ứng với một chủ đề; "đuổi học" đồng nghĩa với "thôi học"."""

    def __init__(self):
        self.calls = []

    def __call__(self, texts):
        self.calls.append(list(texts))
        return [
            [
                float("thôi học" in t.lower() or "đuổi" in t.lower()),
                float("ngành" in t.lower()),
                0.1,
            ]
            for t in texts
        ]


def test_finds_synonym_and_respects_min_score():
    kb = EmbeddingKnowledgeBase(ENTRIES, FakeEmbedder(), "fake")
    assert kb.search("bị đuổi", top_k=1)[0].entry.question == "Buộc thôi học"
    assert kb.search("giá vàng", min_score=0.5) == []
    assert kb.search("   ") == []


def test_document_vectors_are_cached(tmp_path):
    cache = tmp_path / "vectors.json"
    EmbeddingKnowledgeBase(ENTRIES, FakeEmbedder(), "fake", cache)
    second = FakeEmbedder()
    EmbeddingKnowledgeBase(ENTRIES, second, "fake", cache)
    assert second.calls == []


def test_corrupt_cache_is_rebuilt(tmp_path):
    cache = tmp_path / "vectors.json"
    cache.write_text("{hỏng", encoding="utf-8")
    embed = FakeEmbedder()
    EmbeddingKnowledgeBase(ENTRIES, embed, "fake", cache)
    assert len(embed.calls) == 1


def test_config_picks_threshold_per_retriever(base_env):
    keyword = load_config(base_env)
    assert (keyword.kb_retriever, keyword.kb_min_score) == ("keyword", 0.2)
    assert type(build_knowledge_base(keyword)) is KnowledgeBase
    embedding = load_config({**base_env, "KB_RETRIEVER": "embedding"})
    assert embedding.kb_min_score == 0.35
    assert "openai" in embedding.required_providers()


async def test_tool_reports_search_error_instead_of_crashing(base_env):
    cfg = load_config(base_env)
    kb = EmbeddingKnowledgeBase(ENTRIES, FakeEmbedder(), "fake")

    def boom(texts):
        raise TimeoutError

    kb._embed = boom
    captured = {}

    class Params:
        arguments = {"query": "câu mới"}

        @staticmethod
        async def result_callback(result):
            captured.update(result)

    await make_knowledge_handler(kb, cfg)(Params())
    assert captured == {"found": False, "reason": "search_error", "results": []}
    assert search_knowledge(kb, cfg, "")["found"] is False
