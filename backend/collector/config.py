import os

class Config:
    RIOT_API_KEY = os.getenv("RIOT_API_KEY", "RGAPI-d23289f8-167f-46d9-a091-bfe3a90fdc86")
    # Flex Queue ID is 440
    QUEUE_ID = 440
    REGION = "kr" # Defaulting to KR as per "League of Legends" (Korean context implied)
    ROUTING_VALUE = "asia" # for match-v5
    PLATFORM_ROUTING_VALUE = "kr" # for summoner-v4
    
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    RAG_CONTEXT_ROOT = os.getenv(
        "RAG_CONTEXT_ROOT",
        "/Users/admin/01_Workspace/03_mac_platform/08_lol-teamforge-ai/Context",
    )
    QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
    RAG_QDRANT_COLLECTION = os.getenv("RAG_QDRANT_COLLECTION", "lol_spectate_rag_v1")
    RAG_EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "text-embedding-3-small")
    RAG_TAG_MODEL = os.getenv("RAG_TAG_MODEL", "gpt-4o-mini")
    RAG_GEN_MODEL = os.getenv("RAG_GEN_MODEL", "gpt-4o-mini")
    RAG_CONFIDENCE_THRESHOLD = float(os.getenv("RAG_CONFIDENCE_THRESHOLD", "0.62"))

    # Update key at runtime
    @classmethod
    def update_api_key(cls, new_key):
        cls.RIOT_API_KEY = new_key

    @classmethod
    def update_openai_key(cls, new_key):
        cls.OPENAI_API_KEY = new_key
