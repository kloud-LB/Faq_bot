import os
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import DingTalkUser
from app.services.file_parser import extract_text, split_into_candidates

router = APIRouter(prefix="/api/upload", tags=["Upload"])

UPLOAD_DIR = "data/uploads"


@router.post("/document")
async def upload_document(
    file: UploadFile = File(...),
    generate_candidates: bool = Form(True),
    current_user: DingTalkUser = Depends(get_current_user),
):
    """Upload a Word/PPT file. Extracts text, optionally splits into FAQ candidates."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename")

    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in ("docx", "pptx"):
        raise HTTPException(status_code=400, detail="仅支持 .docx 和 .pptx 文件")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    content = await file.read()

    with open(file_path, "wb") as f:
        f.write(content)

    try:
        text = extract_text(file.filename, content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件解析失败: {str(e)}")

    result = {"filename": file.filename, "text": text, "candidates": []}
    if generate_candidates:
        result["candidates"] = split_into_candidates(text)
    return result
