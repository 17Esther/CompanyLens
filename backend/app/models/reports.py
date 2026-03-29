from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Text, DateTime, Float

from app.database import Base


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    report_type = Column(String(50), nullable=False)  # memo, advisory, summary
    title = Column(String(500))
    content_md = Column(Text)
    citations_json = Column(Text)
    generated_at = Column(DateTime, default=datetime.utcnow)
    model_used = Column(String(100))
    pipeline_log_json = Column(Text)
    evaluation_json = Column(Text)


class GeneratedReportSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    report_type: str
    title: Optional[str] = None
    content_md: Optional[str] = None
    citations_json: Optional[str] = None
    generated_at: Optional[datetime] = None
    model_used: Optional[str] = None
    pipeline_log_json: Optional[str] = None
    evaluation_json: Optional[str] = None

    model_config = {"from_attributes": True}


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    source_doc_id = Column(Integer)
    chunk_text = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    doc_type = Column(String(50))
    source_url = Column(String(1000))


class PipelineLog(Base):
    __tablename__ = "pipeline_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_ticker = Column(String(10), nullable=False, index=True)
    run_id = Column(String(50), nullable=False)
    step_name = Column(String(100), nullable=False)
    step_order = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False)  # running, completed, failed
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    duration_seconds = Column(Float)
    input_summary = Column(Text)
    output_summary = Column(Text)
    error_message = Column(Text)


class PipelineLogSchema(BaseModel):
    id: Optional[int] = None
    company_ticker: str
    run_id: str
    step_name: str
    step_order: int
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    input_summary: Optional[str] = None
    output_summary: Optional[str] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}
