import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

load_dotenv()

from . import db, llm  # noqa: E402  (import after env is loaded)

MAX_UPLOAD_BYTES = 1_000_000  # 1 MB


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="AI Starter", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=MAX_UPLOAD_BYTES)


class QuestionIn(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_mode": llm.mode()}


@app.get("/api/notes")
def list_notes():
    return db.list_notes()


@app.post("/api/notes", status_code=201)
def create_note(note: NoteIn):
    return db.create_note(note.title.strip(), note.content)


@app.post("/api/notes/upload", status_code=201)
async def upload_note(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".txt"):
        raise HTTPException(400, "Only .txt files are supported")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 1 MB")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(400, "File must be UTF-8 text")
    if not text.strip():
        raise HTTPException(400, "File is empty")
    return db.create_note(file.filename[:200], text)


@app.get("/api/notes/{note_id}")
def get_note(note_id: int):
    note = db.get_note(note_id)
    if not note:
        raise HTTPException(404, "Note not found")
    return note


@app.delete("/api/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    if not db.delete_note(note_id):
        raise HTTPException(404, "Note not found")


@app.post("/api/notes/{note_id}/summarize")
def summarize_note(note_id: int):
    note = db.get_note(note_id)
    if not note:
        raise HTTPException(404, "Note not found")
    try:
        return llm.summarize(note["content"])
    except llm.LLMError as e:
        raise HTTPException(502, str(e))


@app.post("/api/notes/{note_id}/ask")
def ask_note(note_id: int, body: QuestionIn):
    note = db.get_note(note_id)
    if not note:
        raise HTTPException(404, "Note not found")
    try:
        return llm.answer_question(note["content"], body.question)
    except llm.LLMError as e:
        raise HTTPException(502, str(e))


# Serve the built frontend from the same service in production (one deploy, no CORS).
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        return FileResponse(DIST / "index.html")
