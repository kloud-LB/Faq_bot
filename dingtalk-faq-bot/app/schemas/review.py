from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ReviewTaskOut(BaseModel):
    id: int
    type: str
    related_id: Optional[int] = None
    draft_answer: Optional[str] = None
    original_question: Optional[str] = None
    sender_user_id: Optional[str] = None
    assignee_user_id: str = ""
    category_id: Optional[int] = None
    category_name: str = ""
    status: str
    reviewed_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReviewTaskListOut(BaseModel):
    items: List[ReviewTaskOut]
    total: int
    page: int
    page_size: int


class ReviewAction(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    final_answer: Optional[str] = None
