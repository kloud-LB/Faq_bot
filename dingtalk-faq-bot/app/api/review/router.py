from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import DingTalkUser, ProductCategory
from app.services.review_service import (
    list_review_tasks,
    get_review_task,
    approve_review,
    reject_review,
)
from app.services.dingtalk_service import send_text_via_webhook
from app.schemas.review import ReviewTaskListOut, ReviewAction

router = APIRouter(prefix="/api/review", tags=["Review"])


def _check_review_access(user: DingTalkUser, category_id: Optional[int]):
    if user.role == "admin":
        return
    if category_id and category_id not in user.get_managed_category_ids():
        raise HTTPException(status_code=403, detail="无权访问该类目")


@router.get("", response_model=ReviewTaskListOut)
def list_reviews(
    status: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    if current_user.role != "admin":
        _check_review_access(current_user, category_id)
    items, total = list_review_tasks(
        db,
        assignee_user_id=None if current_user.role == "admin" else current_user.dingtalk_user_id,
        status=status,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )
    return ReviewTaskListOut(items=items, total=total, page=page, page_size=page_size)


@router.get("/{task_id}")
def get_review_detail(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    task = get_review_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found")
    if current_user.role != "admin":
        _check_review_access(current_user, task.category_id)
    cat_name = ""
    if task.category_id:
        cat = db.query(ProductCategory).filter(ProductCategory.id == task.category_id).first()
        cat_name = cat.name if cat else ""
    return _task_to_dict(task, cat_name)


@router.post("/{task_id}/action")
def action_review(
    task_id: int,
    action: ReviewAction,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    task = get_review_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found")
    if current_user.role != "admin":
        _check_review_access(current_user, task.category_id)

    if action.action == "approve":
        final = action.final_answer or task.draft_answer or ""
        updated = approve_review(db, task_id, current_user.dingtalk_user_id, final)
        # Send answer to user
        if updated and updated.session_webhook and final:
            send_text_via_webhook(updated.session_webhook, final)
        return {"detail": "approved"}
    else:
        reject_review(db, task_id, current_user.dingtalk_user_id)
        if task.session_webhook:
            send_text_via_webhook(
                task.session_webhook,
                "抱歉，您的提问暂时未能通过审核，产品经理将为您补充更准确的答案。",
            )
        return {"detail": "rejected"}


def _task_to_dict(task, cat_name: str = "") -> dict:
    return {
        "id": task.id,
        "type": task.type,
        "draft_answer": task.draft_answer,
        "original_question": task.original_question,
        "sender_user_id": task.sender_user_id,
        "assignee_user_id": task.assignee_user_id,
        "category_id": task.category_id,
        "category_name": cat_name,
        "status": task.status,
        "reviewed_by": task.reviewed_by,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }
