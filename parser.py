"""
Resume & Job Description Parser
Handles PDF and DOCX file extraction.
"""

import fitz  # PyMuPDF
from docx import Document
from pathlib import Path


def extract_text_from_pdf(filepath: str) -> str:
    """Extract plain text from a PDF file."""
    doc = fitz.open(filepath)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text.strip()


def extract_text_from_docx(filepath: str) -> str:
    """Extract plain text from a Word (.docx) file."""
    doc = Document(filepath)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs).strip()


def extract_text(filepath: str) -> str:
    """
    Auto-detect file type and extract text.
    Supports: .pdf, .docx, .txt
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return extract_text_from_pdf(filepath)
    elif suffix == ".docx":
        return extract_text_from_docx(filepath)
    elif suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="replace").strip()
    else:
        raise ValueError(f"Unsupported file type: {suffix}. Use .pdf, .docx, or .txt")


def load_resumes(folder: str) -> dict[str, str]:
    """
    Load all resumes from a folder.
    Returns: {filename: extracted_text}
    """
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    resumes = {}
    supported = {".pdf", ".docx", ".txt"}

    for file in sorted(folder_path.iterdir()):
        if file.suffix.lower() in supported:
            try:
                text = extract_text(str(file))
                if text:
                    resumes[file.name] = text
            except Exception as e:
                print(f"  [Warning] Could not parse {file.name}: {e}")

    return resumes