import io
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import DingTalkUser
from app.services.faq_service import (
    get_faq,
    list_faqs,
    create_faq,
    update_faq,
    delete_faq,
    get_categories,
    generate_template,
    import_faqs_from_excel,
)
from app.schemas.faq import FAQCreate, FAQUpdate, FAQOut, FAQListOut, FAQBatchImport, CategoryOut

router = APIRouter(prefix="/api/faq", tags=["FAQ"])


def _check_category_access(user: DingTalkUser, category_id: int):
    if user.role == "admin":
        return
    allowed = user.get_managed_category_ids()
    if category_id not in allowed:
        raise HTTPException(status_code=403, detail="无权访问该类目")


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return get_categories(db)


@router.get("", response_model=FAQListOut)
def list_faq_route(
    category_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    if current_user.role != "admin" and category_id:
        _check_category_access(current_user, category_id)
    items, total = list_faqs(db, category_id, status, keyword, page, page_size)
    return FAQListOut(items=items, total=total, page=page, page_size=page_size)


@router.get("/template")
def download_template():
    """Download the Excel template for batch importing FAQs."""
    wb = generate_template()
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    filename = "FAQ批量导入模板.xlsx"
    encoded_filename = quote(filename)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": (
                f"attachment; filename*=UTF-8''{encoded_filename}; "
                f"filename=FAQ_import_template.xlsx"
            ),
        },
    )


@router.post("/batch-import-excel")
def batch_import_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    """Import FAQs from an uploaded Excel file."""
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="请上传 .xlsx 文件")

    allowed = None
    if current_user.role != "admin":
        allowed = current_user.get_managed_category_ids()

    contents = file.file.read()
    result = import_faqs_from_excel(db, contents, current_user.dingtalk_user_id, allowed)
    return result


@router.get("/{faq_id}", response_model=FAQOut)
def get_faq_route(faq_id: int, db: Session = Depends(get_db),
                  current_user: DingTalkUser = Depends(get_current_user)):
    faq = get_faq(db, faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    if current_user.role != "admin":
        _check_category_access(current_user, faq.category_id)
    return _faq_to_out(faq)


@router.post("", response_model=FAQOut)
def create_faq_route(
    data: FAQCreate,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    _check_category_access(current_user, data.category_id)
    faq = create_faq(db, data.model_dump(), created_by=current_user.dingtalk_user_id)
    return _faq_to_out(faq)


@router.put("/{faq_id}", response_model=FAQOut)
def update_faq_route(
    faq_id: int,
    data: FAQUpdate,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    faq = get_faq(db, faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    if current_user.role != "admin":
        _check_category_access(current_user, faq.category_id)
    updated = update_faq(db, faq_id, data.model_dump(exclude_unset=True))
    return _faq_to_out(updated)


@router.delete("/{faq_id}")
def delete_faq_route(
    faq_id: int,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    faq = get_faq(db, faq_id)
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    if current_user.role != "admin":
        _check_category_access(current_user, faq.category_id)
    delete_faq(db, faq_id)
    return {"detail": "ok"}


@router.post("/batch-import")
def batch_import_faqs(
    data: FAQBatchImport,
    db: Session = Depends(get_db),
    current_user: DingTalkUser = Depends(get_current_user),
):
    for item in data.items:
        _check_category_access(current_user, item.category_id)
        create_faq(db, {
            "category_id": item.category_id,
            "question_variants": item.question_variants,
            "answer_rich_text": item.answer_rich_text,
            "status": "draft",
            "source": "import",
        }, created_by=current_user.dingtalk_user_id)
    return {"detail": "ok", "count": len(data.items)}


def _faq_to_out(faq) -> dict:
    cat_name = faq.category.name if faq.category else ""
    return {
        "id": faq.id,
        "category_id": faq.category_id,
        "category_name": cat_name,
        "question_variants": faq.get_variants(),
        "answer_rich_text": faq.answer_rich_text,
        "status": faq.status,
        "source": faq.source,
        "created_by": faq.created_by,
        "reviewed_by": faq.reviewed_by,
        "created_at": faq.created_at,
        "updated_at": faq.updated_at,
    }
