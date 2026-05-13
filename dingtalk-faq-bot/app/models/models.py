import json
from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship

from app.core.database import Base


def _json_default(val):
    return val


class ProductCategory(Base):
    __tablename__ = "product_categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(64), unique=True, nullable=False)
    manager_user_ids = Column(Text, default="[]")  # JSON list
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    faqs = relationship("FAQ", back_populates="category", cascade="all, delete-orphan")

    def get_manager_ids(self) -> list:
        return json.loads(self.manager_user_ids)

    def set_manager_ids(self, ids: list):
        self.manager_user_ids = json.dumps(ids)


class FAQ(Base):
    __tablename__ = "faqs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=False)
    question_variants = Column(Text, default="[]")  # JSON list
    answer_rich_text = Column(Text, default="")
    status = Column(String(16), default="draft")  # draft / published / archived
    source = Column(String(32), default="manual")  # manual / import / generated
    created_by = Column(String(128), default="")
    reviewed_by = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    category = relationship("ProductCategory", back_populates="faqs")

    def get_variants(self) -> list:
        return json.loads(self.question_variants)

    def set_variants(self, variants: list):
        self.question_variants = json.dumps(variants)


class ConversationLog(Base):
    __tablename__ = "conversation_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(128), nullable=False)
    question = Column(Text, default="")
    answer = Column(Text, nullable=True)
    mode = Column(String(32), default="retrieval")  # retrieval / generation / manual
    feedback = Column(String(16), nullable=True)  # helpful / unhelpful
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


class PendingQuestion(Base):
    __tablename__ = "pending_questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(Text, default="")
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    frequency = Column(Integer, default=1)
    status = Column(String(16), default="pending")  # pending / resolved
    created_at = Column(DateTime, default=datetime.utcnow)


class ReviewTask(Base):
    __tablename__ = "review_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    type = Column(String(32), nullable=False)  # answer_review / faq_review
    related_id = Column(Integer, nullable=True)
    draft_answer = Column(Text, nullable=True)
    original_question = Column(Text, nullable=True)
    sender_user_id = Column(String(128), nullable=True)
    session_webhook = Column(Text, nullable=True)
    assignee_user_id = Column(String(128), default="")
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    status = Column(String(16), default="pending")  # pending / approved / rejected
    reviewed_by = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(128), unique=True, nullable=False)
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DingTalkUser(Base):
    __tablename__ = "dingtalk_users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dingtalk_user_id = Column(String(128), unique=True, nullable=False)
    name = Column(String(128), default="")
    avatar = Column(String(512), nullable=True)
    role = Column(String(32), default="category_manager")  # admin / category_manager
    managed_category_ids = Column(Text, default="[]")  # JSON list
    created_at = Column(DateTime, default=datetime.utcnow)

    def get_managed_category_ids(self) -> list:
        return json.loads(self.managed_category_ids)

    def set_managed_category_ids(self, ids: list):
        self.managed_category_ids = json.dumps(ids)


def seed_categories(db):
    """Create default product categories if they don't exist."""
    defaults = ["心育", "体育教育", "运动", "解决方案"]
    for name in defaults:
        existing = db.query(ProductCategory).filter(ProductCategory.name == name).first()
        if not existing:
            db.add(ProductCategory(name=name))
    db.commit()
