from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import UserSession


def get_user_category(db: Session, user_id: str) -> int | None:
    session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
    if not session or not session.category_id:
        return None
    settings = get_settings()
    if datetime.utcnow() - session.updated_at > timedelta(hours=settings.session_ttl_hours):
        db.delete(session)
        db.commit()
        return None
    return session.category_id


def set_user_category(db: Session, user_id: str, category_id: int):
    session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
    if session:
        session.category_id = category_id
        session.updated_at = datetime.utcnow()
    else:
        session = UserSession(user_id=user_id, category_id=category_id)
        db.add(session)
    db.commit()


def clear_user_session(db: Session, user_id: str):
    session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
    if session:
        db.delete(session)
        db.commit()
