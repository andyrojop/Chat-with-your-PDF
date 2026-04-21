from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.config import UPLOADS_DIR
from app.rag_service import RAGService
from app.schemas import AskRequest, AskResponse, RetrievedChunk


app = FastAPI(title="Chat with your PDF API")
rag = RAGService()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos PDF.")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4()}-{file.filename}"
    file_path = UPLOADS_DIR / filename
    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    file_path.write_bytes(content)
    try:
        chunks, pages = rag.process_pdf(str(file_path))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error procesando PDF: {exc}") from exc

    # Limita tamaño de la respuesta JSON en PDFs muy largos
    max_chars_per_page = 48_000
    max_total_chars = 750_000
    trimmed: list[dict] = []
    total_chars = 0
    preview_truncated = False

    for p in pages:
        text = (p.get("content") or "").strip()
        if len(text) > max_chars_per_page:
            text = text[:max_chars_per_page]
            preview_truncated = True
        if total_chars >= max_total_chars:
            preview_truncated = True
            break
        space_left = max_total_chars - total_chars
        if len(text) > space_left:
            if space_left > 0:
                trimmed.append(
                    {"page": p["page"], "content": text[:space_left], "truncated": True}
                )
            preview_truncated = True
            break
        trimmed.append({"page": p["page"], "content": text})
        total_chars += len(text)

    if len(trimmed) < len(pages):
        preview_truncated = True

    return {
        "message": "PDF procesado correctamente.",
        "filename": filename,
        "chunks_indexed": chunks,
        "page_count": len(pages),
        "pages": trimmed,
        "preview_truncated": preview_truncated,
    }


@app.post("/ask", response_model=AskResponse)
def ask_question(payload: AskRequest) -> AskResponse:
    try:
        answer, retrieved = rag.answer(payload.question, payload.top_k)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error interno: {exc}") from exc

    return AskResponse(
        answer=answer,
        retrieved_chunks=[
            RetrievedChunk(content=item.content, score=item.score) for item in retrieved
        ],
    )
