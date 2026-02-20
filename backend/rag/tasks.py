import logging

from backend.celery_app import celery_app
from backend.rag.ingest_service import RagIngestService
from backend.shared.database import SessionLocal

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2)
def process_rag_ingestion(self, job_id: int):
    db = SessionLocal()
    try:
        service = RagIngestService(db)
        service.run_job(job_id)
        logger.info(f"RAG ingestion done for job_id={job_id}")
    except Exception as exc:
        logger.error(f"RAG ingestion failed for job_id={job_id}: {exc}")
        raise self.retry(exc=exc, countdown=30 * (2 ** self.request.retries))
    finally:
        db.close()

