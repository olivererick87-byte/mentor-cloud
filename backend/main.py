"""API HTTP do Mentor Cloud."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

from . import auth
from . import db
from . import engine
from . import llm as llm_client

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

app = FastAPI(title="Mentor Cloud", version="1.1.0", docs_url=None, redoc_url=None)
app.add_middleware(auth.AuthMiddleware)
app.add_middleware(
    SessionMiddleware,
    secret_key=auth.secret_key(),
    same_site="lax",
    https_only=auth.in_cloud(),
    max_age=60 * 60 * 24 * 30,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LLMConfig(BaseModel):
    provider: str = "openai"
    api_key: str = ""
    model: str = ""


class ChatIn(BaseModel):
    message: str = ""
    ui_response: dict | None = None
    llm: LLMConfig | None = None


class ProgressIn(BaseModel):
    topic_id: str
    status: str = Field(pattern="^(pendente|em desenvolvimento|dominado)$")
    notes: str = ""


class EvidenceIn(BaseModel):
    topic_id: str | None = None
    kind: str = "note"
    content: str


class LLMTestIn(BaseModel):
    provider: str
    api_key: str
    model: str = ""


class LoginIn(BaseModel):
    password: str


class ImportIn(BaseModel):
    backup: dict


@app.on_event("startup")
def _startup() -> None:
    db.init_db()
    engine.bootstrap()


@app.get("/api/health")
def health() -> dict:
    ping = db.ping_db()
    return {
        "ok": ping.get("ok", False),
        "name": "Mentor Cloud",
        "db": ping.get("driver"),
        "auth_required": auth.auth_required(),
    }


@app.get("/api/session")
def session_info(request: Request) -> dict:
    return {
        "auth_required": auth.auth_required(),
        "authenticated": (not auth.auth_required()) or bool(request.session.get("auth")),
    }


@app.post("/api/login")
def login(body: LoginIn, request: Request) -> dict:
    if not auth.auth_required():
        request.session["auth"] = True
        return {"ok": True, "authenticated": True}
    if not auth.check_password(body.password or ""):
        raise HTTPException(status_code=401, detail="Senha incorreta.")
    request.session["auth"] = True
    return {"ok": True, "authenticated": True}


@app.post("/api/logout")
def logout(request: Request) -> dict:
    request.session.clear()
    return {"ok": True}


@app.get("/api/bootstrap")
def bootstrap() -> dict:
    return engine.bootstrap()


@app.get("/api/state")
def state() -> dict:
    return engine.student_context_for_api()


@app.post("/api/chat")
def chat(body: ChatIn) -> dict:
    llm_cfg = body.llm.model_dump() if body.llm and body.llm.api_key else None
    try:
        return engine.handle_chat(body.message, body.ui_response, llm_cfg)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/progress")
def progress(body: ProgressIn) -> dict:
    topics = {t["id"]: t for t in db.list_topics()}
    t = topics.get(body.topic_id)
    if not t:
        raise HTTPException(status_code=404, detail="Tópico não encontrado")
    db.upsert_topic(body.topic_id, t["name"], t["domain"], body.status, body.notes or t.get("notes") or "")
    return {"ok": True, "state": engine.student_context_for_api()}


@app.post("/api/evidence")
def evidence(body: EvidenceIn) -> dict:
    if not body.content.strip():
        raise HTTPException(status_code=400, detail="Evidência vazia")
    db.add_evidence(body.topic_id, body.kind, body.content.strip())
    return {"ok": True}


@app.post("/api/llm/test")
def llm_test(body: LLMTestIn) -> dict:
    return llm_client.test_connection(body.provider, body.api_key, body.model or None)


@app.post("/api/reset")
def reset() -> dict:
    db.reset_all()
    return engine.bootstrap()


@app.get("/api/export")
def export_backup() -> JSONResponse:
    data = db.export_backup()
    return JSONResponse(
        data,
        headers={"Content-Disposition": "attachment; filename=mentor-cloud-backup.json"},
    )


@app.post("/api/import")
def import_backup(body: ImportIn) -> dict:
    try:
        db.import_backup(body.backup)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return engine.bootstrap()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


if FRONTEND.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")
    app.mount("/css", StaticFiles(directory=FRONTEND / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND / "js"), name="js")
