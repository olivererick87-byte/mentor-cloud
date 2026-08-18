"""Persistência SQLite (local) ou PostgreSQL (Render/Railway/Neon)."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    select,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parent.parent
_lock = threading.Lock()
_engine: Engine | None = None

metadata = MetaData()

settings_table = Table(
    "settings",
    metadata,
    Column("key", String(120), primary_key=True),
    Column("value", Text, nullable=False),
)

messages_table = Table(
    "messages",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("role", String(20), nullable=False),
    Column("content", Text, nullable=False),
    Column("ui_json", Text),
    Column("created_at", String(40), nullable=False),
)

topics_table = Table(
    "topics",
    metadata,
    Column("id", String(80), primary_key=True),
    Column("name", String(200), nullable=False),
    Column("domain", String(40), nullable=False),
    Column("status", String(40), nullable=False, default="pendente"),
    Column("notes", Text, default=""),
    Column("updated_at", String(40), nullable=False),
)

evidence_table = Table(
    "evidence",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("topic_id", String(80)),
    Column("kind", String(40), nullable=False),
    Column("content", Text, nullable=False),
    Column("created_at", String(40), nullable=False),
)

plan_table = Table(
    "plan_weeks",
    metadata,
    Column("week", Integer, primary_key=True),
    Column("payload", Text, nullable=False),
    Column("status", String(40), nullable=False, default="pendente"),
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_url(url: str) -> str:
    url = (url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql+psycopg://"):
        pass
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def database_url() -> str:
    raw = os.environ.get("DATABASE_URL", "").strip()
    if raw:
        return _normalize_url(raw)
    data_dir = Path(os.environ.get("DATA_DIR") or (ROOT / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return "sqlite:///" + str((data_dir / "mentor.db").resolve())


def get_engine() -> Engine:
    global _engine
    if _engine is not None:
        return _engine
    url = database_url()
    kwargs: dict[str, Any] = {"pool_pre_ping": True, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    _engine = create_engine(url, **kwargs)
    return _engine


def using_postgres() -> bool:
    return database_url().startswith("postgresql")


def init_db() -> None:
    with _lock:
        metadata.create_all(get_engine())


def get_setting(key: str, default: Any = None) -> Any:
    init_db()
    with get_engine().begin() as conn:
        row = conn.execute(select(settings_table.c.value).where(settings_table.c.key == key)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row[0])
    except json.JSONDecodeError:
        return row[0]


def set_setting(key: str, value: Any) -> None:
    init_db()
    payload = json.dumps(value, ensure_ascii=False)
    with _lock:
        eng = get_engine()
        with eng.begin() as conn:
            existing = conn.execute(
                select(settings_table.c.key).where(settings_table.c.key == key)
            ).fetchone()
            if existing:
                conn.execute(
                    settings_table.update().where(settings_table.c.key == key).values(value=payload)
                )
            else:
                conn.execute(settings_table.insert().values(key=key, value=payload))


def default_state() -> dict:
    return {
        "welcomed": False,
        "diagnostic_complete": False,
        "diagnostic_index": 0,
        "diagnostic_answers": [],
        "domain_scores": {},
        "mode": "idle",
        "available_minutes": None,
        "energy": None,
        "session_date": None,
        "asked_time_today": False,
        "current_lesson": None,
        "current_lab": None,
        "current_incident": None,
        "interview": None,
        "current_week": 1,
        "sessions_completed": 0,
        "hours_logged": 0,
        "last_topic": None,
        "awaiting": None,
        "review_buffer": None,
        "incident_history": [],
        "pending_command": None,
    }


def get_state() -> dict:
    state = default_state()
    stored = get_setting("student_state")
    if isinstance(stored, dict):
        state.update(stored)
    return state


def save_state(state: dict) -> None:
    set_setting("student_state", state)


def add_message(role: str, content: str, ui: dict | None = None) -> dict:
    init_db()
    created = _now()
    ui_json = json.dumps(ui, ensure_ascii=False) if ui else None
    with _lock:
        with get_engine().begin() as conn:
            result = conn.execute(
                messages_table.insert().values(
                    role=role, content=content, ui_json=ui_json, created_at=created
                )
            )
            mid = result.inserted_primary_key[0]
    return {"id": mid, "role": role, "content": content, "ui": ui, "created_at": created}


def list_messages(limit: int = 400) -> list[dict]:
    init_db()
    with get_engine().begin() as conn:
        rows = conn.execute(
            select(messages_table).order_by(messages_table.c.id.asc()).limit(limit)
        ).mappings().all()
    out = []
    for r in rows:
        ui = None
        if r["ui_json"]:
            try:
                ui = json.loads(r["ui_json"])
            except json.JSONDecodeError:
                ui = None
        out.append(
            {
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "ui": ui,
                "created_at": r["created_at"],
            }
        )
    return out


def recent_transcript(max_messages: int = 24) -> list[dict]:
    msgs = list_messages()
    return [{"role": m["role"], "content": m["content"]} for m in msgs[-max_messages:]]


def upsert_topic(topic_id: str, name: str, domain: str, status: str | None = None, notes: str | None = None) -> None:
    init_db()
    now = _now()
    with _lock:
        with get_engine().begin() as conn:
            row = conn.execute(
                select(topics_table.c.id, topics_table.c.status, topics_table.c.notes).where(
                    topics_table.c.id == topic_id
                )
            ).mappings().fetchone()
            if row:
                conn.execute(
                    topics_table.update()
                    .where(topics_table.c.id == topic_id)
                    .values(
                        name=name,
                        domain=domain,
                        status=status or row["status"],
                        notes=notes if notes is not None else row["notes"],
                        updated_at=now,
                    )
                )
            else:
                conn.execute(
                    topics_table.insert().values(
                        id=topic_id,
                        name=name,
                        domain=domain,
                        status=status or "pendente",
                        notes=notes or "",
                        updated_at=now,
                    )
                )


def list_topics() -> list[dict]:
    init_db()
    with get_engine().begin() as conn:
        rows = conn.execute(select(topics_table).order_by(topics_table.c.name.asc())).mappings().all()
    return [dict(r) for r in rows]


def add_evidence(topic_id: str | None, kind: str, content: str) -> None:
    init_db()
    with _lock:
        with get_engine().begin() as conn:
            conn.execute(
                evidence_table.insert().values(
                    topic_id=topic_id, kind=kind, content=content, created_at=_now()
                )
            )


def list_evidence(limit: int = 50) -> list[dict]:
    init_db()
    with get_engine().begin() as conn:
        rows = conn.execute(
            select(evidence_table).order_by(evidence_table.c.id.desc()).limit(limit)
        ).mappings().all()
    return [dict(r) for r in rows]


def save_plan(plan: list[dict]) -> None:
    init_db()
    with _lock:
        with get_engine().begin() as conn:
            conn.execute(delete(plan_table))
            for w in plan:
                conn.execute(
                    plan_table.insert().values(
                        week=w["week"],
                        payload=json.dumps(w, ensure_ascii=False),
                        status="pendente",
                    )
                )


def get_plan() -> list[dict]:
    init_db()
    with get_engine().begin() as conn:
        rows = conn.execute(select(plan_table).order_by(plan_table.c.week.asc())).mappings().all()
    out = []
    for r in rows:
        item = json.loads(r["payload"])
        item["status"] = r["status"]
        out.append(item)
    return out


def set_week_status(week: int, status: str) -> None:
    init_db()
    with _lock:
        with get_engine().begin() as conn:
            conn.execute(plan_table.update().where(plan_table.c.week == week).values(status=status))


def reset_all() -> None:
    init_db()
    with _lock:
        with get_engine().begin() as conn:
            conn.execute(delete(messages_table))
            conn.execute(delete(topics_table))
            conn.execute(delete(evidence_table))
            conn.execute(delete(plan_table))
            conn.execute(delete(settings_table))


def export_backup() -> dict:
    init_db()
    return {
        "version": 1,
        "exported_at": _now(),
        "state": get_state(),
        "messages": list_messages(2000),
        "topics": list_topics(),
        "evidence": list_evidence(500),
        "plan": get_plan(),
    }


def import_backup(payload: dict) -> None:
    """Substitui os dados atuais pelo backup. Use com cuidado."""
    if not isinstance(payload, dict):
        raise ValueError("Backup inválido")
    reset_all()
    for t in payload.get("topics") or []:
        upsert_topic(t["id"], t["name"], t["domain"], t.get("status"), t.get("notes"))
    plan = payload.get("plan") or []
    if plan:
        save_plan(plan)
        for w in plan:
            if w.get("status"):
                set_week_status(w["week"], w["status"])
    for e in reversed(payload.get("evidence") or []):
        add_evidence(e.get("topic_id"), e.get("kind") or "note", e.get("content") or "")
    for m in payload.get("messages") or []:
        add_message(m.get("role") or "assistant", m.get("content") or "", m.get("ui"))
    if payload.get("state"):
        save_state(payload["state"])


def ping_db() -> dict:
    init_db()
    try:
        with get_engine().begin() as conn:
            conn.execute(select(1))
        return {"ok": True, "driver": "postgres" if using_postgres() else "sqlite"}
    except SQLAlchemyError as exc:
        return {"ok": False, "error": str(exc)}
