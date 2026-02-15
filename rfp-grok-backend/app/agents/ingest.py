from docling.document_converter import DocumentConverter

def extract_text_from_pdf(file_path: str) -> str:
    """
    Docling: PDF -> DoclingDocument -> Markdown -> text
    Uses layout-aware conversion (reading order, tables, etc.).
    """
    converter = DocumentConverter()
    doc = converter.convert(file_path).document

    # Docling quickstart shows exporting to Markdown
    md = doc.export_to_markdown()
    return (md or "").strip()

def basic_metadata_from_text(text: str) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    title = lines[0][:120] if lines else "Unknown RFP"

    deadline = "Unknown"
    for l in lines[:300]:
        low = l.lower()
        if "deadline" in low or "due date" in low or "submission" in low:
            deadline = l[:160]
            break

    return {
        "title": title,
        "client": "Unknown",
        "deadline": deadline,
        "submission_format": "Unknown (PDF/Portal/Email)",
        "summary_bullets": []
    }

