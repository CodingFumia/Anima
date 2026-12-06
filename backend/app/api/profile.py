from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.profiles.service import profile_service
from app.schemas.profile import ProfileResponse, ProfileUpdate


router = APIRouter(prefix="/api/profile", tags=["Profile"])


@router.get("", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db)):
    return profile_service.get(db)


@router.patch("", response_model=ProfileResponse)
def update_profile(request: ProfileUpdate, db: Session = Depends(get_db)):
    return profile_service.update(db, request)


@router.delete("", response_model=ProfileResponse)
def reset_profile(db: Session = Depends(get_db)):
    return profile_service.reset(db)
