import hashlib
import os
import re
from typing import Optional
from urllib.parse import parse_qs, urlparse

from backend.collector.config import Config

SOURCE_TYPE_TEXT = "text"
SOURCE_TYPE_YOUTUBE = "youtube"

DOC_STATUS_PENDING = "PENDING"
DOC_STATUS_ACTIVE = "ACTIVE"
DOC_STATUS_SOFT_DELETED = "SOFT_DELETED"

JOB_STATUS_QUEUED = "QUEUED"
JOB_STATUS_RUNNING = "RUNNING"
JOB_STATUS_DONE = "DONE"
JOB_STATUS_FAILED = "FAILED"

TOPIC_TAGS = [
    "general",
    "lane_fundamentals",
    "champion_matchup",
    "macro_objective",
    "vision",
    "item_rune",
    "teamfight",
    "shotcall",
]

LANE_TAGS = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", "ALL"]

DEFAULT_CONTEXT_ROOT = "/Users/admin/01_Workspace/03_mac_platform/08_lol-teamforge-ai/Context"
DEFAULT_COLLECTION = "lol_spectate_rag_v1"
DEFAULT_QDRANT_URL = "http://localhost:6333"
DEFAULT_EMBED_MODEL = "text-embedding-3-small"
DEFAULT_TAG_MODEL = "gpt-4o-mini"
DEFAULT_GEN_MODEL = "gpt-4o-mini"


def get_openai_api_key() -> str:
    return (Config.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")).strip()


def get_rag_context_root() -> str:
    return os.getenv("RAG_CONTEXT_ROOT", DEFAULT_CONTEXT_ROOT)


def get_qdrant_url() -> str:
    return os.getenv("QDRANT_URL", DEFAULT_QDRANT_URL)


def get_qdrant_collection() -> str:
    return os.getenv("RAG_QDRANT_COLLECTION", DEFAULT_COLLECTION)


def get_embed_model() -> str:
    return os.getenv("RAG_EMBED_MODEL", DEFAULT_EMBED_MODEL)


def get_tag_model() -> str:
    return os.getenv("RAG_TAG_MODEL", DEFAULT_TAG_MODEL)


def get_gen_model() -> str:
    return os.getenv("RAG_GEN_MODEL", DEFAULT_GEN_MODEL)


def get_confidence_threshold() -> float:
    raw = os.getenv("RAG_CONFIDENCE_THRESHOLD", "0.62")
    try:
        value = float(raw)
    except Exception:
        value = 0.62
    return min(1.0, max(0.0, value))


def normalize_language(value: Optional[str]) -> str:
    normalized = (value or "ko").strip().lower()
    if normalized.startswith("ko"):
        return "ko"
    if normalized.startswith("en"):
        return "en"
    return "ko"


def normalize_patch_version(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def build_text_canonical_id(title: str, source_url: Optional[str]) -> str:
    base = (source_url or title or "text").strip().lower()
    return "text-" + sha256_text(base)[:16]


def build_youtube_canonical_id(video_id: str) -> str:
    return "youtube-" + sha256_text(video_id.strip().lower())[:16]


def extract_youtube_video_id(url: str) -> Optional[str]:
    if not url:
        return None
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if host in {"youtu.be"}:
        path = parsed.path.strip("/")
        return path or None
    if "youtube.com" in host:
        if parsed.path == "/watch":
            q = parse_qs(parsed.query)
            if "v" in q and q["v"]:
                return q["v"][0]
        shorts_match = re.match(r"^/shorts/([^/]+)", parsed.path or "")
        if shorts_match:
            return shorts_match.group(1)
        embed_match = re.match(r"^/embed/([^/]+)", parsed.path or "")
        if embed_match:
            return embed_match.group(1)
    return None

