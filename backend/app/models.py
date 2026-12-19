import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, JSON, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from .db import Base

def utcnow():
    return datetime.utcnow()

class Job(Base):
    __tablename__ = "jobs"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=True)
    source_type = Column(String(20), nullable=False)
    source_url = Column(Text, nullable=True)
    source_path = Column(String(500), nullable=True)
    status = Column(String(30), nullable=False, default="queued")
    progress = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=True)
    params = Column(JSON, nullable=False, default=dict)
    transcript_path = Column(String(500), nullable=True)
    cancel_requested = Column(String(20), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    paused = Column(Boolean, default=False, nullable=False)
    estimated_duration = Column(Integer, nullable=True)
    started_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    project_id = Column(String(36), ForeignKey("cartoon_projects.id", ondelete="CASCADE"), nullable=True)
    episode_index = Column(Integer, nullable=True)
    clips = relationship("Clip", back_populates="job", cascade="all, delete-orphan", order_by="Clip.index")
    project = relationship("CartoonProject", back_populates="episodes")

class Clip(Base):
    __tablename__ = "clips"
    id = Column(Integer, primary_key=True)
    job_id = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    index = Column(Integer, nullable=False)
    start = Column(Float, nullable=False)
    end = Column(Float, nullable=False)
    duration = Column(Float, nullable=False)
    title = Column(String(300), nullable=True)
    text = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    file_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500), nullable=True)
    subtitle_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    job = relationship("Job", back_populates="clips")

    @property
    def url(self):
        return f"/files/{self.file_path}" if self.file_path else None
    @property
    def thumbnail_url(self):
        return f"/files/{self.thumbnail_path}" if self.thumbnail_path else None
    @property
    def subtitle_url(self):
        return f"/files/{self.subtitle_path}" if self.subtitle_path else None

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    token = Column(String(64), unique=True, nullable=False, index=True)
    tariff = Column(String(30), nullable=False, default="free")
    telegram_id = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    expires_at = Column(DateTime, nullable=True)

class ActivationCode(Base):
    __tablename__ = "activation_codes"
    id = Column(Integer, primary_key=True)
    code = Column(String(64), unique=True, nullable=False, index=True)
    tariff = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False, default="unused")
    created_by = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    used_at = Column(DateTime, nullable=True)
    used_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class CartoonProject(Base):
    __tablename__ = "cartoon_projects"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(120), nullable=False)
    format = Column(String(20), nullable=False, default="serial")
    bible = Column(JSON, nullable=False, default=dict)
    history = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=utcnow)
    episodes = relationship("Job", back_populates="project", order_by="Job.episode_index",
                            cascade="all, delete-orphan")