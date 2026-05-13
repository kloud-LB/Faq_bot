import json
import logging
from datetime import datetime

from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import DingTalkCrypto
from app.services.session_service import get_user_category, set_user_category
from app.services.retrieval_service import search_faqs
from app.services.generation_service import generate_answer
from app.services.faq_service import log_conversation, add_pending_question
from app.services.review_service import create_review_task
from app.services.dingtalk_service import (
    send_text_via_webhook,
    send_action_card,
    send_work_notification,
)
from app.models.models import ProductCategory

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/dingtalk", tags=["DingTalk"])


@router.get("/callback")
async def dingtalk_verify(
    signature: str = Query(...),
    timestamp: str = Query(...),
    nonce: str = Query(...),
    echostr: str = Query(...),
):
    """DingTalk URL verification endpoint."""
    settings = get_settings()
    crypto = DingTalkCrypto()
    computed = crypto.get_signature(timestamp, nonce, echostr)
    if computed != signature:
        return JSONResponse(content={"error": "signature mismatch"}, status_code=403)
    try:
        decrypted = crypto.decrypt(echostr)
        return JSONResponse(content={"msg": decrypted})
    except Exception:
        return JSONResponse(content={"msg": echostr})


@router.post("/callback")
async def dingtalk_receive(request: Request, db: Session = Depends(get_db)):
    """
    Receive messages from DingTalk robot.
    Handles text messages and action card callbacks.
    """
    settings = get_settings()
    body = await request.json()
    logger.info("DingTalk callback: %s", json.dumps(body, ensure_ascii=False)[:500])

    # If encrypted, decrypt first
    if "encrypt" in body:
        crypto = DingTalkCrypto()
        try:
            decrypted = crypto.decrypt(body["encrypt"])
            body = json.loads(decrypted)
        except Exception as e:
            logger.error("Decryption failed: %s", e)
            return JSONResponse(content={}, status_code=200)

    msgtype = body.get("msgtype", "")
    sender_id = body.get("senderId") or body.get("senderStaffId", "")
    session_webhook = body.get("sessionWebhook", "")
    text_content = (body.get("text", {}) or {}).get("content", "").strip()

    # Handle action card callback (category selection)
    if msgtype == "action_card":
        action_card = body.get("action_card", {})
        value = action_card.get("value", "")
        if value.startswith("category_"):
            try:
                category_id = int(value.split("_")[1])
            except (IndexError, ValueError):
                category_id = 0
            if category_id:
                set_user_category(db, sender_id, category_id)
                cat = db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
                cat_name = cat.name if cat else "未知"
                if session_webhook:
                    send_text_via_webhook(
                        session_webhook,
                        f"已选择【{cat_name}】产品线，请直接发送您的问题。",
                    )
        return JSONResponse(content={}, status_code=200)

    # Handle text message
    if msgtype == "text" and text_content:
        # Strip @bot mention if present
        if text_content.startswith("@"):
            text_content = " ".join(text_content.split(" ")[1:]).strip()

        # Check for category switch commands
        category_id = get_user_category(db, sender_id)
        lower_text = text_content.lower().strip()

        # Handle category selection via text
        if lower_text in ["切换类目", "切换产品线", "选择类目", "重新选择"]:
            category_id = None

        if category_id is None:
            # Handle text-based category selection first
            categories = db.query(ProductCategory).filter(
                ProductCategory.is_active == 1
            ).all()
            # Try numeric selection
            try:
                choice = int(lower_text)
                if 1 <= choice <= len(categories):
                    cat = categories[choice - 1]
                    set_user_category(db, sender_id, cat.id)
                    if session_webhook:
                        send_text_via_webhook(
                            session_webhook,
                            f"已选择【{cat.name}】产品线，请直接发送您的问题。",
                        )
                    return JSONResponse(content={}, status_code=200)
            except ValueError:
                pass
            # Text-based category name matching
            for cat in categories:
                if cat.name in lower_text:
                    set_user_category(db, sender_id, cat.id)
                    if session_webhook:
                        send_text_via_webhook(
                            session_webhook,
                            f"已选择【{cat.name}】产品线，请直接发送您的问题。",
                        )
                    return JSONResponse(content={}, status_code=200)
            # No valid category — prompt user
            cat_list = "\n".join(f"  {i+1}. {c.name}" for i, c in enumerate(categories))
            text = (
                f"请选择您要咨询的产品线（回复数字）：\n{cat_list}\n\n"
                + '后续可回复"切换类目"重新选择。'
            )
            if session_webhook:
                send_text_via_webhook(session_webhook, text)
            return JSONResponse(content={}, status_code=200)

        # User has a category set — process question
        result_text, result_mode = _process_question(
            db, sender_id, text_content, category_id, session_webhook
        )

        # If manual review is required, answer is queued — notify user
        if result_text is None:
            return JSONResponse(content={}, status_code=200)

        return _reply_or_queue(db, sender_id, text_content, result_text,
                               result_mode, category_id, session_webhook)

    return JSONResponse(content={}, status_code=200)


def _process_question(
    db: Session,
    user_id: str,
    question: str,
    category_id: int,
    session_webhook: str,
) -> tuple[str | None, str]:
    """Process a user question and return (answer_text, mode).
    Returns (None, "") if answer is queued for manual review.
    """
    settings = get_settings()

    # Step 1: Search FAQ
    results = search_faqs(db, question, category_id)

    if not results or results[0].score < settings.retrieval_threshold:
        # No good match — record as pending
        add_pending_question(db, question, category_id)
        send_text_via_webhook(
            session_webhook,
            "我暂时无法回答此问题，已记录并通知产品经理补充。",
        )
        return ("", "")

    best = results[0]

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
                session_webhook=session_webhook,
            )
            send_text_via_webhook(
                session_webhook,
                "您的问题已收到，答案正在审核中，产品经理确认后将发送给您。",
            )
            _notify_managers(db, category_id, question)
            return (None, "retrieval")
        return (answer, "retrieval")

    elif settings.answer_mode == "generation":
        context = [
            {"question": r.question, "answer": r.answer, "score": r.score}
            for r in results
        ]
        answer = generate_answer(question, context)
        if not answer:
            send_text_via_webhook(session_webhook, "生成回答失败，请稍后重试。")
            return ("", "")
        if settings.require_manual_review:
            create_review_task(
                db,
                task_type="answer_review",
                draft_answer=answer,
                original_question=question,
                category_id=category_id,
                sender_user_id=user_id,
                session_webhook=session_webhook,
            )
            send_text_via_webhook(
                session_webhook,
                "您的问题已收到，AI正在生成参考答案，产品经理审核后将发送给您。",
            )
            _notify_managers(db, category_id, question)
            return (None, "generation")
        return (answer, "generation")

    return (best.answer, "retrieval")


def _reply_or_queue(
    db: Session,
    user_id: str,
    question: str,
    answer: str,
    mode: str,
    category_id: int,
    session_webhook: str,
) -> JSONResponse:
    if not answer:
        return JSONResponse(content={}, status_code=200)

    # Send answer with feedback buttons
    text = f'{answer}\n\n---\n此回答有帮助吗？请回复「有帮助」或「无帮助」'
    send_text_via_webhook(session_webhook, text)

    log_conversation(db, user_id, question, answer, mode, category_id)
    return JSONResponse(content={}, status_code=200)


@router.post("/card-callback")
async def card_callback(request: Request, db: Session = Depends(get_db)):
    """
    Alternative card callback endpoint for action card buttons.
    When user clicks an action card button, DingTalk POSTs here.
    """
    body = await request.json()
    logger.info("Card callback: %s", json.dumps(body, ensure_ascii=False)[:500])

    sender_id = body.get("senderId") or body.get("senderStaffId", "")
    value = body.get("value", "")

    if value.startswith("category_"):
        try:
            category_id = int(value.split("_")[1])
        except (IndexError, ValueError):
            category_id = 0
        if category_id:
            set_user_category(db, sender_id, category_id)
            cat = db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
            cat_name = cat.name if cat else "未知"
            return JSONResponse(content={
                "msgtype": "text",
                "text": {"content": f"已选择【{cat_name}】产品线，请直接发送您的问题。"},
            })

    return JSONResponse(content={
        "msgtype": "text",
        "text": {"content": "操作已接收。"},
    })


@router.post("/feedback")
async def dingtalk_feedback(request: Request, db: Session = Depends(get_db)):
    """
    Handle user feedback (helpful/unhelpful) on answers.
    Users reply "有帮助" or "无帮助" after receiving an answer.
    """
    body = await request.json()
    msgtype = body.get("msgtype", "")
    text_content = (body.get("text", {}) or {}).get("content", "").strip()
    sender_id = body.get("senderId") or body.get("senderStaffId", "")

    if "有帮助" in text_content:
        from app.models.models import ConversationLog
        logs = (
            db.query(ConversationLog)
            .filter(ConversationLog.user_id == sender_id, ConversationLog.feedback.is_(None))
            .order_by(ConversationLog.timestamp.desc())
            .all()
        )
        if logs:
            logs[0].feedback = "helpful"
            db.commit()

        session_webhook = body.get("sessionWebhook", "")
        if session_webhook:
            send_text_via_webhook(session_webhook, "感谢您的反馈！")

    elif "无帮助" in text_content:
        from app.models.models import ConversationLog
        logs = (
            db.query(ConversationLog)
            .filter(ConversationLog.user_id == sender_id, ConversationLog.feedback.is_(None))
            .order_by(ConversationLog.timestamp.desc())
            .all()
        )
        if logs:
            logs[0].feedback = "unhelpful"
            db.commit()

        session_webhook = body.get("sessionWebhook", "")
        if session_webhook:
            send_text_via_webhook(
                session_webhook,
                "感谢反馈，我们会尽快优化相关问题的答案。",
            )

    return JSONResponse(content={}, status_code=200)


def _notify_managers(db: Session, category_id: int, question: str):
    """Send DingTalk work notification to category managers."""
    cat = db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
    if not cat:
        return
    manager_ids = cat.get_manager_ids()
    for uid in manager_ids:
        send_work_notification(
            uid,
            "新的待审核问题",
            f"用户提问：{question}\n请前往后台审核。",
        )
