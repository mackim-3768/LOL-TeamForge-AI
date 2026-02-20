import json
import os
from datetime import datetime
from typing import Dict, List

from backend.rag.models import get_rag_context_root


class ContextStore:
    def __init__(self, root: str = None):
        self.root = root or get_rag_context_root()
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        os.makedirs(os.path.join(self.root, "raw", "text"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "raw", "youtube"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "normalized"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "chunks"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "manifests"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "index"), exist_ok=True)

    def save_raw_text(self, document_id: int, version: int, content: str) -> str:
        folder = os.path.join(self.root, "raw", "text", str(document_id))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"v{version}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def save_raw_youtube(self, video_id: str, document_id: int, payload: Dict) -> str:
        folder = os.path.join(self.root, "raw", "youtube", video_id)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{document_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return path

    def save_normalized(self, document_id: int, version: int, content: str) -> str:
        folder = os.path.join(self.root, "normalized", str(document_id))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"v{version}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def save_chunks(self, document_id: int, version: int, chunks: List[Dict]) -> str:
        folder = os.path.join(self.root, "chunks", str(document_id))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"v{version}.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
        return path

    def save_manifest(self, document_id: int, payload: Dict) -> str:
        path = os.path.join(self.root, "manifests", f"{document_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return path

    def update_registry(self, document_id: int, item: Dict) -> str:
        path = os.path.join(self.root, "index", "registry.json")
        data: Dict[str, Dict] = {}
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f) or {}
            except Exception:
                data = {}
        item["updated_at"] = datetime.utcnow().isoformat()
        data[str(document_id)] = item
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

