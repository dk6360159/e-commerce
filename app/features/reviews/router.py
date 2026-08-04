from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.schemas.common import MessageResponse
from app.features.reviews.schemas import ReviewCreate, ReviewRead, ReviewUpdate
from app.features.reviews.service import ReviewService

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewRead, status_code=status.HTTP_201_CREATED)
def create_review(payload: ReviewCreate, user: CurrentUser, db: Session = Depends(get_db)):
    return ReviewService(db).create(user, payload)


@router.get("/{product_id}", response_model=list[ReviewRead])
def list_reviews(product_id: str, db: Session = Depends(get_db)):
    return ReviewService(db).list_for_product(product_id)


@router.put("/{review_id}", response_model=ReviewRead)
def update_review(review_id: str, payload: ReviewUpdate, user: CurrentUser, db: Session = Depends(get_db)):
    return ReviewService(db).update(user, review_id, payload)


@router.delete("/{review_id}", response_model=MessageResponse)
def delete_review(review_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    ReviewService(db).delete(user, review_id)
    return {"message": "Review deleted"}
