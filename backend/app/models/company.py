from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Text, DateTime

from app.database import Base


class CompanyProfile(Base):
    __tablename__ = "company_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    sector = Column(String(100))
    industry = Column(String(100))
    description = Column(Text)
    hq_location = Column(String(200))
    website = Column(String(500))
    ir_url = Column(String(500))
    cik = Column(String(20))
    founded = Column(String(10))
    ceo = Column(String(200))
    employees = Column(Integer)
    positioning_summary = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CompanyProfileSchema(BaseModel):
    id: Optional[int] = None
    ticker: str
    name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    hq_location: Optional[str] = None
    website: Optional[str] = None
    ir_url: Optional[str] = None
    cik: Optional[str] = None
    founded: Optional[str] = None
    ceo: Optional[str] = None
    employees: Optional[int] = None
    positioning_summary: Optional[str] = None

    model_config = {"from_attributes": True}
