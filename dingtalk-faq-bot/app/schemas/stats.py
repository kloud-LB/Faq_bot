from pydantic import BaseModel
from typing import List, Optional


class StatsOverview(BaseModel):
    total_faqs: int = 0
    total_published_faqs: int = 0
    today_questions: int = 0
    pending_reviews: int = 0
    unanswered_count: int = 0
    by_category: List[dict] = []
    helpful_rate: float = 0.0


class TopQuestion(BaseModel):
    question: str
    frequency: int
    status: str
    category_name: str = ""


class FeedbackStats(BaseModel):
    helpful_count: int = 0
    unhelpful_count: int = 0
    rate: float = 0.0
