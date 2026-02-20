import glob
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from openai import OpenAI
from sqlalchemy.orm import Session
from youtube_transcript_api import YouTubeTranscriptApi

from backend.rag.context_store import ContextStore
from backend.rag.models import (
    DOC_STATUS_ACTIVE,
    DOC_STATUS_PENDING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    SOURCE_TYPE_TEXT,
    SOURCE_TYPE_YOUTUBE,
    build_text_canonical_id,
    build_youtube_canonical_id,
    extract_youtube_video_id,
    get_openai_api_key,
    normalize_language,
    normalize_patch_version,
    sha256_text,
)
from backend.rag.retrieval_service import RetrievalService
from backend.rag.schemas import RagTextImportRequest, RagYoutubeImportRequest
from backend.rag.tagging_service import classify_tags
from backend.shared.database import RagChunk, RagDocument, RagIngestionJob


class RagIngestService:
    def __init__(self, db: Session):
        self.db = db
        self.context_store = ContextStore()
        self.retrieval_service = RetrievalService(db)

    def queue_text_job(self, request: RagTextImportRequest) -> Tuple[RagIngestionJob, RagDocument]:
        canonical_id = build_text_canonical_id(request.title, request.source_url)
        document = self._get_or_create_document(
            canonical_id=canonical_id,
            title=request.title,
            source_type=SOURCE_TYPE_TEXT,
            source_url=request.source_url,
            language=normalize_language(request.language),
            patch_version=normalize_patch_version(request.patch_version),
        )
        payload = {
            "title": request.title,
            "content": request.content,
            "source_url": request.source_url,
            "input_tags": request.input_tags or [],
            "patch_version": request.patch_version,
            "language": request.language,
        }
        job = RagIngestionJob(
            document_id=document.id,
            source_type=SOURCE_TYPE_TEXT,
            status=JOB_STATUS_QUEUED,
            payload=payload,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job, document

    def queue_youtube_job(self, request: RagYoutubeImportRequest) -> Tuple[RagIngestionJob, RagDocument]:
        video_id = extract_youtube_video_id(request.youtube_url)
        if not video_id:
            raise ValueError("Invalid YouTube URL")
        title = request.title or f"YouTube:{video_id}"
        canonical_id = build_youtube_canonical_id(video_id)
        document = self._get_or_create_document(
            canonical_id=canonical_id,
            title=title,
            source_type=SOURCE_TYPE_YOUTUBE,
            source_url=request.youtube_url,
            language=normalize_language(request.language),
            patch_version=normalize_patch_version(request.patch_version),
        )
        payload = {
            "youtube_url": request.youtube_url,
            "video_id": video_id,
            "title": title,
            "start_sec": request.start_sec,
            "end_sec": request.end_sec,
            "input_tags": request.input_tags or [],
            "patch_version": request.patch_version,
            "language": request.language,
        }
        job = RagIngestionJob(
            document_id=document.id,
            source_type=SOURCE_TYPE_YOUTUBE,
            status=JOB_STATUS_QUEUED,
            payload=payload,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job, document

    def _get_or_create_document(
        self,
        canonical_id: str,
        title: str,
        source_type: str,
        source_url: Optional[str],
        language: str,
        patch_version: Optional[str],
    ) -> RagDocument:
        document = self.db.query(RagDocument).filter(RagDocument.canonical_id == canonical_id).first()
        if document:
            return document
        document = RagDocument(
            canonical_id=canonical_id,
            version=0,
            source_type=source_type,
            source_url=source_url,
            title=title,
            language=language,
            patch_version=patch_version,
            status=DOC_STATUS_PENDING,
            auto_tags={},
            manual_tags={},
            confidence=0.0,
            fingerprint=None,
            deleted_at=None,
        )
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def run_job(self, job_id: int) -> None:
        job = self.db.query(RagIngestionJob).filter(RagIngestionJob.id == job_id).first()
        if not job:
            return
        document = self.db.query(RagDocument).filter(RagDocument.id == job.document_id).first()
        if not document:
            job.status = JOB_STATUS_FAILED
            job.error = "Document not found"
            self.db.commit()
            return

        job.status = JOB_STATUS_RUNNING
        job.error = None
        self.db.commit()

        try:
            payload = job.payload or {}
            if job.source_type == SOURCE_TYPE_TEXT:
                self._process_text(document, payload)
            elif job.source_type == SOURCE_TYPE_YOUTUBE:
                self._process_youtube(document, payload)
            else:
                raise ValueError(f"Unsupported source_type: {job.source_type}")

            job.status = JOB_STATUS_DONE
            job.error = None
            self.db.commit()
        except Exception as exc:
            job.status = JOB_STATUS_FAILED
            job.error = str(exc)[:1000]
            self.db.commit()
            raise

    def _process_text(self, document: RagDocument, payload: Dict) -> None:
        title = payload.get("title") or document.title
        content = payload.get("content") or ""
        language = normalize_language(payload.get("language") or document.language)
        patch_version = normalize_patch_version(payload.get("patch_version") or document.patch_version)
        input_tags = payload.get("input_tags") or []
        normalized = self.normalize_content(content)
        self._upsert_document_content(
            document=document,
            title=title,
            raw_content=content,
            normalized_content=normalized,
            source_type=SOURCE_TYPE_TEXT,
            source_url=payload.get("source_url") or document.source_url,
            language=language,
            patch_version=patch_version,
            input_tags=input_tags,
            raw_youtube_payload=None,
        )

    def _process_youtube(self, document: RagDocument, payload: Dict) -> None:
        video_id = payload.get("video_id")
        youtube_url = payload.get("youtube_url")
        if not video_id or not youtube_url:
            raise ValueError("Invalid youtube payload")

        transcript, transcript_meta = self._get_youtube_transcript(
            youtube_url=youtube_url,
            video_id=video_id,
            start_sec=payload.get("start_sec"),
            end_sec=payload.get("end_sec"),
        )
        normalized = self.normalize_content(transcript)
        title = payload.get("title") or document.title
        language = normalize_language(payload.get("language") or document.language)
        patch_version = normalize_patch_version(payload.get("patch_version") or document.patch_version)
        input_tags = payload.get("input_tags") or []

        self._upsert_document_content(
            document=document,
            title=title,
            raw_content=transcript,
            normalized_content=normalized,
            source_type=SOURCE_TYPE_YOUTUBE,
            source_url=youtube_url,
            language=language,
            patch_version=patch_version,
            input_tags=input_tags,
            raw_youtube_payload=transcript_meta,
        )

    def _upsert_document_content(
        self,
        document: RagDocument,
        title: str,
        raw_content: str,
        normalized_content: str,
        source_type: str,
        source_url: Optional[str],
        language: str,
        patch_version: Optional[str],
        input_tags: List[str],
        raw_youtube_payload: Optional[Dict],
    ) -> None:
        fingerprint = sha256_text(normalized_content)
        tags = classify_tags(title=title, content=normalized_content, input_tags=input_tags)
        old_fingerprint = document.fingerprint

        document.version = int(document.version or 0) + 1
        document.source_type = source_type
        document.source_url = source_url
        document.title = title
        document.language = language
        document.patch_version = patch_version
        document.status = DOC_STATUS_ACTIVE
        document.auto_tags = tags
        document.confidence = float(tags.get("auto_confidence", 0.0))
        document.fingerprint = fingerprint
        document.deleted_at = None
        document.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(document)

        is_duplicate_content = old_fingerprint is not None and old_fingerprint == fingerprint
        if is_duplicate_content:
            chunk_rows = (
                self.db.query(RagChunk)
                .filter(RagChunk.document_id == document.id)
                .order_by(RagChunk.chunk_index.asc())
                .all()
            )
            if chunk_rows:
                self.retrieval_service.upsert_document_chunks(document, chunk_rows, tags)
                self.db.commit()
        else:
            try:
                self.retrieval_service.delete_document_vectors(document.id)
            except Exception:
                # If vectors do not exist yet, continue.
                pass

            self.db.query(RagChunk).filter(RagChunk.document_id == document.id).delete()
            self.db.commit()

            chunks = self.split_into_chunks(normalized_content, min_tokens=450, max_tokens=700, overlap=80)
            chunk_rows: List[RagChunk] = []
            for idx, chunk in enumerate(chunks):
                chunk_row = RagChunk(
                    document_id=document.id,
                    chunk_index=idx,
                    text=chunk["text"],
                    token_count=chunk["token_count"],
                    metadata_json={
                        "topic_tags": tags.get("topic_tags", []),
                        "lanes": tags.get("lanes", []),
                        "champions": tags.get("champions", []),
                        "matchup_tags": tags.get("matchup_tags", []),
                        "is_quarantined": tags.get("is_quarantined", False),
                    },
                )
                self.db.add(chunk_row)
                chunk_rows.append(chunk_row)
            self.db.commit()
            for row in chunk_rows:
                self.db.refresh(row)
            if chunk_rows:
                self.retrieval_service.upsert_document_chunks(document, chunk_rows, tags)
                self.db.commit()

        chunk_rows_for_file = (
            self.db.query(RagChunk)
            .filter(RagChunk.document_id == document.id)
            .order_by(RagChunk.chunk_index.asc())
            .all()
        )
        chunk_payloads = [
            {"chunk_index": c.chunk_index, "text": c.text, "token_count": c.token_count}
            for c in chunk_rows_for_file
        ]

        raw_text_path = None
        raw_youtube_path = None
        if source_type == SOURCE_TYPE_TEXT:
            raw_text_path = self.context_store.save_raw_text(document.id, document.version, raw_content)
        elif source_type == SOURCE_TYPE_YOUTUBE and raw_youtube_payload is not None:
            raw_youtube_path = self.context_store.save_raw_youtube(
                raw_youtube_payload.get("video_id") or "unknown",
                document.id,
                raw_youtube_payload,
            )

        normalized_path = self.context_store.save_normalized(document.id, document.version, normalized_content)
        chunks_path = self.context_store.save_chunks(document.id, document.version, chunk_payloads)

        manifest = {
            "document_id": document.id,
            "canonical_id": document.canonical_id,
            "version": document.version,
            "source_type": document.source_type,
            "source_url": document.source_url,
            "title": document.title,
            "language": document.language,
            "patch_version": document.patch_version,
            "status": document.status,
            "fingerprint": document.fingerprint,
            "auto_tags": document.auto_tags,
            "manual_tags": document.manual_tags or {},
            "confidence": document.confidence,
            "raw_text_path": raw_text_path,
            "raw_youtube_path": raw_youtube_path,
            "normalized_path": normalized_path,
            "chunks_path": chunks_path,
            "updated_at": document.updated_at.isoformat() if document.updated_at else None,
        }
        self.context_store.save_manifest(document.id, manifest)
        self.context_store.update_registry(
            document.id,
            {
                "document_id": document.id,
                "canonical_id": document.canonical_id,
                "version": document.version,
                "title": document.title,
                "source_type": document.source_type,
                "status": document.status,
                "confidence": document.confidence,
            },
        )

    def _get_youtube_transcript(
        self,
        youtube_url: str,
        video_id: str,
        start_sec: Optional[int],
        end_sec: Optional[int],
    ) -> Tuple[str, Dict]:
        try:
            # youtube-transcript-api changed from classmethod(get_transcript) to instance(fetch) in newer versions.
            segments = None
            if hasattr(YouTubeTranscriptApi, "get_transcript"):
                segments = YouTubeTranscriptApi.get_transcript(video_id, languages=["ko", "en"])
            else:
                fetched = YouTubeTranscriptApi().fetch(video_id, languages=["ko", "en"])
                segments = [{"text": item.text, "start": item.start, "duration": item.duration} for item in fetched]

            text = "\n".join([s.get("text", "") for s in (segments or []) if s.get("text")])
            payload = {
                "video_id": video_id,
                "youtube_url": youtube_url,
                "mode": "caption",
                "segments": segments,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "text": text,
            }
            return text, payload
        except Exception:
            whisper_text = self._transcribe_with_whisper(youtube_url, start_sec, end_sec)
            payload = {
                "video_id": video_id,
                "youtube_url": youtube_url,
                "mode": "whisper",
                "segments": [],
                "start_sec": start_sec,
                "end_sec": end_sec,
                "text": whisper_text,
            }
            return whisper_text, payload

    def _transcribe_with_whisper(
        self,
        youtube_url: str,
        start_sec: Optional[int],
        end_sec: Optional[int],
    ) -> str:
        api_key = get_openai_api_key()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is required for Whisper fallback")
        client = OpenAI(api_key=api_key)

        with tempfile.TemporaryDirectory() as temp_dir:
            output_tpl = os.path.join(temp_dir, "audio.%(ext)s")
            cmd = [
                sys.executable,
                "-m",
                "yt_dlp",
                "-f",
                "bestaudio/best",
                "-x",
                "--audio-format",
                "mp3",
                "-o",
                output_tpl,
                youtube_url,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                raise RuntimeError(f"yt-dlp failed: {proc.stderr[:300]}")

            audio_files = sorted(glob.glob(os.path.join(temp_dir, "*.mp3")))
            if not audio_files:
                raise RuntimeError("No downloaded audio file found")
            audio_path = audio_files[0]

            if start_sec is not None or end_sec is not None:
                clipped_path = os.path.join(temp_dir, "audio_clipped.mp3")
                ffmpeg_cmd = ["ffmpeg", "-y", "-i", audio_path]
                if start_sec is not None:
                    ffmpeg_cmd.extend(["-ss", str(start_sec)])
                if end_sec is not None:
                    ffmpeg_cmd.extend(["-to", str(end_sec)])
                ffmpeg_cmd.extend([clipped_path])
                ffmpeg_proc = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
                if ffmpeg_proc.returncode != 0:
                    raise RuntimeError(f"ffmpeg failed: {ffmpeg_proc.stderr[:300]}")
                audio_path = clipped_path

            with open(audio_path, "rb") as f:
                response = client.audio.transcriptions.create(model="whisper-1", file=f)
            text = getattr(response, "text", None) or ""
            if not text.strip():
                raise RuntimeError("Whisper returned empty transcript")
            return text

    @staticmethod
    def normalize_content(content: str) -> str:
        text = content or ""
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def split_into_chunks(text: str, min_tokens: int, max_tokens: int, overlap: int) -> List[Dict]:
        words = text.split()
        if not words:
            return []

        chunks: List[Dict] = []
        start = 0
        n = len(words)
        while start < n:
            end = min(n, start + max_tokens)
            if end < n and (end - start) < min_tokens:
                end = min(n, start + min_tokens)

            chunk_words = words[start:end]
            if not chunk_words:
                break

            chunks.append(
                {
                    "text": " ".join(chunk_words),
                    "token_count": len(chunk_words),
                }
            )

            if end >= n:
                break
            start = max(start + 1, end - overlap)
        return chunks
