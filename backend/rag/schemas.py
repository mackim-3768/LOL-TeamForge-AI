from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class RagTextImportRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    source_url: Optional[str] = None
    input_tags: Optional[List[str]] = None
    patch_version: Optional[str] = None
    language: str = "ko"


class RagYoutubeImportRequest(BaseModel):
    youtube_url: str = Field(..., min_length=1)
    start_sec: Optional[int] = Field(None, ge=0)
    end_sec: Optional[int] = Field(None, ge=0)
    input_tags: Optional[List[str]] = None
    patch_version: Optional[str] = None
    language: str = "ko"
    title: Optional[str] = Field(None, max_length=200)


class RagJobResponse(BaseModel):
    job_id: int
    document_id: Optional[int] = None
    status: str
    error: Optional[str] = None


class RagJobStatusResponse(BaseModel):
    id: int
    document_id: Optional[int] = None
    status: str
    source_type: str
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class RagContextItem(BaseModel):
    id: int
    canonical_id: str
    version: int
    source_type: str
    source_url: Optional[str]
    title: str
    language: str
    patch_version: Optional[str]
    status: str
    auto_tags: Dict
    manual_tags: Dict
    confidence: float
    deleted_at: Optional[datetime]
    updated_at: Optional[datetime]


class RagContextListResponse(BaseModel):
    items: List[RagContextItem]
    total: int


class RagContextUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    manual_tags: Optional[Dict] = None
    patch_version: Optional[str] = None
    language: Optional[str] = None
    is_quarantined: Optional[bool] = None


class RagRetrieveFilters(BaseModel):
    topic_tags: Optional[List[str]] = None
    lanes: Optional[List[str]] = None
    champions: Optional[List[str]] = None
    matchup_tags: Optional[List[str]] = None
    patch_version: Optional[str] = None
    source_type: Optional[Literal["text", "youtube"]] = None
    language: Optional[str] = None


class RagRetrieveRequest(BaseModel):
    query: str = Field(..., min_length=1)
    filters: Optional[RagRetrieveFilters] = None
    top_k: int = Field(8, ge=1, le=20)
    include_quarantined: bool = False


class RagRetrieveHit(BaseModel):
    document_id: int
    chunk_id: int
    title: str
    snippet: str
    tags: Dict
    score: float
    source_url: Optional[str] = None


class RagRetrieveResponse(BaseModel):
    hits: List[RagRetrieveHit]


class SpectateFeedbackRequest(BaseModel):
    match_id: Optional[str] = None
    focus_lane: Optional[str] = None
    focus_champion: Optional[str] = None
    opponent_champion: Optional[str] = None
    question: Optional[str] = None


class SpectateFeedbackReference(BaseModel):
    document_id: int
    chunk_id: int
    title: str
    source_url: Optional[str]
    score: float


class SpectateFeedbackResponse(BaseModel):
    summary: str
    strengths: List[str]
    mistakes: List[str]
    next_game_checklist: List[str]
    references: List[SpectateFeedbackReference]
    generated_at: datetime

