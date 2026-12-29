"""Document loading and text extraction for PDF, DOCX, TXT, and exported Google Docs."""

import hashlib
from pathlib import Path
from typing import Dict, Optional, Union

from charset_normalizer import from_bytes
from docx import Document
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def compute_content_hash(file_path: Path) -> str:
    """Compute SHA-256 hash of a file's raw bytes."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            hasher.update(block)
    return hasher.hexdigest()


def extract_pdf(file_path: Path) -> str:
    """Extract text from a PDF file.

    Raises:
        ValueError: if the PDF is encrypted or unreadable.
    """
    try:
        reader = PdfReader(str(file_path))
    except Exception as exc:
        raise ValueError(f"Corrupt or unreadable PDF: {exc}") from exc

    if reader.is_encrypted:
        raise ValueError("PDF is encrypted and cannot be extracted without a password")

    pages = []
    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
        except Exception as exc:
            raise ValueError(f"Failed reading PDF page: {exc}") from exc
        if page_text.strip():
            pages.append(page_text)

    return "\n\n".join(pages)


def extract_docx(file_path: Path) -> str:
    """Extract paragraph and table text from a DOCX file."""
    try:
        document = Document(str(file_path))
    except Exception as exc:
        raise ValueError(f"Corrupt or unreadable DOCX: {exc}") from exc

    blocks = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            blocks.append(paragraph.text.strip())

    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.replace("|", "").strip():
                blocks.append(row_text)

    return "\n".join(blocks)


def extract_txt(file_path: Path) -> str:
    """Extract text from TXT/MD files with automatic encoding fallback."""
    raw = file_path.read_bytes()
    if not raw:
        return ""

    for encoding in ("utf-8-sig", "utf-8"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue

    detected = from_bytes(raw).best()
    if detected is not None:
        return str(detected)

    return raw.decode("latin-1", errors="replace")


def load_document(
    file_path: Union[str, Path],
    root_folder: Union[str, Path],
    *,
    source: str = "local",
    doc_id: Optional[str] = None,
    file_name: Optional[str] = None,
    folder: Optional[str] = None,
    modified_time: Optional[str] = None,
    extra_metadata: Optional[Dict] = None,
) -> Optional[Dict]:
    """Identify file type, extract text, and attach standardized metadata.

    Returns None for unsupported file types.
    Raises ValueError for empty, encrypted, corrupt, or scanned-without-OCR documents.
    """
    path = Path(file_path)
    root = Path(root_folder)
    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        return None

    if extension == ".pdf":
        text = extract_pdf(path)
    elif extension == ".docx":
        text = extract_docx(path)
    else:
        text = extract_txt(path)

    if not text.strip():
        if extension == ".pdf":
            raise ValueError("Document contains no extractable text (possibly scanned image PDF; OCR required)")
        raise ValueError("Document contains no extractable text")

    try:
        rel_path = path.relative_to(root).as_posix()
        rel_parent = path.relative_to(root).parent.as_posix()
        if rel_parent == ".":
            rel_parent = ""
    except ValueError:
        rel_path = path.name
        rel_parent = ""

    resolved_folder = folder if folder is not None else rel_parent
    content_hash = compute_content_hash(path)

    document = {
        "doc_id": doc_id or rel_path,
        "file_name": file_name or path.name,
        "source": source,
        "file_type": extension,
        "folder": resolved_folder,
        "path": rel_path,
        "content_hash": content_hash,
        "modified_time": modified_time or "",
        "text": text.strip(),
    }

    if extra_metadata:
        document.update(extra_metadata)

    return document
