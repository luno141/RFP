import os
import uuid
import json
from fastapi import Query
from app.kb.vector_store import ingest_rfp_text, search_kb
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.kb.chunking import chunk_text
from app.config import settings
from app.schemas import PipelineResult, RFPMetadata
from app.agents.ingest import extract_text_from_pdf, basic_metadata_from_text
from app.agents.requirements_llm import extract_requirements_llm
from app.agents.mapping_llm import load_services, map_requirements_llm
from app.agents.pricing_llm import load_rate_card, estimate_pricing_llm
from app.agents.proposal_llm import generate_proposal_markdown

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(__file__)
SERVICES_PATH = os.path.join(BASE_DIR, "data", "services.json")
RATE_PATH = os.path.join(BASE_DIR, "data", "rate_card.json")
CASE_PATH = os.path.join(BASE_DIR, "data", "case_studies.json")

@app.get("/health")
def health():
    return {"ok": True, "model": settings.XAI_MODEL, "base_url": settings.XAI_BASE_URL}

@app.post("/kb/ingest")
async def kb_ingest(file: UploadFile = File(...)):
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Upload a PDF.")

    os.makedirs("tmp", exist_ok=True)
    tmp_path = os.path.join("tmp", f"{uuid.uuid4()}.pdf")

    with open(tmp_path, "wb") as f:
        f.write(await file.read())

    try:
        text = extract_text_from_pdf(tmp_path)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from PDF.")

        rfp_id = str(uuid.uuid4())
        result = ingest_rfp_text(rfp_id=rfp_id, filename=file.filename, text=text)
        if not result.get("ok"):
            raise HTTPException(status_code=400, detail=result.get("error", "Ingest failed"))
        return result
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@app.get("/kb/search")
def kb_search(q: str = Query(...), top_k: int = 5, rfp_id: str | None = None):
    results = search_kb(q, top_k=top_k, rfp_id=rfp_id)
    return {"query": q, "top_k": top_k, "results": results}
@app.post("/kb/chunks")
async def kb_chunks(
    file: UploadFile = File(...),
    chunk_size: int = 1200,
    overlap: int = 200,
    max_preview: int = 5,
):
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Upload a PDF.")

    os.makedirs("tmp", exist_ok=True)
    tmp_path = os.path.join("tmp", f"{uuid.uuid4()}.pdf")

    with open(tmp_path, "wb") as f:
        f.write(await file.read())

    try:
        text = extract_text_from_pdf(tmp_path)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from PDF.")

        from app.kb.chunking import chunk_text
        chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)

        preview = [
            {
                "i": i,
                "chars": len(chunks[i]),
                "preview": chunks[i][:300]
            }
            for i in range(min(max_preview, len(chunks)))
        ]

        return {
            "total_chars": len(text),
            "total_chunks": len(chunks),
            "chunk_size": chunk_size,
            "overlap": overlap,
            "preview": preview
        }
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

@app.post("/pipeline", response_model=PipelineResult)
async def pipeline(file: UploadFile = File(...)):
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Upload a PDF for MVP.")

    os.makedirs("tmp", exist_ok=True)
    tmp_path = os.path.join("tmp", f"{uuid.uuid4()}.pdf")

    with open(tmp_path, "wb") as f:
        f.write(await file.read())

    try:
        text = extract_text_from_pdf(tmp_path)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from PDF.")

        metadata = RFPMetadata(**basic_metadata_from_text(text))

        requirements = extract_requirements_llm(text)

        services = load_services(SERVICES_PATH)
        mapping = map_requirements_llm(requirements, services)

        rate_card = load_rate_card(RATE_PATH)
        pricing = estimate_pricing_llm(requirements, mapping, rate_card)

        with open(CASE_PATH, "r", encoding="utf-8") as f:
            case_studies = json.load(f)

        proposal_md = generate_proposal_markdown(metadata, requirements, mapping, pricing, case_studies)

        return PipelineResult(
            metadata=metadata,
            requirements=requirements,
            mapping=mapping,
            pricing=pricing,
            proposal_markdown=proposal_md,
        )
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

@app.post("/kb/chunks")
async def kb_chunks(
    file: UploadFile = File(...),
    chunk_size: int = 1200,
    overlap: int = 200,
    max_preview: int = 5,
):
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Upload a PDF.")

    os.makedirs("tmp", exist_ok=True)
    tmp_path = os.path.join("tmp", f"{uuid.uuid4()}.pdf")

    with open(tmp_path, "wb") as f:
        f.write(await file.read())

    try:
        text = extract_text_from_pdf(tmp_path)
        if not text:
            raise HTTPException(status_code=400, detail="No text extracted")

        chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)

        preview = []
        for i in range(min(len(chunks), max_preview)):
            preview.append({
                "chunk_index": i,
                "length": len(chunks[i]),
                "preview": chunks[i][:300]
            })

        return {
            "total_chunks": len(chunks),
            "total_text_length": len(text),
            "chunk_size": chunk_size,
            "overlap": overlap,
            "preview": preview
        }

    finally:
        try:
            os.remove(tmp_path)
        except:
            pass
