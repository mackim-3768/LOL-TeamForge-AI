from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, ForeignKey, DateTime, JSON, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Default to MariaDB for development; can be overridden via DB_URL env var
# Example: DB_URL="mysql+pymysql://lol_user:lol_pass@localhost:3306/lol_flex_analyst"
DB_URL = os.getenv("DB_URL", "mysql+pymysql://lol_user:lol_pass@localhost:3306/lol_flex_analyst")

engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if "sqlite" in DB_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class Summoner(Base):
    __tablename__ = "summoners"

    id = Column(Integer, primary_key=True, index=True)
    summoner_name = Column(String(100), unique=True, index=True) # Normalized name?
    puuid = Column(String(100), unique=True, index=True)
    summoner_id = Column(String(100), unique=True) # Encrypted Summoner ID
    account_id = Column(String(100))
    profile_icon_id = Column(Integer)
    summoner_level = Column(Integer)
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    matches = relationship("MatchPerformance", back_populates="summoner")
    playstyle_tags = relationship("SummonerPlaystyleTag", back_populates="summoner")
    analysis = relationship("SummonerAnalysis", back_populates="summoner", uselist=False)
    rag_feedback_logs = relationship("RagFeedbackLog", back_populates="summoner")

class MatchPerformance(Base):
    __tablename__ = "match_performances"

    id = Column(Integer, primary_key=True, index=True)
    summoner_id = Column(Integer, ForeignKey("summoners.id"))
    match_id = Column(String(50), index=True) # Riot Match ID (e.g., KR_123456789)
    game_creation = Column(DateTime) # Timestamp of the game
    
    # Lane/Role info
    lane = Column(String(20)) # TOP, JUNGLE, MIDDLE, BOTTOM, UTILITY (or parsed role)
    role = Column(String(20))
    champion_name = Column(String(50))
    
    # Stats for scoring
    win = Column(Boolean)
    kills = Column(Integer)
    deaths = Column(Integer)
    assists = Column(Integer)
    kda = Column(Float) # Calculated or stored? Storing for query speed
    gold_per_min = Column(Float)
    vision_score = Column(Integer)
    total_minions_killed = Column(Integer)
    
    # Additional Context for AI
    total_damage_dealt_to_champions = Column(Integer)
    
    summoner = relationship("Summoner", back_populates="matches")

class MatchDetail(Base):
    __tablename__ = "match_details"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(String(50), unique=True, index=True)
    raw = Column(JSON)


class SummonerPlaystyleTag(Base):
    __tablename__ = "summoner_playstyle_tags"

    id = Column(Integer, primary_key=True, index=True)
    summoner_id = Column(Integer, ForeignKey("summoners.id"), index=True)
    tags = Column(JSON)
    primary_role = Column(String(20))
    games_used = Column(Integer, default=0)
    calculated_at = Column(DateTime, default=datetime.utcnow)
    version = Column(String(20), default="v1")

    summoner = relationship("Summoner", back_populates="playstyle_tags")


class SummonerAnalysis(Base):
    __tablename__ = "summoner_analyses"

    id = Column(Integer, primary_key=True, index=True)
    summoner_id = Column(Integer, ForeignKey("summoners.id"), index=True, unique=True)
    analysis = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow)

    summoner = relationship("Summoner", back_populates="analysis")


class RagDocument(Base):
    __tablename__ = "rag_documents"

    id = Column(Integer, primary_key=True, index=True)
    canonical_id = Column(String(80), unique=True, index=True)
    version = Column(Integer, default=1)
    source_type = Column(String(20), index=True)  # text|youtube
    source_url = Column(String(1024), nullable=True)
    title = Column(String(200))
    language = Column(String(16), default="ko", index=True)
    patch_version = Column(String(32), nullable=True, index=True)
    status = Column(String(20), default="ACTIVE", index=True)
    auto_tags = Column(JSON)
    manual_tags = Column(JSON)
    confidence = Column(Float, default=0.0)
    fingerprint = Column(String(64), nullable=True, index=True)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    chunks = relationship("RagChunk", back_populates="document")
    jobs = relationship("RagIngestionJob", back_populates="document")


class RagChunk(Base):
    __tablename__ = "rag_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("rag_documents.id"), index=True)
    chunk_index = Column(Integer, default=0)
    text = Column(Text)
    token_count = Column(Integer, default=0)
    metadata_json = Column(JSON)
    qdrant_point_id = Column(String(128), nullable=True, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("RagDocument", back_populates="chunks")


class RagIngestionJob(Base):
    __tablename__ = "rag_ingestion_jobs"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("rag_documents.id"), index=True)
    source_type = Column(String(20), index=True)  # text|youtube
    status = Column(String(20), default="QUEUED", index=True)  # QUEUED|RUNNING|DONE|FAILED
    payload = Column(JSON)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document = relationship("RagDocument", back_populates="jobs")


class RagFeedbackLog(Base):
    __tablename__ = "rag_feedback_logs"

    id = Column(Integer, primary_key=True, index=True)
    summoner_id = Column(Integer, ForeignKey("summoners.id"), index=True)
    match_id = Column(String(50), nullable=True, index=True)
    request_json = Column(JSON)
    response_json = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    summoner = relationship("Summoner", back_populates="rag_feedback_logs")

def init_db():
    Base.metadata.create_all(bind=engine)
