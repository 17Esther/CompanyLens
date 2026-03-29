from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.company import CompanyProfile, CompanyProfileSchema

router = APIRouter()


@router.get("/profile/{ticker}", response_model=CompanyProfileSchema)
def get_company_profile(ticker: str, db: Session = Depends(get_db)):
    profile = db.query(CompanyProfile).filter(CompanyProfile.ticker == ticker.upper()).first()
    if not profile:
        raise HTTPException(status_code=404, detail=f"No profile found for {ticker}")
    return profile


@router.get("/list")
def list_companies(db: Session = Depends(get_db)):
    companies = db.query(CompanyProfile).all()
    return [CompanyProfileSchema.model_validate(c) for c in companies]
