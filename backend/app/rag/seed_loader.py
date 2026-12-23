from pymongo.asynchronous.database import AsyncDatabase

from app.providers.base import EmbeddingProvider
from app.rag.faiss_store import FaissKnowledgeStore

SEED_KNOWLEDGE = [
    {
        "title": "AIDA & PAS Copywriting Framework",
        "source_type": "framework",
        "content": (
            "Use Attention-Interest-Desire-Action for launch awareness, and Problem-Agitation-Solution "
            "for direct-response ads. Keep headlines concrete, benefit-led, and free of unverified superlatives."
        ),
    },
    {
        "title": "Instagram & Facebook Creative Guidelines",
        "source_type": "platform_guide",
        "content": (
            "Instagram captions perform best when the first 125 characters carry the hook. "
            "Use 3 to 5 relevant hashtags and pair 4:5 portrait visuals with clear single-action CTAs."
        ),
    },
    {
        "title": "LinkedIn & X B2B Messaging",
        "source_type": "platform_guide",
        "content": (
            "LinkedIn rewards clear problem framing, craft/process transparency, and concise takeaways. "
            "X posts should stay under 240 characters with one focused link or question."
        ),
    },
    {
        "title": "WhatsApp & Email Direct Conversion",
        "source_type": "platform_guide",
        "content": (
            "WhatsApp business messages should be conversational, under 60 words, and invite a reply. "
            "Email subject lines under 50 characters improve mobile open rates."
        ),
    },
]


async def ensure_seed_knowledge(
    db: AsyncDatabase,
    store: FaissKnowledgeStore,
    embedder: EmbeddingProvider,
) -> None:
    count = await db["knowledge_chunks"].count_documents({"scope": "seed"})
    if count > 0:
        return
    for item in SEED_KNOWLEDGE:
        await store.add_chunk(
            db,
            embedder,
            user_id=None,
            scope="seed",
            source_type=item["source_type"],
            title=item["title"],
            content=item["content"],
        )
