import io
import json
import re
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import or_
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.models.models import FAQ, ProductCategory, ConversationLog, PendingQuestion
from app.services.retrieval_service import update_faq_index, remove_faq_from_index, sync_all_faqs_to_index


def get_faq(db: Session, faq_id: int) -> Optional[FAQ]:
    return db.query(FAQ).filter(FAQ.id == faq_id).first()


def list_faqs(
    db: Session,
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[List[dict], int]:
    q = db.query(FAQ)
    if category_id:
        q = q.filter(FAQ.category_id == category_id)
    if status:
        q = q.filter(FAQ.status == status)
    if keyword:
        q = q.filter(
            or_(
                FAQ.question_variants.contains(keyword),
                FAQ.answer_rich_text.contains(keyword),
            )
        )

    total = q.count()
    faqs = q.order_by(FAQ.updated_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    items = []
    for f in faqs:
        cat_name = f.category.name if f.category else ""
        items.append({
            "id": f.id,
            "category_id": f.category_id,
            "category_name": cat_name,
            "question_variants": f.get_variants(),
            "answer_rich_text": f.answer_rich_text,
            "status": f.status,
            "source": f.source,
            "created_by": f.created_by,
            "reviewed_by": f.reviewed_by,
            "created_at": f.created_at,
            "updated_at": f.updated_at,
        })
    return items, total


def create_faq(db: Session, data: dict, created_by: str = "") -> FAQ:
    faq = FAQ(
        category_id=data["category_id"],
        answer_rich_text=data.get("answer_rich_text", ""),
        status=data.get("status", "draft"),
        source=data.get("source", "manual"),
        created_by=created_by,
    )
    faq.set_variants(data.get("question_variants", []))
    db.add(faq)
    db.commit()
    db.refresh(faq)
    if faq.status == "published":
        update_faq_index(faq)
    return faq


def update_faq(db: Session, faq_id: int, data: dict) -> Optional[FAQ]:
    faq = db.query(FAQ).filter(FAQ.id == faq_id).first()
    if not faq:
        return None

    if "question_variants" in data and data["question_variants"] is not None:
        faq.set_variants(data["question_variants"])
    if "answer_rich_text" in data and data["answer_rich_text"] is not None:
        faq.answer_rich_text = data["answer_rich_text"]
    if "status" in data and data["status"] is not None:
        faq.status = data["status"]
    if "category_id" in data and data["category_id"] is not None:
        faq.category_id = data["category_id"]

    faq.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(faq)
    update_faq_index(faq)
    return faq


def delete_faq(db: Session, faq_id: int) -> bool:
    faq = db.query(FAQ).filter(FAQ.id == faq_id).first()
    if not faq:
        return False
    remove_faq_from_index(faq)
    db.delete(faq)
    db.commit()
    return True


def log_conversation(
    db: Session,
    user_id: str,
    question: str,
    answer: str,
    mode: str,
    category_id: Optional[int],
    feedback: Optional[str] = None,
):
    log = ConversationLog(
        user_id=user_id,
        question=question,
        answer=answer,
        mode=mode,
        category_id=category_id,
        feedback=feedback,
    )
    db.add(log)
    db.commit()
    return log


def add_pending_question(db: Session, question: str, category_id: int):
    existing = db.query(PendingQuestion).filter(
        PendingQuestion.question == question,
        PendingQuestion.category_id == category_id,
    ).first()
    if existing:
        existing.frequency += 1
    else:
        db.add(PendingQuestion(
            question=question,
            category_id=category_id,
        ))
    db.commit()


def get_categories(db: Session) -> list:
    return db.query(ProductCategory).filter(ProductCategory.is_active == 1).all()


def get_category_by_id(db: Session, category_id: int) -> Optional[ProductCategory]:
    return db.query(ProductCategory).filter(ProductCategory.id == category_id).first()


def _md_to_html(text: str) -> str:
    """Convert simple Markdown links and images to HTML."""
    # ![alt](url)
    text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<img src="\2" alt="\1">', text)
    # [text](url)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    # Wrap non-empty text in <p> if it doesn't already contain HTML tags
    if text.strip() and not re.search(r'<[^>]+>', text):
        text = f"<p>{text}</p>"
    return text


def generate_template() -> Workbook:
    """Generate an Excel template for batch importing FAQs."""
    wb = Workbook()
    ws = wb.active
    ws.title = "FAQ批量导入"

    headers = ["产品类目", "标准问题", "相似问法", "回答", "维护人"]
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=11)
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    # Example row
    example = [
        "心育",
        "如何查看学生心理健康报告？",
        "怎么看学生心理报告;心理健康报告在哪;学生心理评估结果查看",
        "请登录管理后台，点击[心理健康](https://example.com/mental)模块，选择对应学生即可查看完整报告。\n\n![报告截图](https://example.com/img/report.png)",
        "张三",
    ]
    example_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    for col, val in enumerate(example, 1):
        cell = ws.cell(row=2, column=col, value=val)
        cell.fill = example_fill
        cell.font = Font(name="微软雅黑", size=10)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cell.border = thin_border

    # Column widths
    widths = [14, 30, 35, 50, 12]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.row_dimensions[2].height = 60

    return wb


def import_faqs_from_excel(
    db: Session,
    file_bytes: bytes,
    created_by: str,
    allowed_category_ids: list[int] | None = None,
) -> dict:
    """
    Parse Excel and batch-import FAQs.

    allowed_category_ids: if set (non-admin), only these category IDs are allowed.
    Returns {"total": int, "success": int, "errors": [{"row": int, "reason": str}]}.
    """
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(file_bytes), read_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(min_row=1, values_only=True))
        wb.close()
    except Exception:
        return {"total": 0, "success": 0, "errors": [{"row": 0, "reason": "无法解析文件，请确认是有效的 .xlsx 文件"}]}

    if not rows:
        return {"total": 0, "success": 0, "errors": [{"row": 0, "reason": "文件为空"}]}

    # Validate header
    expected_header = ("产品类目", "标准问题", "相似问法", "回答", "维护人")
    header = rows[0]
    if not header or tuple(str(h).strip() if h else "" for h in header) != expected_header:
        return {"total": 0, "success": 0, "errors": [{"row": 0, "reason": "表头不匹配，请使用下载的模板"}]}

    # Pre-cache category name -> id mapping
    categories = {c.name: c.id for c in db.query(ProductCategory).all()}

    total = 0
    success = 0
    errors = []

    for i, row in enumerate(rows[1:], start=2):
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue
        total += 1

        vals = [str(c).strip() if c else "" for c in row]
        cat_name = vals[0] if len(vals) > 0 else ""
        main_question = vals[1] if len(vals) > 1 else ""
        variants_str = vals[2] if len(vals) > 2 else ""
        answer_raw = vals[3] if len(vals) > 3 else ""
        maintainer = vals[4] if len(vals) > 4 else ""

        # Validate category
        cat_id = categories.get(cat_name)
        if not cat_id:
            errors.append({"row": i, "reason": f"产品类目「{cat_name}」不存在"})
            continue
        if allowed_category_ids is not None and cat_id not in allowed_category_ids:
            errors.append({"row": i, "reason": f"无权管理类目「{cat_name}」"})
            continue

        # Validate main question
        if not main_question:
            errors.append({"row": i, "reason": "标准问题不能为空"})
            continue

        # Parse variants
        variants = [v.strip() for v in variants_str.split(";") if v.strip()]
        if main_question not in variants:
            variants.insert(0, main_question)

        # Convert answer markdown to HTML
        answer_html = _md_to_html(answer_raw)
        if not answer_raw.strip():
            errors.append({"row": i, "reason": "回答不能为空"})
            continue

        # Create FAQ
        try:
            create_faq(db, {
                "category_id": cat_id,
                "question_variants": variants,
                "answer_rich_text": answer_html,
                "status": "draft",
                "source": "import",
            }, created_by=maintainer or created_by)
            success += 1
        except Exception as e:
            errors.append({"row": i, "reason": f"入库失败: {str(e)}"})

    return {"total": total, "success": success, "errors": errors}
