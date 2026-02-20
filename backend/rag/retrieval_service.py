from typing import Dict, List, Optional

from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from sqlalchemy.orm import Session

from backend.rag.models import (
    DOC_STATUS_ACTIVE,
    get_embed_model,
    get_openai_api_key,
    get_qdrant_collection,
    get_qdrant_url,
)
from backend.rag.schemas import RagRetrieveFilters, RagRetrieveRequest
from backend.shared.database import RagChunk, RagDocument


class RetrievalService:
    def __init__(self, db: Session):
        self.db = db
        qdrant_url = get_qdrant_url()
        # Dev fallback: local embedded Qdrant storage when Docker/server is unavailable.
        # ex) QDRANT_URL=local://./qdrant_local
        if qdrant_url.startswith("local://"):
            local_path = qdrant_url[len("local://"):] or ":memory:"
            self._qdrant = QdrantClient(path=local_path)
        else:
            self._qdrant = QdrantClient(url=qdrant_url)
        self._openai = OpenAI(api_key=get_openai_api_key())
        self.collection = get_qdrant_collection()

    def _ensure_collection(self, vector_size: int) -> None:
        try:
            self._qdrant.get_collection(self.collection)
            return
        except Exception:
            pass
        self._qdrant.create_collection(
            collection_name=self.collection,
            vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
        )

    def _embed_texts(self, texts: List[str]) -> List[List[float]]:
        response = self._openai.embeddings.create(model=get_embed_model(), input=texts)
        return [item.embedding for item in response.data]

    def _make_point_payload(self, document, chunk, tags: Dict) -> Dict:
        return {
            "document_id": int(document.id),
            "chunk_id": int(chunk.id),
            "title": document.title,
            "source_type": document.source_type,
            "source_url": document.source_url,
            "language": document.language,
            "patch_version": document.patch_version,
            "status": document.status,
            "is_quarantined": bool(tags.get("is_quarantined", False)),
            "topic_tags": list(tags.get("topic_tags", [])),
            "lanes": list(tags.get("lanes", [])),
            "champions": list(tags.get("champions", [])),
            "matchup_tags": list(tags.get("matchup_tags", [])),
            "manual_tags": document.manual_tags or {},
            "snippet": (chunk.text or "")[:500],
        }

    def upsert_document_chunks(self, document, chunks: List[RagChunk], tags: Dict) -> None:
        if not chunks:
            return
        vectors = self._embed_texts([c.text for c in chunks])
        if not vectors:
            return
        self._ensure_collection(len(vectors[0]))
        points = []
        for chunk, vector in zip(chunks, vectors):
            # Use integer point IDs for compatibility with both remote Qdrant and local mode.
            point_id = int(chunk.id)
            payload = self._make_point_payload(document, chunk, tags)
            points.append(qmodels.PointStruct(id=point_id, vector=vector, payload=payload))
            chunk.qdrant_point_id = str(point_id)
        self._qdrant.upsert(collection_name=self.collection, wait=True, points=points)

    def delete_document_vectors(self, document_id: int) -> None:
        selector = qmodels.FilterSelector(
            filter=qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="document_id",
                        match=qmodels.MatchValue(value=int(document_id)),
                    )
                ]
            )
        )
        self._qdrant.delete(collection_name=self.collection, points_selector=selector, wait=True)

    def set_document_payload(self, document_id: int, payload: Dict) -> None:
        selector = qmodels.FilterSelector(
            filter=qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="document_id",
                        match=qmodels.MatchValue(value=int(document_id)),
                    )
                ]
            )
        )
        self._qdrant.set_payload(
            collection_name=self.collection,
            payload=payload,
            points=selector,
            wait=True,
        )

    def _build_filter(
        self,
        filters: Optional[RagRetrieveFilters],
        include_quarantined: bool,
    ) -> qmodels.Filter:
        must = [
            qmodels.FieldCondition(key="status", match=qmodels.MatchValue(value=DOC_STATUS_ACTIVE)),
        ]
        if not include_quarantined:
            must.append(
                qmodels.FieldCondition(key="is_quarantined", match=qmodels.MatchValue(value=False))
            )

        if filters:
            if filters.language:
                must.append(
                    qmodels.FieldCondition(key="language", match=qmodels.MatchValue(value=filters.language))
                )
            else:
                must.append(qmodels.FieldCondition(key="language", match=qmodels.MatchValue(value="ko")))

            if filters.patch_version:
                must.append(
                    qmodels.FieldCondition(
                        key="patch_version",
                        match=qmodels.MatchValue(value=filters.patch_version),
                    )
                )

            if filters.source_type:
                must.append(
                    qmodels.FieldCondition(
                        key="source_type",
                        match=qmodels.MatchValue(value=filters.source_type),
                    )
                )

            if filters.topic_tags:
                must.append(
                    qmodels.FieldCondition(
                        key="topic_tags",
                        match=qmodels.MatchAny(any=list(filters.topic_tags)),
                    )
                )

            if filters.lanes:
                must.append(
                    qmodels.FieldCondition(
                        key="lanes",
                        match=qmodels.MatchAny(any=list(filters.lanes)),
                    )
                )

            if filters.champions:
                must.append(
                    qmodels.FieldCondition(
                        key="champions",
                        match=qmodels.MatchAny(any=list(filters.champions)),
                    )
                )

            if filters.matchup_tags:
                must.append(
                    qmodels.FieldCondition(
                        key="matchup_tags",
                        match=qmodels.MatchAny(any=list(filters.matchup_tags)),
                    )
                )
        else:
            must.append(qmodels.FieldCondition(key="language", match=qmodels.MatchValue(value="ko")))

        return qmodels.Filter(must=must)

    def _rerank_score(self, payload: Dict, filters: Optional[RagRetrieveFilters], semantic_score: float) -> float:
        score = semantic_score
        if not filters:
            return score

        if filters.topic_tags:
            overlap = set(filters.topic_tags).intersection(set(payload.get("topic_tags") or []))
            score += 0.03 * len(overlap)
        if filters.lanes:
            overlap = set(filters.lanes).intersection(set(payload.get("lanes") or []))
            score += 0.03 * len(overlap)
        if filters.champions:
            overlap = set(filters.champions).intersection(set(payload.get("champions") or []))
            score += 0.03 * len(overlap)
        if filters.matchup_tags:
            overlap = set(filters.matchup_tags).intersection(set(payload.get("matchup_tags") or []))
            score += 0.03 * len(overlap)
        return score

    def retrieve(self, request: RagRetrieveRequest) -> List[Dict]:
        vector = self._embed_texts([request.query])[0]
        query_filter = self._build_filter(request.filters, request.include_quarantined)
        query_response = self._qdrant.query_points(
            collection_name=self.collection,
            query=vector,
            query_filter=query_filter,
            with_payload=True,
            with_vectors=False,
            limit=max(40, request.top_k),
        )
        candidates = query_response.points or []

        reranked = []
        for point in candidates:
            payload = point.payload or {}
            final_score = self._rerank_score(payload, request.filters, float(point.score or 0.0))
            reranked.append((final_score, payload))

        reranked.sort(key=lambda x: x[0], reverse=True)
        top = reranked[: request.top_k]
        chunk_ids = [int(item[1].get("chunk_id")) for item in top if item[1].get("chunk_id") is not None]
        db_chunks = []
        if chunk_ids:
            db_chunks = (
                self.db.query(RagChunk)
                .join(RagDocument, RagChunk.document_id == RagDocument.id)
                .filter(
                    RagChunk.id.in_(chunk_ids),
                    RagDocument.status == DOC_STATUS_ACTIVE,
                )
                .all()
            )
        text_by_chunk_id = {c.id: c.text for c in db_chunks}
        valid_chunk_ids = set(text_by_chunk_id.keys())

        hits: List[Dict] = []
        for score, payload in top:
            chunk_id = int(payload.get("chunk_id"))
            if valid_chunk_ids and chunk_id not in valid_chunk_ids:
                continue
            snippet = payload.get("snippet") or text_by_chunk_id.get(chunk_id, "")[:500]
            hits.append(
                {
                    "document_id": int(payload.get("document_id")),
                    "chunk_id": chunk_id,
                    "title": payload.get("title") or "",
                    "snippet": snippet,
                    "tags": {
                        "topic_tags": payload.get("topic_tags") or [],
                        "lanes": payload.get("lanes") or [],
                        "champions": payload.get("champions") or [],
                        "matchup_tags": payload.get("matchup_tags") or [],
                        "manual_tags": payload.get("manual_tags") or {},
                        "is_quarantined": payload.get("is_quarantined", False),
                    },
                    "score": round(float(score), 6),
                    "source_url": payload.get("source_url"),
                }
            )
        return hits
