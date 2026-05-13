from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.models import ReviewTask, ProductCategory


def create_review_task(
    db: Session,
    task_type: str,
    draft_answer: str,
    original_question: str,
    category_id: int,
    sender_user_id: str = "",
    session_webhook: str = "",
    assignee_user_id: str = "",
) -> ReviewTask:
    task = ReviewTask(
        type=task_type,
        draft_answer=draft_answer,
        original_question=original_question,
        category_id=category_id,
        sender_user_id=sender_user_id,
        session_webhook=session_webhook,
        assignee_user_id=assignee_user_id,
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def list_review_tasks(
    db: Session,
    assignee_user_id: Optional[str] = None,
    status: Optional[str] = None,
    category_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[List[dict], int]:
    q = db.query(ReviewTask)
    if assignee_user_id:
        q = q.filter(ReviewTask.assignee_user_id == assignee_user_id)
    if status:
        q = q.filter(ReviewTask.status == status)
    if category_id:
        q = q.filter(ReviewTask.category_id == category_id)

    total = q.count()
    tasks = q.order_by(ReviewTask.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    items = []
    for t in tasks:
        cat_name = ""
        if t.category_id:
            cat = db.query(ProductCategory).filter(ProductCategory.id == t.category_id).first()
            cat_name = cat.name if cat else ""
        items.append({
            "id": t.id,
            "type": t.type,
            "related_id": t.related_id,
            "draft_answer": t.draft_answer,
            "original_question": t.original_question,
            "sender_user_id": t.sender_user_id,
            "assignee_user_id": t.assignee_user_id,
            "category_id": t.category_id,
            "category_name": cat_name,
            "status": t.status,
            "reviewed_by": t.reviewed_by,
            "created_at": t.created_at,
            "updated_at": t.updated_at,
        })
    return items, total


def get_review_task(db: Session, task_id: int) -> Optional[ReviewTask]:
    return db.query(ReviewTask).filter(ReviewTask.id == task_id).first()


def approve_review(db: Session, task_id: int, reviewer_id: str, final_answer: str = "") -> Optional[ReviewTask]:
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id).first()
    if not task:
        return None
    task.status = "approved"
    task.reviewed_by = reviewer_id
    if final_answer:
        task.draft_answer = final_answer
    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    return task


def reject_review(db: Session, task_id: int, reviewer_id: str) -> Optional[ReviewTask]:
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id).first()
    if not task:
        return None
    task.status = "rejected"
    task.reviewed_by = reviewer_id
    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    return task


def count_pending_reviews(db: Session, category_id: Optional[int] = None) -> int:
    q = db.query(ReviewTask).filter(ReviewTask.status == "pending")
    if category_id:
        q = q.filter(ReviewTask.category_id == category_id)
    return q.count()
