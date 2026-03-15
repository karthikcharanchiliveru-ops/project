"""
PDF text extraction service.
Uses pdfplumber as the primary extractor (pure Python, no compilation needed).
Falls back to pypdf if pdfplumber is unavailable.
Both work on Python 3.14+ and require no C++ compiler or Visual Studio.
"""
from typing import Tuple
 
 
def extract_text_from_pdf(pdf_path: str) -> Tuple[str, int]:
    """
    Extract all text from a PDF file.
 
    Returns:
        (extracted_text, page_count)
    """
    try:
        import pdfplumber
        return _extract_with_pdfplumber(pdf_path)
    except ImportError:
        pass
 
    try:
        import pypdf
        return _extract_with_pypdf(pdf_path)
    except ImportError:
        pass
 
    raise RuntimeError(
        "No PDF extraction library found.\n"
        "Run:  pip install pdfplumber\n"
        "  or: pip install pypdf"
    )
 
 
def _extract_with_pdfplumber(pdf_path: str) -> Tuple[str, int]:
    import pdfplumber
    texts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        page_count = len(pdf.pages)
    return "\n".join(texts).strip(), page_count
 
 
def _extract_with_pypdf(pdf_path: str) -> Tuple[str, int]:
    from pypdf import PdfReader
    reader = PdfReader(pdf_path)
    texts = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            texts.append(text)
    return "\n".join(texts).strip(), len(reader.pages)
 