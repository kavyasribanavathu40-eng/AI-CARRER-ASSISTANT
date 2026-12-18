from docx import Document

from backend.services.document_service import extract_text


def test_txt_extraction():
    text = extract_text("resume.txt", b"Python developer\nFastAPI experience")
    assert "Python developer" in text
    assert "FastAPI" in text


def test_docx_extraction(tmp_path):
    document = Document()
    document.add_paragraph("Python developer")
    document.add_paragraph("SQL and Docker experience")
    path = tmp_path / "test_resume.docx"
    document.save(path)
    with open(path, "rb") as file:
        content = file.read()
    text = extract_text(path, content)
    assert "Python developer" in text
    assert "Docker" in text
