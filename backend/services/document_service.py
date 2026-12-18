from pathlib import Path


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_upload(filename: str, size: int, max_mb: int) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload PDF, DOCX, or TXT.")
    if size <= 0:
        raise ValueError("The uploaded file is empty.")
    if size > max_mb * 1024 * 1024:
        raise ValueError(f"The uploaded file exceeds the {max_mb} MB limit.")
    return suffix


def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        text = content.decode("utf-8", errors="replace")
    elif suffix == ".pdf":
        import fitz

        text_parts = []
        with fitz.open(stream=content, filetype="pdf") as document:
            for page in document:
                text_parts.append(page.get_text())
        text = "\n".join(text_parts)
    elif suffix == ".docx":
        from docx import Document
        import io

        document = Document(io.BytesIO(content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        text = "\n".join(paragraphs)
    else:
        raise ValueError("Unsupported file type.")

    text = " ".join(text.split())
    if not text:
        raise ValueError("No readable text could be extracted from the file.")
    return text
