from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import (
    DingTalkUser, FAQ, ConversationLog, PendingQuestion, ReviewTask, ProductCategory
)
from app.schemas.stats import StatsOverview

router = APIRouter(prefix="/api/stats", tags=["Stats"])


@router.get("/overview", response_model=StatsOverview)
def get_overview(
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    """Get dashboard overview statistics."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    # Filter by managed categories for category_manager
    cat_filter = None
    if current_user.role != "admin":
        cat_ids = current_user.get_managed_category_ids()
        cat_filter = cat_ids

    # FAQ totals
    faq_q = db.query(FAQ)
    published_q = db.query(FAQ).filter(FAQ.status == "published")
    if cat_filter:
        faq_q = faq_q.filter(FAQ.category_id.in_(cat_filter))
        published_q = published_q.filter(FAQ.category_id.in_(cat_filter))

    total_faqs = faq_q.count()
    total_published = published_q.count()

    # Today's questions
    log_q = db.query(func.count(ConversationLog.id)).filter(
        ConversationLog.timestamp >= today
    )
    if cat_filter:
        log_q = log_q.filter(ConversationLog.category_id.in_(cat_filter))
    today_questions = log_q.scalar() or 0

    # Pending reviews
    review_q = db.query(func.count(ReviewTask.id)).filter(ReviewTask.status == "pending")
    if cat_filter:
        review_q = review_q.filter(ReviewTask.category_id.in_(cat_filter))
    pending_reviews = review_q.scalar() or 0

    # Unanswered
    pending_q = db.query(func.count(PendingQuestion.id)).filter(PendingQuestion.status == "pending")
    if cat_filter:
        pending_q = pending_q.filter(PendingQuestion.category_id.in_(cat_filter))
    unanswered_count = pending_q.scalar() or 0

    # By category
    cats = db.query(ProductCategory).filter(ProductCategory.is_active == 1).all()
    by_category = []
    for cat in cats:
        if cat_filter and cat.id not in cat_filter:
            continue
        cnt = db.query(func.count(FAQ.id)).filter(
            FAQ.category_id == cat.id, FAQ.status == "published"
        ).scalar() or 0
        by_category.append({"category_name": cat.name, "faq_count": cnt})

    # Helpful rate
    total_feedback = db.query(func.count(ConversationLog.id)).filter(
        ConversationLog.feedback.isnot(None)
    ).scalar() or 0
    helpful = db.query(func.count(ConversationLog.id)).filter(
        ConversationLog.feedback == "helpful"
    ).scalar() or 0
    helpful_rate = round(helpful / total_feedback * 100, 1) if total_feedback > 0 else 0.0

    return StatsOverview(
        total_faqs=total_faqs,
        total_published_faqs=total_published,
        today_questions=today_questions,
        pending_reviews=pending_reviews,
        unanswered_count=unanswered_count,
        by_category=by_category,
        helpful_rate=helpful_rate,
    )


@router.get("/unanswered")
def get_unanswered(
    limit: int = Query(10, le=50),
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    q = db.query(PendingQuestion).filter(PendingQuestion.status == "pending")
    if current_user.role != "admin":
        cat_ids = current_user.get_managed_category_ids()
        q = q.filter(PendingQuestion.category_id.in_(cat_ids))
    items = q.order_by(PendingQuestion.frequency.desc()).limit(limit).all()
    return [
        {
            "id": p.id,
            "question": p.question,
            "frequency": p.frequency,
            "category_name": p.category.name if p.category else "",
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in items
    ]


@router.get("/feedback")
def get_feedback_stats(
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    helpful = db.query(func.count(ConversationLog.id)).filter(
        ConversationLog.feedback == "helpful"
    ).scalar() or 0
    unhelpful = db.query(func.count(ConversationLog.id)).filter(
        ConversationLog.feedback == "unhelpful"
    ).scalar() or 0
    total = helpful + unhelpful
    rate = round(helpful / total * 100, 1) if total > 0 else 0.0
    return {"helpful_count": helpful, "unhelpful_count": unhelpful, "rate": rate}
