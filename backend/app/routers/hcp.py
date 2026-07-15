from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import HCP
from app.schemas import HCPOut

router = APIRouter(prefix="/hcps", tags=["hcps"])


@router.get("", response_model=list[HCPOut])
def search_hcps(q: str = Query(default="", description="Search by name or institution"),
                 db: Session = Depends(get_db)):
    query = db.query(HCP)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(HCP.full_name.ilike(like), HCP.institution.ilike(like)))
    return query.limit(20).all()


@router.get("/{hcp_id}", response_model=HCPOut)
def get_hcp(hcp_id: str, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp
