from io import BytesIO
from pypdf import PdfReader

def extract_resume_text(pdf_bytes: bytes) -> str:
    """Extract text from a text-based PDF. Scanned PDFs need OCR and are not supported yet."""
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        if reader.is_encrypted:
            raise ValueError("This PDF is password-protected. Please upload an unlocked PDF.")
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Could not read this PDF: {exc}") from exc
