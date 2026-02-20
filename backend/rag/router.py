from datetime import datetime
import os
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.rag.ingest_service import RagIngestService
from backend.rag.models import (
    DOC_STATUS_SOFT_DELETED,
    get_openai_api_key,
)
from backend.rag.retrieval_service import RetrievalService
from backend.rag.schemas import (
    RagContextItem,
    RagContextListResponse,
    RagContextUpdateRequest,
    RagJobResponse,
    RagJobStatusResponse,
    RagRetrieveRequest,
    RagRetrieveResponse,
    RagTextImportRequest,
    RagYoutubeImportRequest,
)
from backend.rag.tasks import process_rag_ingestion
from backend.shared.database import RagDocument, RagIngestionJob, get_db

router = APIRouter(prefix="/rag", tags=["rag"])


def _require_openai_or_503() -> None:
    if not get_openai_api_key():
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY is required")


def _use_sync_ingest() -> bool:
    return os.getenv("RAG_SYNC_INGEST", "").strip().lower() in {"1", "true", "yes"}


@router.post("/contexts/import/text", response_model=RagJobResponse)
def import_text_context(request: RagTextImportRequest, db: Session = Depends(get_db)):
    _require_openai_or_503()
    service = RagIngestService(db)
    try:
        job, document = service.queue_text_job(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if _use_sync_ingest():
        service.run_job(job.id)
        db.refresh(job)
    else:
        try:
            process_rag_ingestion.delay(job.id)
        except Exception:
            # keep current backend behavior: fallback sync if queue unavailable
            service.run_job(job.id)
            db.refresh(job)
    return RagJobResponse(job_id=job.id, document_id=document.id, status=job.status, error=job.error)


@router.post("/contexts/import/youtube", response_model=RagJobResponse)
def import_youtube_context(request: RagYoutubeImportRequest, db: Session = Depends(get_db)):
    _require_openai_or_503()
    service = RagIngestService(db)
    try:
        job, document = service.queue_youtube_job(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if _use_sync_ingest():
        service.run_job(job.id)
        db.refresh(job)
    else:
        try:
            process_rag_ingestion.delay(job.id)
        except Exception:
            service.run_job(job.id)
            db.refresh(job)
    return RagJobResponse(job_id=job.id, document_id=document.id, status=job.status, error=job.error)


@router.get("/jobs/{job_id}", response_model=RagJobStatusResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(RagIngestionJob).filter(RagIngestionJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return RagJobStatusResponse(
        id=job.id,
        document_id=job.document_id,
        status=job.status,
        source_type=job.source_type,
        error=job.error,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@router.get("/contexts", response_model=RagContextListResponse)
def list_contexts(
    include_deleted: bool = Query(False),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(RagDocument)
    if not include_deleted:
        query = query.filter(RagDocument.status != DOC_STATUS_SOFT_DELETED)
    total = query.count()
    docs = (
        query.order_by(RagDocument.updated_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items: List[RagContextItem] = []
    for doc in docs:
        items.append(
            RagContextItem(
                id=doc.id,
                canonical_id=doc.canonical_id,
                version=doc.version,
                source_type=doc.source_type,
                source_url=doc.source_url,
                title=doc.title,
                language=doc.language,
                patch_version=doc.patch_version,
                status=doc.status,
                auto_tags=doc.auto_tags or {},
                manual_tags=doc.manual_tags or {},
                confidence=float(doc.confidence or 0.0),
                deleted_at=doc.deleted_at,
                updated_at=doc.updated_at,
            )
        )
    return RagContextListResponse(items=items, total=total)


@router.patch("/contexts/{document_id}", response_model=RagContextItem)
def update_context(document_id: int, request: RagContextUpdateRequest, db: Session = Depends(get_db)):
    doc = db.query(RagDocument).filter(RagDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if request.title is not None:
        doc.title = request.title
    if request.manual_tags is not None:
        doc.manual_tags = request.manual_tags
    if request.patch_version is not None:
        doc.patch_version = request.patch_version
    if request.language is not None:
        doc.language = request.language
    if request.is_quarantined is not None:
        auto_tags = dict(doc.auto_tags or {})
        auto_tags["is_quarantined"] = request.is_quarantined
        doc.auto_tags = auto_tags

    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)

    # Keep vector payload metadata aligned with latest tags.
    try:
        retrieval = RetrievalService(db)
        retrieval.set_document_payload(
            document_id=doc.id,
            payload={
                "title": doc.title,
                "language": doc.language,
                "patch_version": doc.patch_version,
                "manual_tags": doc.manual_tags or {},
                "is_quarantined": bool((doc.auto_tags or {}).get("is_quarantined", False)),
            },
        )
    except Exception:
        pass

    return RagContextItem(
        id=doc.id,
        canonical_id=doc.canonical_id,
        version=doc.version,
        source_type=doc.source_type,
        source_url=doc.source_url,
        title=doc.title,
        language=doc.language,
        patch_version=doc.patch_version,
        status=doc.status,
        auto_tags=doc.auto_tags or {},
        manual_tags=doc.manual_tags or {},
        confidence=float(doc.confidence or 0.0),
        deleted_at=doc.deleted_at,
        updated_at=doc.updated_at,
    )


@router.delete("/contexts/{document_id}", response_model=RagContextItem)
def soft_delete_context(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(RagDocument).filter(RagDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status = DOC_STATUS_SOFT_DELETED
    doc.deleted_at = datetime.utcnow()
    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)

    try:
        retrieval = RetrievalService(db)
        retrieval.delete_document_vectors(doc.id)
    except Exception:
        pass

    return RagContextItem(
        id=doc.id,
        canonical_id=doc.canonical_id,
        version=doc.version,
        source_type=doc.source_type,
        source_url=doc.source_url,
        title=doc.title,
        language=doc.language,
        patch_version=doc.patch_version,
        status=doc.status,
        auto_tags=doc.auto_tags or {},
        manual_tags=doc.manual_tags or {},
        confidence=float(doc.confidence or 0.0),
        deleted_at=doc.deleted_at,
        updated_at=doc.updated_at,
    )


@router.post("/retrieve", response_model=RagRetrieveResponse)
def retrieve_context(request: RagRetrieveRequest, db: Session = Depends(get_db)):
    _require_openai_or_503()
    service = RetrievalService(db)
    hits = service.retrieve(request)
    return RagRetrieveResponse(hits=hits)
