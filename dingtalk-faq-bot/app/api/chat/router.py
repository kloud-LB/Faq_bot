import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import DingTalkUser, ConversationLog, ProductCategory
from app.services.retrieval_service import search_faqs
from app.services.generation_service import generate_answer
from app.services.faq_service import log_conversation, add_pending_question, get_categories
from app.services.review_service import create_review_task
from app.services.session_service import get_user_category, set_user_category

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["WebChat"])


# ── Schemas ──────────────────────────────────────────────

class MessageRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class MessageResponse(BaseModel):
    status: str  # "answered" | "no_match" | "under_review" | "error"
    status_message: str
    answer: str
    mode: str  # "retrieval" | "generation" | ""
    conversation_id: int


class CategoryRequest(BaseModel):
    category_id: int = Field(..., gt=0)


class CategoryResponse(BaseModel):
    category_id: int
    category_name: str


class CategoryItem(BaseModel):
    id: int
    name: str


class SessionResponse(BaseModel):
    category_id: int
    category_name: str
    categories: list[CategoryItem]


class FeedbackRequest(BaseModel):
    conversation_id: int = Field(..., gt=0)
    feedback: str = Field(..., pattern="^(helpful|unhelpful)$")


class FeedbackResponse(BaseModel):
    ok: bool


# ── Core: question processing ────────────────────────────

def _process_web_question(
    db: Session,
    user_id: str,
    question: str,
    category_id: int,
) -> dict:
    """Process a user question and return a result dict.

    Reuses the same service functions as the DingTalk callback, but
    returns structured data instead of sending messages via webhook.
    """
    settings = get_settings()

    results = search_faqs(db, question, category_id)

    # No good match
    if not results or results[0].score < settings.retrieval_threshold:
        add_pending_question(db, question, category_id)
        return {
            "status": "no_match",
            "status_message": "暂无匹配答案，问题已记录并通知产品经理补充。",
            "answer": "",
            "mode": "",
        }

    best = results[0]

    # ── Retrieval mode ──
    if settings.answer_mode == "retrieval":
        answer = best.answer
        if settings.require_manual_review:
            create_review_task(
                db,
                task_type="answer_review",
                draft_answer=answer,
                original_question=question,
                category_id=category_id,
                sender_user_id=user_id,
            )
            return {
                "status": "under_review",
                "status_message": "您的问题已收到，答案正在审核中，审核通过后将通知您。",
                "answer": "",
                "mode": "retrieval",
            }
        return {
            "status": "answered",
            "status_message": "",
            "answer": answer,
            "mode": "retrieval",
        }

    # ── Generation mode ──
    if settings.answer_mode == "generation":
        context = [
            {"question": r.question, "answer": r.answer, "score": r.score}
            for r in results
        ]
        answer = generate_answer(question, context)
        if not answer:
            return {
                "status": "error",
                "status_message": "生成回答失败，请稍后重试。",
                "answer": "",
                "mode": "",
            }
        if settings.require_manual_review:
            create_review_task(
                db,
                task_type="answer_review",
                draft_answer=answer,
                original_question=question,
                category_id=category_id,
                sender_user_id=user_id,
            )
            return {
                "status": "under_review",
                "status_message": "您的问题已收到，AI 正在生成参考答案，产品经理审核后将发送给您。",
                "answer": "",
                "mode": "generation",
            }
        return {
            "status": "answered",
            "status_message": "",
            "answer": answer,
            "mode": "generation",
        }

    # Fallback
    return {
        "status": "answered",
        "status_message": "",
        "answer": best.answer,
        "mode": "retrieval",
    }


# ── Endpoints ────────────────────────────────────────────

@router.post("/message", response_model=MessageResponse)
def send_message(
    req: MessageRequest,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    user_id = current_user.dingtalk_user_id or str(current_user.id)
    category_id = get_user_category(db, user_id)

    if category_id is None:
        raise HTTPException(status_code=400, detail="请先选择咨询的产品线")

    result = _process_web_question(db, user_id, req.text, category_id)

    conversation_id = 0
    if result["status"] == "answered":
        log = log_conversation(
            db, user_id, req.text, result["answer"], result["mode"], category_id
        )
        if log:
            conversation_id = log.id

    return MessageResponse(
        status=result["status"],
        status_message=result["status_message"],
        answer=result["answer"],
        mode=result["mode"],
        conversation_id=conversation_id,
    )


@router.get("/session", response_model=SessionResponse)
def get_session(
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    user_id = current_user.dingtalk_user_id or str(current_user.id)
    categories = get_categories(db)
    cat_id = get_user_category(db, user_id)

    cat_name = ""
    if cat_id:
        cat = db.query(ProductCategory).filter(ProductCategory.id == cat_id).first()
        cat_name = cat.name if cat else ""

    return SessionResponse(
        category_id=cat_id or 0,
        category_name=cat_name,
        categories=[CategoryItem(id=c.id, name=c.name) for c in categories],
    )


@router.post("/category", response_model=CategoryResponse)
def set_category(
    req: CategoryRequest,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    cat = db.query(ProductCategory).filter(ProductCategory.id == req.category_id).first()
    if not cat or not cat.is_active:
        raise HTTPException(status_code=404, detail="产品线不存在")

    user_id = current_user.dingtalk_user_id or str(current_user.id)
    set_user_category(db, user_id, req.category_id)

    return CategoryResponse(category_id=cat.id, category_name=cat.name)


@router.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(
    req: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    log = db.query(ConversationLog).filter(ConversationLog.id == req.conversation_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="对话记录不存在")

    user_id = current_user.dingtalk_user_id or str(current_user.id)
    if log.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权操作此对话")

    if log.feedback is not None:
        raise HTTPException(status_code=409, detail="已提交过反馈")

    log.feedback = req.feedback
    db.commit()

    return FeedbackResponse(ok=True)
