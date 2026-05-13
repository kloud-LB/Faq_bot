from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class FAQCreate(BaseModel):
    category_id: int
    question_variants: List[str] = Field(default_factory=list, min_length=1)
    answer_rich_text: str = ""
    status: str = "draft"


class FAQUpdate(BaseModel):
    question_variants: Optional[List[str]] = None
    answer_rich_text: Optional[str] = None
    status: Optional[str] = None
    category_id: Optional[int] = None


class FAQOut(BaseModel):
    id: int
    category_id: int
    category_name: str = ""
    question_variants: List[str] = []
    answer_rich_text: str
    status: str
    source: str
    created_by: str
    reviewed_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FAQListOut(BaseModel):
    items: List[FAQOut]
    total: int
    page: int
    page_size: int


class FAQImportItem(BaseModel):
    question_variants: List[str]
    answer_rich_text: str
    category_id: int


class FAQBatchImport(BaseModel):
    items: List[FAQImportItem]


class CategoryOut(BaseModel):
    id: int
    name: str
    is_active: bool

    model_config = {"from_attributes": True}
