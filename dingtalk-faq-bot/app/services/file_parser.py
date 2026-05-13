from io import BytesIO
from typing import List


def parse_docx(file_bytes: bytes) -> str:
    from docx import Document
    doc = Document(BytesIO(file_bytes))
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text.strip())
    return "\n".join(paragraphs)


def parse_pptx(file_bytes: bytes) -> str:
    from pptx import Presentation
    prs = Presentation(BytesIO(file_bytes))
    slides_text = []
    for i, slide in enumerate(prs.slides, 1):
        lines = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    if para.text.strip():
                        lines.append(para.text.strip())
        if lines:
            slides_text.append(f"--- Slide {i} ---\n" + "\n".join(lines))
    return "\n\n".join(slides_text)


def extract_text(filename: str, file_bytes: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "docx":
        return parse_docx(file_bytes)
    elif ext == "pptx":
        return parse_pptx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def split_into_candidates(text: str, max_candidates: int = 10) -> List[str]:
    """Split long extracted text into candidate Q&A chunks for review."""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    candidates = []
    buffer = ""
    for p in paragraphs:
        if len(buffer) + len(p) < 2000:
            buffer += p + "\n"
        else:
            if buffer.strip():
                candidates.append(buffer.strip())
            buffer = p + "\n"
            if len(candidates) >= max_candidates:
                break
    if buffer.strip() and len(candidates) < max_candidates:
        candidates.append(buffer.strip())
    return candidates
