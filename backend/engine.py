"""Motor local do Mentor Cloud — fluxos, comandos e conteúdo estruturado."""

from __future__ import annotations

import random
import re
import unicodedata
from datetime import date

from . import db
from .content.diagnostic import (
    QUESTIONS,
    compute_domain_scores,
    diagnostic_summary,
    get_question,
    score_answer,
)
from .content.incidents import INCIDENTS, get_incident
from .content.interview import BEHAVIORAL, PITCH_EN, PITCH_PT, TECHNICAL
from .content.labs import LABS, list_labs, resolve_lab
from .content.lessons import LESSONS, list_lessons, resolve_lesson
from .content.plan import DEFAULT_TOPICS, build_plan, plan_markdown, week_schedule
from .content.prompts import STUDENT_NAME, build_system_prompt
from . import llm as llm_client


def fold(text: str) -> str:
    text = (text or "").strip().lower()
    nfd = unicodedata.normalize("NFD", text)
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn")


def bootstrap() -> dict:
    db.init_db()
    _ensure_topics()
    state = db.get_state()
    messages = db.list_messages()
    if not messages and not state.get("welcomed"):
        msg = _welcome()
        state["welcomed"] = True
        state["mode"] = "awaiting_start"
        state["awaiting"] = "start"
        db.save_state(state)
        db.add_message("assistant", msg["content"], msg.get("ui"))
        messages = db.list_messages()
    return {"state": _public_state(state), "messages": messages}


def handle_chat(message: str, ui_response: dict | None, llm_config: dict | None) -> dict:
    db.init_db()
    _ensure_topics()
    state = db.get_state()
    user_text = (message or "").strip()

    if ui_response:
        label = _label_for_ui(ui_response)
        stored = user_text or label
        db.add_message("user", stored)
        reply = _route_ui(state, ui_response, user_text)
    else:
        if not user_text:
            return {"ok": False, "error": "Mensagem vazia."}
        db.add_message("user", user_text)
        reply = _route_text(state, user_text)

    db.save_state(state)

    content = reply["content"]
    ui = reply.get("ui")
    used_llm = False
    llm_note = None

    if llm_config and llm_config.get("api_key") and reply.get("allow_llm", True):
        try:
            content = _maybe_llm(state, user_text or "", content, llm_config)
            used_llm = True
        except Exception as exc:  # noqa: BLE001
            llm_note = f"A API não respondeu ({exc}). Usei o motor local."
            content = reply["content"]
            if llm_note:
                content = content + f"\n\n> {llm_note}"

    saved = db.add_message("assistant", content, ui)
    return {
        "ok": True,
        "message": saved,
        "state": _public_state(state),
        "used_llm": used_llm,
    }


def _public_state(state: dict) -> dict:
    plan = db.get_plan()
    topics = db.list_topics()
    return {
        "welcomed": state.get("welcomed"),
        "diagnostic_complete": state.get("diagnostic_complete"),
        "domain_scores": state.get("domain_scores") or {},
        "mode": state.get("mode"),
        "current_week": state.get("current_week", 1),
        "sessions_completed": state.get("sessions_completed", 0),
        "hours_logged": state.get("hours_logged", 0),
        "last_topic": state.get("last_topic"),
        "energy": state.get("energy"),
        "available_minutes": state.get("available_minutes"),
        "topics": topics,
        "plan": plan,
        "lessons": list_lessons(),
        "labs": list_labs(),
        "evidence": db.list_evidence(12),
        "awaiting": state.get("awaiting"),
        "incident": bool(state.get("current_incident")),
        "interview": bool(state.get("interview")),
    }


def _ensure_topics() -> None:
    existing = {t["id"] for t in db.list_topics()}
    if existing:
        return
    for t in DEFAULT_TOPICS:
        db.upsert_topic(t["id"], t["name"], t["domain"], "pendente")


def _welcome() -> dict:
    text = f"""# Olá, {STUDENT_NAME.split()[0]}. Eu sou o Mentor Cloud.

Minha missão é te devolver ao mercado de tecnologia com um caminho honesto: primeiro **Cloud Support Engineer**, sem fechar a porta para Cloud Engineer, TAM Cloud, Integration/Solutions Engineer ou Solutions Architect.

Não vou tratar o seu cargo anterior como prova de conhecimento. Quase 10 anos em Service Desk, suporte, TAM, logs, REST/SOAP, SFTP, SQL e Python **são vantagem** — e vamos *usar* isso. Mas o plano nasce do que você demonstrar daqui pra frente.

## Como eu trabalho
- Explico simples, depois aprofundo.
- ~30% teoria, ~70% laboratório.
- Troubleshooting em 8 passos: sintomas → escopo → evidências → hipóteses → testes → causa-raiz → correção → prevenção.
- Não entrego a resposta pronta do exercício. Peço a sua hipótese.
- Nenhum secret no Git. MFA, menor privilégio, destroy no fim do lab.
- Inglês técnico entra devagar: vocabulário, docs, tickets.
- Tópico só vira “dominado” com explicação + evidência prática.

## Comandos
- `Planejar minha semana`
- `Aula sobre [tema]`
- `Laboratório de [tema]`
- `Me dê um incidente`
- `Revisar meu projeto`
- `Simular entrevista`
- `Revisar meu currículo`
- `Status`

Também aceito pergunta solta (“o que é um security group?”, “por que 403 no S3?”).

## Híbrido
Eu já funciono **sem chave de API**, com o currículo inteiro aqui dentro. Se você colar uma chave (OpenAI, Anthropic ou Gemini) em **Configurações**, o chat fica mais livre — a chave fica só no seu navegador.

---

Antes do diagnóstico de 20 perguntas curtas: como está o terreno hoje?"""
    return {
        "content": text,
        "ui": {
            "kind": "choices",
            "id": "start",
            "allow_custom": True,
            "options": [
                {"id": "diag-60-media", "label": "Começar o diagnóstico · 1h · energia ok"},
                {"id": "diag-30-baixa", "label": "Diagnóstico curto · 30 min · energia baixa"},
                {"id": "diag-120-alta", "label": "Tenho 2h+ · energia alta · vamos"},
                {"id": "comandos", "label": "Quero ver temas e comandos primeiro"},
            ],
        },
        "allow_llm": False,
    }


def _label_for_ui(ui_response: dict) -> str:
    return ui_response.get("label") or ui_response.get("option_id") or "(escolha)"


def _route_ui(state: dict, ui: dict, extra_text: str) -> dict:
    uid = ui.get("id") or ""
    opt = ui.get("option_id") or ""
    if uid == "start":
        return _handle_start(state, opt)
    if uid.startswith("diag_"):
        return _handle_diag_answer(state, uid.replace("diag_", ""), opt)
    if uid == "time_energy":
        return _apply_time_energy(state, opt)
    if uid == "incident_action":
        return _incident_action(state, opt)
    if uid == "interview_next":
        return _interview_action(state, opt, extra_text)
    if uid == "week_hours":
        return _plan_week_with_hours(state, opt)
    if uid == "lesson_pick":
        lesson = resolve_lesson(opt)
        if lesson:
            return _start_lesson(state, lesson)
        return {"content": "Não achei essa aula. Tente `Aula sobre linux` ou `Status`."}
    if uid == "lab_pick":
        lab = resolve_lab(opt)
        if lab:
            return _start_lab(state, lab)
        return {"content": "Não achei esse laboratório. Tente `Laboratório de s3`."}
    return _route_text(state, extra_text or opt)


def _handle_start(state: dict, opt: str) -> dict:
    mapping = {
        "diag-60-media": (60, "media"),
        "diag-30-baixa": (30, "baixa"),
        "diag-120-alta": (120, "alta"),
    }
    if opt == "comandos":
        state["mode"] = "idle"
        state["awaiting"] = None
        return {"content": _help_catalog(), "allow_llm": False}
    if opt in mapping:
        minutes, energy = mapping[opt]
        state["available_minutes"] = minutes
        state["energy"] = energy
        _mark_session_open(state)
        return _start_diagnostic(state)
    return _start_diagnostic(state)


def _help_catalog() -> str:
    lessons = "\n".join(f"- `{l['id']}` — {l['title']}" for l in list_lessons())
    labs = "\n".join(f"- `{l['id']}` — {l['title']} · {l['cost']}" for l in list_labs())
    return f"""## Temas e comandos

Escreva naturalmente ou use um comando. Exemplos: `Aula sobre IAM`, `Laboratório de vpc`, `Me dê um incidente`.

### Aulas
{lessons}

### Laboratórios
{labs}

Quando quiser, diga **começar diagnóstico** — são 20 perguntas objetivas e depois o plano de 12 semanas.

Lembrete de segurança: nunca cole access key, senha ou `.pem` aqui. Se colar, considere o secret comprometido e rotacione."""


def _route_text(state: dict, text: str) -> dict:
    t = fold(text)

    if _looks_like_secret(text):
        return {
            "content": (
                "## Pare. Isso parece credencial.\n\n"
                "Não armazeno chaves de nuvem de propósito, mas **trate o que você colou como vazado**.\n"
                "1. Inative/rotacione a key agora no IAM.\n"
                "2. Não commite. Se já foi para o GitHub, considere o histórico contaminado.\n"
                "3. Cole aqui só a *descrição* do erro, com account id se quiser — nunca o secret.\n\n"
                "Quando estiver seguro, me diga o sintoma (status code, request id, horário UTC)."
            ),
            "allow_llm": False,
        }

    if state.get("mode") == "diagnostic" and not state.get("diagnostic_complete"):
        letter = _letter_from_text(text)
        if letter:
            q = get_question(int(state.get("diagnostic_index") or 0))
            if q:
                return _handle_diag_answer(state, q["id"], letter)
        if any(k in t for k in ("cancelar", "parar diagnostico", "parar o diagnostico")):
            state["mode"] = "idle"
            state["awaiting"] = None
            return {"content": "Diagnóstico pausado. Quando quiser, diga `começar diagnóstico`.", "allow_llm": False}
        return {
            "content": "Estamos no diagnóstico. Escolha uma alternativa nos botões — é mais rápido e o score fica limpo. Se preferir, escreva a letra (a, b, c ou d).",
            "ui": _diag_ui(state),
            "allow_llm": False,
        }

    cmd = _parse_command(t, text)
    if cmd:
        return _dispatch_command(state, cmd, text)

    awaiting = state.get("awaiting")
    if awaiting == "start" and any(k in t for k in ("diag", "comecar", "começar", "vamos", "pronto")):
        return _start_diagnostic(state)
    if awaiting == "project":
        return _review_project(state, text)
    if awaiting == "cv":
        return _review_cv(state, text)
    if awaiting == "evidence":
        return _capture_evidence(state, text)
    if awaiting == "interview_answer":
        return _interview_receive(state, text)
    if awaiting == "incident_hyp":
        return _incident_receive(state, text)
    if awaiting == "lesson_quiz":
        return _lesson_quiz_receive(state, text)
    if awaiting == "time_energy":
        return _parse_time_energy_text(state, text)

    if state.get("current_incident") and not (state.get("current_incident") or {}).get("revealed"):
        return _incident_receive(state, text)

    if state.get("interview") and state.get("awaiting") == "interview_answer":
        return _interview_receive(state, text)

    return _freeform(state, text)


def _parse_command(t: str, original: str) -> dict | None:
    if t in ("status", "meu status", "progresso"):
        return {"name": "status"}
    if t.startswith("planejar"):
        return {"name": "plan_week"}
    if "incidente" in t and any(k in t for k in ("me de", "me dê", "gera", "simula", "ticket", "de um", "novo")):
        return {"name": "incident"}
    if t in ("me de um incidente", "me dê um incidente", "incidente"):
        return {"name": "incident"}
    if "simular entrevista" in t or t.startswith("entrevista") or "mock interview" in t:
        return {"name": "interview"}
    if "revisar meu projeto" in t or t.startswith("revisar projeto"):
        return {"name": "project"}
    if "curriculo" in t or "curriculum" in t or "cv" == t or t.startswith("revisar meu curr"):
        return {"name": "cv"}
    if t.startswith("laboratorio") or t.startswith("laboratório") or t.startswith("lab "):
        theme = _after_keyword(original, ["laboratório de", "laboratorio de", "lab de", "laboratório", "laboratorio", "lab"])
        return {"name": "lab", "theme": theme}
    if t.startswith("aula") or t.startswith("me ensina") or t.startswith("ensinar"):
        theme = _after_keyword(original, ["aula sobre", "aula de", "aula", "me ensina", "ensina"])
        return {"name": "lesson", "theme": theme}
    if "comecar diagnostico" in t or "começar diagnostico" in t or "comecar o diagnostico" in t:
        return {"name": "diagnostic"}
    if t in ("ajuda", "help", "comandos", "o que voce faz", "o que você faz"):
        return {"name": "help"}
    if t in ("dica", "hint", "me da uma dica", "me dê uma dica"):
        return {"name": "hint"}
    if "revelar" in t and "causa" in t:
        return {"name": "reveal"}
    return None


def _after_keyword(text: str, keys: list[str]) -> str:
    low = fold(text)
    orig = text.strip()
    for k in keys:
        kf = fold(k)
        if low.startswith(kf):
            # slice original by length approximation
            return orig[len(k) :].strip(" :-—")
        idx = low.find(kf)
        if idx == 0:
            return orig[len(k) :].strip(" :-—")
    # fallback: last words
    parts = orig.split(" ", 2)
    return parts[-1] if parts else orig


def _dispatch_command(state: dict, cmd: dict, original: str) -> dict:
    name = cmd["name"]
    if name == "help":
        return {"content": _help_catalog(), "allow_llm": False}
    if name == "status":
        return {"content": _status_md(state), "allow_llm": False}
    if name == "diagnostic":
        return _start_diagnostic(state)
    if name == "plan_week":
        return _ask_week_hours(state)
    if name == "lesson":
        theme = cmd.get("theme") or ""
        lesson = resolve_lesson(theme)
        if not lesson:
            return {
                "content": "Qual aula? Escolha um tema ou escreva `Aula sobre iam`.",
                "ui": {
                    "kind": "choices",
                    "id": "lesson_pick",
                    "options": [
                        {"id": l["id"], "label": l["title"]} for l in list_lessons()[:8]
                    ],
                },
                "allow_llm": False,
            }
        return _maybe_ask_time_then(state, lambda: _start_lesson(state, lesson))
    if name == "lab":
        theme = cmd.get("theme") or ""
        lab = resolve_lab(theme)
        if not lab:
            return {
                "content": "Qual laboratório?",
                "ui": {
                    "kind": "choices",
                    "id": "lab_pick",
                    "options": [{"id": l["id"], "label": l["title"]} for l in list_labs()],
                },
                "allow_llm": False,
            }
        return _maybe_ask_time_then(state, lambda: _start_lab(state, lab))
    if name == "incident":
        return _maybe_ask_time_then(state, lambda: _start_incident(state))
    if name == "hint":
        return _incident_action(state, "hint")
    if name == "reveal":
        return _incident_action(state, "reveal")
    if name == "interview":
        return _maybe_ask_time_then(state, lambda: _start_interview(state))
    if name == "project":
        state["awaiting"] = "project"
        state["mode"] = "project"
        return {
            "content": (
                "## Revisão de projeto\n\n"
                "Cole o README, o diagrama em texto e, se quiser, trechos de código **sem secrets**. "
                "Eu avalio arquitetura, segurança, documentação, custo, testes, troubleshooting e como isso vira STAR.\n\n"
                "Se ainda não existe projeto, diga `Laboratório de git` e começamos o repo."
            )
        }
    if name == "cv":
        state["awaiting"] = "cv"
        state["mode"] = "cv"
        return {
            "content": (
                "## Revisão de currículo\n\n"
                "Cole **(1) o currículo atual** e **(2) o texto da vaga**. "
                "Eu adapto ênfase e linguagem **sem inventar experiência**. "
                "Se não tiver vaga, cole só o CV e eu devolvo uma versão voltada a Cloud Support Engineer."
            )
        }
    return _freeform(state, original)


def _maybe_ask_time_then(state: dict, action) -> dict:
    today = date.today().isoformat()
    if state.get("session_date") != today or not state.get("asked_time_today"):
        state["pending_command"] = "RESUME"
        state["_resume"] = True
        # store action name via awaiting
        state["awaiting"] = "time_energy"
        state["mode"] = "awaiting_time"
        # We cannot pickle the lambda. Callers should set pending.
        # Instead: just ask and the next message continues idle... 
        # Simpler: ask time inline only as a prefix if missing, but still start.
        # Better UX: ask time first with buttons, stash what they wanted.
    # We'll stash by inspecting stack... actually set pending_action string before calling this.
    return action()


def _mark_session_open(state: dict) -> None:
    today = date.today().isoformat()
    state["session_date"] = today
    state["asked_time_today"] = True


def _apply_time_energy(state: dict, opt: str) -> dict:
    # opt like "60-media"
    parts = (opt or "").split("-")
    try:
        state["available_minutes"] = int(parts[0])
    except (ValueError, IndexError):
        state["available_minutes"] = 60
    state["energy"] = parts[1] if len(parts) > 1 else "media"
    _mark_session_open(state)
    pending = state.get("pending_command")
    state["pending_command"] = None
    state["awaiting"] = None
    if pending == "lesson" and state.get("current_lesson"):
        lesson = resolve_lesson(state["current_lesson"])
        return _start_lesson(state, lesson) if lesson else _freeform(state, "continuar")
    if pending == "lab" and state.get("current_lab"):
        lab = resolve_lab(state["current_lab"])
        return _start_lab(state, lab) if lab else _freeform(state, "continuar")
    if pending == "incident":
        return _start_incident(state)
    if pending == "interview":
        return _start_interview(state)
    if pending == "plan":
        return _plan_week_with_hours(state, str(max(11, (state["available_minutes"] or 60) // 5)))
    return {
        "content": (
            f"Anotado: **{state['available_minutes']} min**, energia **{state['energy']}**. "
            "O que você quer: `Aula sobre …`, `Laboratório de …`, `Me dê um incidente` ou `Status`?"
        )
    }


def _parse_time_energy_text(state: dict, text: str) -> dict:
    t = fold(text)
    minutes = 60
    energy = "media"
    if "30" in t or "meia" in t:
        minutes = 30
    elif "2h" in t or "120" in t or "duas" in t:
        minutes = 120
    elif "3h" in t or "180" in t:
        minutes = 180
    elif "hora" in t or "60" in t:
        minutes = 60
    if "baixa" in t or "cansad" in t:
        energy = "baixa"
    elif "alta" in t or "disposto" in t or "focado" in t:
        energy = "alta"
    return _apply_time_energy(state, f"{minutes}-{energy}")


def _ask_week_hours(state: dict) -> dict:
    if not state.get("diagnostic_complete"):
        return {
            "content": "Antes de planejar a semana com precisão, o diagnóstico de 20 perguntas muda a carga. Quer começar agora?",
            "ui": {
                "kind": "choices",
                "id": "start",
                "options": [
                    {"id": "diag-60-media", "label": "Fazer o diagnóstico agora"},
                    {"id": "comandos", "label": "Ver temas primeiro"},
                ],
            },
            "allow_llm": False,
        }
    state["awaiting"] = None
    return {
        "content": "Quantas horas reais você tem **nesta** semana (11–15 é o alvo, mas a vida acontece)?",
        "ui": {
            "kind": "choices",
            "id": "week_hours",
            "options": [
                {"id": "11", "label": "11 h — semana apertada"},
                {"id": "13", "label": "13 h — padrão"},
                {"id": "15", "label": "15 h — semana cheia"},
                {"id": "8", "label": "8 h — modo sobrevivência"},
            ],
        },
        "allow_llm": False,
    }


def _plan_week_with_hours(state: dict, opt: str) -> dict:
    try:
        hours = int(str(opt).split()[0])
    except ValueError:
        hours = 13
    hours = max(6, min(18, hours))
    plan = db.get_plan() or build_plan(state.get("domain_scores"))
    week_n = int(state.get("current_week") or 1)
    week = next((w for w in plan if w["week"] == week_n), plan[0] if plan else None)
    if not week:
        plan = build_plan(state.get("domain_scores"))
        db.save_plan(plan)
        week = plan[0]
    md = week_schedule(week, hours)
    md += (
        f"\n\nEnergia recente: **{state.get('energy') or 'não informada'}**. "
        "Se estiver baixa, priorize o lab menor e o quiz — não a teoria longa.\n"
        f"Próximo passo imediato: `Aula sobre {week['lessons'][0]}` ou `Laboratório de {week['labs'][0]}`."
    )
    return {"content": md, "allow_llm": False}


# ---------- diagnóstico ----------

def _start_diagnostic(state: dict) -> dict:
    state["mode"] = "diagnostic"
    state["diagnostic_complete"] = False
    state["diagnostic_index"] = 0
    state["diagnostic_answers"] = []
    state["awaiting"] = "diagnostic"
    q = get_question(0)
    return {
        "content": (
            "## Diagnóstico inicial\n\n"
            "20 perguntas curtas. Não é prova de emprego — é para eu **não presumir** o que você sabe. "
            "Se não souber, escolha a opção honesta. Chute consciente também ensina.\n\n"
            f"**1/{len(QUESTIONS)}** · {q['prompt']}"
        ),
        "ui": _question_to_ui(q),
        "allow_llm": False,
    }


def _question_to_ui(q: dict) -> dict:
    return {
        "kind": "choices",
        "id": f"diag_{q['id']}",
        "options": [{"id": o["id"], "label": f"{o['id'].upper()}) {o['label']}"} for o in q["options"]],
    }


def _diag_ui(state: dict) -> dict | None:
    q = get_question(int(state.get("diagnostic_index") or 0))
    return _question_to_ui(q) if q else None


def _handle_diag_answer(state: dict, question_id: str, option_id: str) -> dict:
    # allow answering by letter if index drifted
    idx = int(state.get("diagnostic_index") or 0)
    q = get_question(idx)
    if not q:
        return _finish_diagnostic(state)
    if q["id"] != question_id:
        # try find
        for i, cand in enumerate(QUESTIONS):
            if cand["id"] == question_id:
                q = cand
                idx = i
                break
    option_id = (option_id or "").lower()
    if option_id.startswith("diag_"):
        option_id = option_id[-1]
    # ui option ids are a/b/c/d; label clicks may send "a) ..."
    if option_id and option_id[0] in "abcd":
        option_id = option_id[0]
    sc = score_answer(q, option_id)
    answers = list(state.get("diagnostic_answers") or [])
    answers.append({"question_id": q["id"], "option_id": option_id, "score": sc})
    state["diagnostic_answers"] = answers
    idx += 1
    state["diagnostic_index"] = idx
    nxt = get_question(idx)
    if not nxt:
        return _finish_diagnostic(state)
    return {
        "content": f"**{idx + 1}/{len(QUESTIONS)}** · {nxt['prompt']}",
        "ui": _question_to_ui(nxt),
        "allow_llm": False,
    }


def _letter_from_text(text: str) -> str | None:
    t = fold(text).strip()
    if t in ("a", "b", "c", "d"):
        return t
    m = re.match(r"^([abcd])[\).:-]", t)
    return m.group(1) if m else None


def _finish_diagnostic(state: dict) -> dict:
    scores = compute_domain_scores(state.get("diagnostic_answers") or [])
    state["domain_scores"] = scores
    state["diagnostic_complete"] = True
    state["mode"] = "idle"
    state["awaiting"] = None
    state["current_week"] = 1
    plan = build_plan(scores)
    db.save_plan(plan)
    _apply_scores_to_topics(scores)
    summary = diagnostic_summary(scores)
    plan_md = plan_markdown(plan, scores)
    body = (
        f"{summary}\n\n{plan_md}\n\n"
        "---\n\n"
        f"Erick, a partir daqui cada sessão pede tempo e energia, faz 3 perguntas de revisão, "
        f"declara um objetivo e te joga no lab. Sem atalho de ‘li o artigo então dominei’.\n\n"
        "Escolha o primeiro movimento."
    )
    return {
        "content": body,
        "ui": {
            "kind": "choices",
            "id": "lesson_pick",
            "options": [
                {"id": "linux-fundamentos", "label": "Aula: Linux e Bash"},
                {"id": "redes-tcp-dns", "label": "Aula: Redes e DNS"},
                {"id": "git-github", "label": "Aula: Git e portfólio"},
            ],
        },
        "allow_llm": False,
    }


def _apply_scores_to_topics(scores: dict) -> None:
    mapping = {
        "linux": "linux",
        "redes": "redes",
        "http": "http",
        "git": "git",
        "python": "python",
        "sql": "sql",
        "seguranca": "seguranca",
        "containers": "containers",
        "aws": "aws-fundamentos",
        "ops": "observabilidade",
    }
    names = {t["id"]: t for t in DEFAULT_TOPICS}
    for domain, topic_id in mapping.items():
        score = scores.get(domain, 0)
        status = "pendente"
        note = f"Diagnóstico {score}/100."
        if score >= 75:
            status = "em desenvolvimento"
            note += " Base demonstrada — falta laboratório para dominar."
        elif score >= 40:
            status = "em desenvolvimento"
            note += " Trilha padrão."
        else:
            note += " Vamos construir do zero com lab."
        meta = names.get(topic_id, {"name": topic_id, "domain": domain})
        db.upsert_topic(topic_id, meta["name"], meta["domain"], status, note)


# ---------- aulas ----------

def _review_block(state: dict, domain: str | None) -> str:
    pool = []
    for lesson in LESSONS.values():
        if domain and lesson.get("domain") != domain:
            # still allow some mix
            pass
        for item in lesson.get("review") or []:
            pool.append(item)
    if not pool:
        return ""
    # prefer related
    related = []
    for lesson in LESSONS.values():
        if lesson.get("domain") == domain:
            related.extend(lesson.get("review") or [])
    use = related if len(related) >= 3 else pool
    picks = random.sample(use, k=min(3, len(use)))
    state["review_buffer"] = picks
    lines = ["### Revisão espaçada (responda depois, na sua, sem google se aguentar)", ""]
    for i, p in enumerate(picks, 1):
        lines.append(f"{i}. {p['q']}")
    lines.append("")
    lines.append("Não precisa acertar 3/3 para seguir. Precisa tentar.")
    return "\n".join(lines)


def _start_lesson(state: dict, lesson: dict) -> dict:
    state["mode"] = "lesson"
    state["current_lesson"] = lesson["id"]
    state["last_topic"] = lesson["id"]
    state["awaiting"] = "lesson_quiz"
    _mark_topic_active(lesson.get("domain", ""), lesson["title"])
    minutes = state.get("available_minutes") or 60
    energy = state.get("energy") or "não informada"
    trim = energy == "baixa" or minutes <= 30
    review = _review_block(state, lesson.get("domain"))
    vocab = ", ".join(f"**{en}** ({pt})" for en, pt in lesson.get("vocab") or [])
    deep = lesson["deep"] if not trim else (
        lesson["deep"][:700] + "\n\n*(Energia/tempo baixos: cortei o fundo. Peça `aprofundar` se sobrar gás.)*"
    )
    content = f"""## Objetivo desta sessão
{lesson["objective"]}

Tempo declarado: **{minutes} min** · energia **{energy}**.

{review}

---

### 1. Em uma frase humana
{lesson["simple"]}

### 2. Ponte com a sua experiência
{lesson["bridge"]}

### 3. Um nível mais fundo
{deep}

### Vocabulário
{vocab}

### Documentação
Valide detalhes atuais aqui antes de executar qualquer coisa cobrada: {lesson.get("docs")}

---

### Atividade prática (~70%)
{lesson["activity"]}

### Falha para diagnosticar
{lesson["failure"]}

**Não me peça o gabarito ainda.** Responda:
1. as 3 perguntas de revisão
2. sua hipótese da falha
3. o que você vai produzir de evidência

Quando terminar, cole as respostas. Eu avalio e atualizo o progresso.

### STAR (para o currículo depois)
{lesson.get("star")}
"""
    return {"content": content}


def _lesson_quiz_receive(state: dict, text: str) -> dict:
    t = fold(text)
    if t in ("aprofundar", "mais fundo", "continua"):
        lesson = resolve_lesson(state.get("current_lesson") or "")
        if lesson:
            return {"content": f"### Aprofundamento\n\n{lesson['deep']}\n\nAgora volte à falha e me dê a hipótese."}
    lesson_id = state.get("current_lesson")
    lesson = resolve_lesson(lesson_id or "")
    db.add_evidence(lesson.get("domain") if lesson else None, "lesson-response", text[:4000])
    quiz = (lesson or {}).get("quiz") or []
    review = state.get("review_buffer") or []
    feedback = [
        "## O que eu vi na sua resposta",
        "",
        "Vou ser direto: se a hipótese só repete o enunciado, ainda não é hipótese. "
        "Hipótese tem *causa possível + como testar*.",
        "",
    ]
    if review:
        feedback.append("### Gabarito da revisão (agora sim)")
        for i, p in enumerate(review, 1):
            feedback.append(f"{i}. {p['q']} → **{p['a']}**")
        feedback.append("")
    if quiz:
        feedback.append("### Para cravar o tópico, responda também (curto):")
        for q in quiz:
            feedback.append(f"- {q}")
        feedback.append("")
    feedback.append(
        "Marquei o tópico como **em desenvolvimento**. "
        "Só vai para *dominado* quando chegar evidência de lab (saída de comando, URL de PR, destroy feito)."
    )
    feedback.append("")
    feedback.append("Próximo: `Laboratório de " + (lesson_id or "linux") + "` ou `Status`.")
    if lesson:
        _mark_topic_active(lesson.get("domain", ""), lesson["title"], status="em desenvolvimento")
    state["awaiting"] = None
    state["mode"] = "idle"
    state["sessions_completed"] = int(state.get("sessions_completed") or 0) + 1
    return {"content": "\n".join(feedback)}


def _mark_topic_active(domain: str, title: str, status: str = "em desenvolvimento") -> None:
    # map domain to default topic id if possible
    id_map = {t["domain"]: t["id"] for t in DEFAULT_TOPICS}
    # last wins; refine
    id_map = {}
    for t in DEFAULT_TOPICS:
        id_map.setdefault(t["domain"], t["id"])
    topic_id = id_map.get(domain, domain or "carreira")
    meta = next((t for t in DEFAULT_TOPICS if t["id"] == topic_id), None)
    name = meta["name"] if meta else title
    db.upsert_topic(topic_id, name, domain or "ops", status, f"Última sessão: {title}")


# ---------- labs ----------

def _start_lab(state: dict, lab: dict) -> dict:
    state["mode"] = "lab"
    state["current_lab"] = lab["id"]
    state["last_topic"] = lab["id"]
    state["awaiting"] = "evidence"
    _mark_topic_active(lab.get("domain", ""), lab["title"])
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(lab["steps"], 1))
    val = "\n".join(f"- {v}" for v in lab["validation"])
    fails = "\n".join(f"- {f}" for f in lab["failures"])
    clean = "\n".join(f"- {c}" for c in lab["cleanup"])
    sec = "\n".join(f"- {s}" for s in lab["security"])
    prereq = "\n".join(f"- {p}" for p in lab["prereqs"])
    iac = lab.get("iac")
    iac_txt = f"\n**IaC:** {iac}\n" if iac else "\n"
    content = f"""## {lab["title"]}

**Objetivo:** {lab["objective"]}

| | |
|---|---|
| Duração | ~{lab["duration_min"]} min |
| Custo | {lab["cost"]} |
| Free tier | {"sim, se seguir o roteiro" if lab.get("free_tier") else "não contar com isso"} |

### Arquitetura
{lab["architecture"]}

### Pré-requisitos
{prereq}

Confira nomes de serviço, limites e preço na documentação oficial **do dia** antes de criar recurso: {lab.get("docs")}

### Passos
{steps}

### Validação (você me mostra)
{val}

### Falhas simuladas
{fails}

Não me peça o procedimento completo da falha. Me diga o sintoma observado e a hipótese.

### Limpeza (faz parte do lab)
{clean}

### Segurança
{sec}
{iac_txt}
Quando terminar (ou travar), cole evidências: comandos, trechos de saída, o que destruiu. **Sem keys.**
"""
    return {"content": content}


def _capture_evidence(state: dict, text: str) -> dict:
    lab_id = state.get("current_lab")
    db.add_evidence(lab_id, "lab", text[:5000])
    t = fold(text)
    thin = len(text) < 80
    lines = ["## Avaliação da evidência", ""]
    if thin:
        lines.append(
            "Isso está curto demais para eu promover o tópico. "
            "Me mande: comando, recorte da saída, o que você destruiu, e uma frase de causa da falha simulada."
        )
        return {"content": "\n".join(lines)}
    lines.append("Recebi o relato. Critério que eu uso:")
    lines.append("1. Tem objetivo claro? 2. Tem validação? 3. Teve falha pensada? 4. Houve cleanup? 5. Vazou secret?")
    if any(k in t for k in ("destroy", "delete", "apaguei", "removi", "terminate")):
        lines.append("- Cleanup: **mencionado**. Bom.")
    else:
        lines.append("- Cleanup: **não vi**. Se havia recurso AWS, volte e destrua hoje. Lab sem destroy é dívida.")
    if any(k in t for k in ("accessdenied", "403", "falha", "erro", "hypothesis", "hipotese", "hipótese")):
        lines.append("- Diagnóstico: há cheiro de hipótese. Isso é o que um Cloud Support escreve no ticket.")
    lines.append("")
    lines.append(
        "Atualizei o tópico para *em desenvolvimento* com evidência anexada. "
        "Para *dominado*, quero que você explique o lab em 8 linhas, como num handoff de turno."
    )
    lines.append("")
    lines.append("Quer transformar isso em STAR agora? Responda com `STAR deste lab`.")
    state["awaiting"] = None
    state["mode"] = "idle"
    state["sessions_completed"] = int(state.get("sessions_completed") or 0) + 1
    if lab_id:
        lab = resolve_lab(lab_id)
        if lab:
            _mark_topic_active(lab.get("domain", ""), lab["title"], "em desenvolvimento")
    return {"content": "\n".join(lines)}


# ---------- incidentes ----------

def _start_incident(state: dict) -> dict:
    used = set(state.get("incident_history") or [])
    pool = [i for i in INCIDENTS if i["id"] not in used] or list(INCIDENTS)
    inc = random.choice(pool)
    hist = list(state.get("incident_history") or [])
    hist.append(inc["id"])
    state["incident_history"] = hist[-20:]
    state["current_incident"] = {
        "id": inc["id"],
        "hints_used": 0,
        "turns": 0,
        "revealed": False,
    }
    state["mode"] = "incident"
    state["awaiting"] = "incident_hyp"
    state["last_topic"] = inc["id"]
    content = f"""## Ticket recebido · {inc["severity"]} · {inc["service"]}
### {inc["title"]}

{inc["ticket"]}

---

Eu sou o sistema / o cliente agora. **A causa-raiz não vem neste turno.**

Use o método:
1. Sintomas  
2. Escopo (o que falta perguntar?)  
3. Evidências que você pediria  
4. 2 ou 3 hipóteses testáveis  
5. O primeiro teste

Pode responder em PT. Se quiser treinar inglês, peça `responder em inglês`.

Comandos no incidente: `dica` · `revelar causa` (só depois de tentar)."""
    return {
        "content": content,
        "ui": {
            "kind": "choices",
            "id": "incident_action",
            "options": [
                {"id": "hint", "label": "Quero uma dica (não a causa)"},
                {"id": "english", "label": "Mostre uma resposta boa em inglês"},
                {"id": "reveal", "label": "Revelar causa (desisto deste)"},
            ],
        },
    }


def _incident_action(state: dict, opt: str) -> dict:
    cur = state.get("current_incident")
    if not cur:
        return _start_incident(state)
    inc = get_incident(incident_id=cur["id"])
    if not inc:
        return _start_incident(state)
    if opt == "hint":
        hints = inc["hints"]
        n = int(cur.get("hints_used") or 0)
        if n >= len(hints):
            return {"content": "Acabaram as dicas parciais. Feche suas hipóteses ou peça `revelar causa`."}
        cur["hints_used"] = n + 1
        state["current_incident"] = cur
        return {
            "content": f"**Dica {n + 1}/{len(hints)}** — ainda não é a causa.\n\n{hints[n]}\n\nVolte com hipóteses."
        }
    if opt == "english":
        return {
            "content": (
                "### Modelo de primeira resposta ao cliente (EN)\n\n"
                f"{inc['english_reply']}\n\n"
                "Note: empatia curta, escopo, próximo passo, sem causa inventada. "
                "Agora escreva a **sua** versão."
            )
        }
    if opt == "reveal":
        return _reveal_incident(state, inc, forced=True)
    return _incident_receive(state, opt)


def _incident_receive(state: dict, text: str) -> dict:
    cur = state.get("current_incident")
    if not cur:
        return _start_incident(state)
    inc = get_incident(incident_id=cur["id"])
    t = fold(text)
    if "dica" in t or t == "hint":
        return _incident_action(state, "hint")
    if "revelar" in t:
        return _incident_action(state, "reveal")
    if "ingles" in t or "inglês" in t or "english" in t:
        return _incident_action(state, "english")
    cur["turns"] = int(cur.get("turns") or 0) + 1
    state["current_incident"] = cur
    db.add_evidence(inc["id"] if inc else None, "incident", text[:4000])

    quality = 0
    markers = [
        "hipotese",
        "hipótese",
        "hypothesis",
        "sg",
        "nacl",
        "kms",
        "iam",
        "cloudtrail",
        "dns",
        "timeout",
        "escopo",
        "evidenc",
        "role",
        "subnet",
        "nat",
        "cert",
        "acm",
        "request id",
    ]
    for m in markers:
        if m in t:
            quality += 1
    if len(text) > 180:
        quality += 1

    lines = ["Recebi. Vou responder como o caso evolui — **ainda sem causa-raiz**.", ""]
    if quality < 2:
        lines.append(
            "Sua mensagem ainda está genérica. Falta **escopo** ou **teste**. "
            "Ex.: ‘quero o ARN da role da task e o CloudTrail de PutBucketEncryption às 06:12 UTC’, não ‘verifica a permissão’."
        )
    else:
        lines.append(
            "Boa direção: você está pedindo evidência, não chutando restart. "
            "Isso é Cloud Support de verdade."
        )
        # give a customer-like partial fact, still not the cause
        facts = (inc or {}).get("customer_facts") or []
        extra = facts[min(cur["turns"] - 1, len(facts) - 1)] if facts else None
        if extra:
            lines.append(f"\n**Atualização do cliente:** {extra}")
        if cur["turns"] >= 2:
            lines.append(
                f"\nPerguntas que um bom analista faria: "
                + "; ".join((inc or {}).get("good_questions") or [])
            )

    if cur["turns"] >= 3 and quality >= 3:
        lines.append(
            "\nVocê já investigou o suficiente para tentarmos fechar. "
            "Escreva a causa-raiz que **você** defende. Depois peça `revelar causa` para comparar."
        )
    else:
        lines.append("\nPróximo: mais uma hipótese testável, ou `dica`.")
    return {"content": "\n".join(lines)}


def _reveal_incident(state: dict, inc: dict, forced: bool = False) -> dict:
    cur = state.get("current_incident") or {}
    cur["revealed"] = True
    state["current_incident"] = cur
    state["awaiting"] = None
    state["mode"] = "idle"
    state["sessions_completed"] = int(state.get("sessions_completed") or 0) + 1
    _mark_topic_active("ops", inc["title"], "em desenvolvimento")
    warn = "Você pediu a causa cedo. Na entrevista, isso seria um ponto fraco — anote o método, não só o spoiler.\n\n" if forced and cur.get("turns", 0) < 2 else ""
    return {
        "content": f"""{warn}## Causa-raiz · {inc["title"]}

{inc["hidden_cause"]}

### Iscas que existiam de propósito
{chr(10).join("- " + r for r in inc.get("red_herrings") or [])}

### Resolução e prevenção
{inc["resolution"]}

### Resposta em inglês (modelo)
{inc["english_reply"]}

---
Transforme em STAR de 6 linhas se quiser. Ou peça outro: `Me dê um incidente`.
""",
        "allow_llm": False,
    }


# ---------- entrevista ----------

def _start_interview(state: dict) -> dict:
    tech = random.sample(TECHNICAL, k=3)
    beh = random.sample(BEHAVIORAL, k=2)
    queue = [{"kind": "behavioral", **beh[0]}, {"kind": "technical", **tech[0]},
             {"kind": "technical", **tech[1]}, {"kind": "behavioral", **beh[1]},
             {"kind": "technical", **tech[2]}]
    state["interview"] = {"queue": queue, "index": 0, "answers": []}
    state["mode"] = "interview"
    state["awaiting"] = "interview_answer"
    first = queue[0]
    return {
        "content": f"""## Simulação de entrevista — Cloud Support Engineer

Vou ser justo e um pouco seco, como um painel de verdade. 5 perguntas (comportamental + técnica).
Não invente AWS que você não fez. Usar o histórico de suporte/TAM/integrações é desejável.

Pitch de referência (não leia na entrevista; fale com as suas palavras):

> {PITCH_PT}

> {PITCH_EN}

---

**Pergunta 1/5** · _{first['kind']}_

{first['q']}
""",
        "allow_llm": True,
    }


def _interview_action(state: dict, opt: str, extra: str) -> dict:
    if opt == "stop":
        state["interview"] = None
        state["awaiting"] = None
        state["mode"] = "idle"
        return {"content": "Entrevista encerrada. Quando quiser, `Simular entrevista` de novo."}
    return _interview_receive(state, extra or opt)


def _interview_receive(state: dict, text: str) -> dict:
    iv = state.get("interview")
    if not iv:
        return _start_interview(state)
    queue = iv["queue"]
    idx = int(iv["index"])
    if idx >= len(queue):
        return _finish_interview(state)
    current = queue[idx]
    iv["answers"] = list(iv.get("answers") or []) + [{"q": current["q"], "a": text, "kind": current["kind"]}]
    feedback = _grade_interview_answer(current, text)
    idx += 1
    iv["index"] = idx
    state["interview"] = iv
    if idx >= len(queue):
        tail = _finish_interview(state)
        return {"content": feedback + "\n\n---\n\n" + tail["content"]}
    nxt = queue[idx]
    state["awaiting"] = "interview_answer"
    return {
        "content": (
            f"{feedback}\n\n---\n\n**Pergunta {idx + 1}/5** · _{nxt['kind']}_\n\n{nxt['q']}"
        )
    }


def _grade_interview_answer(item: dict, answer: str) -> str:
    t = fold(answer)
    looks = item.get("look_for") or []
    hits = []
    # rough keyword overlap
    for look in looks:
        tokens = [fold(w) for w in re.split(r"[^a-zA-Z0-9áéíóúãõç]+", look) if len(w) > 3]
        if any(tok in t for tok in tokens):
            hits.append(look)
    thin = len(answer.strip()) < 80
    invented = any(p in t for p in ("sou senior aws", "arquiteto ha 5 anos", "certificado professional"))
    lines = ["### Feedback imediato"]
    if thin:
        lines.append("- Curto demais. Em painel, complete STAR ou o método de troubleshooting.")
    if invented:
        lines.append("- Cuidado: isso soou a experiência que o seu histórico **não** sustenta. Recolha.")
    if hits:
        lines.append("- Cobriu: " + "; ".join(hits) + ".")
    missing = [x for x in looks if x not in hits]
    if missing:
        lines.append("- Eu cobraria ainda: " + "; ".join(missing[:3]) + ".")
    if item.get("sample"):
        lines.append(f"- Direção forte (não é gabarito único): {item['sample']}")
    if item.get("coach"):
        lines.append(f"- Coach: {item['coach']}")
    if "star" in (item.get("q") or "").lower() or item.get("kind") == "behavioral":
        if not any(k in t for k in ("situacao", "situação", "quando", "resultado", "consegui", "impacto")):
            lines.append("- Faltou cheiro de STAR (situação + sua ação + resultado).")
    return "\n".join(lines)


def _finish_interview(state: dict) -> dict:
    iv = state.get("interview") or {}
    n = len(iv.get("answers") or [])
    state["interview"] = None
    state["awaiting"] = None
    state["mode"] = "idle"
    state["sessions_completed"] = int(state.get("sessions_completed") or 0) + 1
    db.add_evidence("carreira", "interview", f"{n} respostas nesta sessão")
    db.upsert_topic("carreira", "Portfólio, currículo e entrevista", "ops", "em desenvolvimento", "Mock realizado")
    return {
        "content": f"""## Encerramento do mock

Você respondeu **{n}** perguntas. Três hábitos que contratam Cloud Support:

1. **Pedir o dado que falta** antes de opinar.
2. **Separar camadas** (DNS / TCP / TLS / app / IAM).
3. **Não inflar o currículo** — laboratório é laboratório, TAM é TAM, e os dois somam.

Pratique o pitch em voz alta (PT e EN). Grave 90 segundos. Depois cole a transcrição que eu reviso.

Comandos: `Simular entrevista` · `Revisar meu currículo` · `Status`.
"""
    }


# ---------- projeto e currículo ----------

def _review_project(state: dict, text: str) -> dict:
    state["awaiting"] = None
    state["mode"] = "idle"
    db.add_evidence("carreira", "project-review", text[:5000])
    t = fold(text)
    checks = [
        ("README em português", any(k in t for k in ("readme", "objetivo", "como rodar", "arquitetura"))),
        ("Resumo em inglês", any(k in t for k in ("overview", "this project", "english", "summary"))),
        ("Segurança mencionada", any(k in t for k in ("iam", "mfa", "secret", "least", "privileg", "gitignore"))),
        ("Custo / cleanup", any(k in t for k in ("destroy", "custo", "free tier", "budget", "cleanup"))),
        ("Troubleshooting", any(k in t for k in ("troubleshoot", "runbook", "403", "falha", "incidente"))),
        ("Diagrama", any(k in t for k in ("diagrama", "vpc", "→", "->", "cliente", "arquitetura"))),
    ]
    lines = ["## Revisão de projeto (rubrica de portfólio)", ""]
    score = 0
    for name, ok in checks:
        mark = "OK" if ok else "FALTA"
        if ok:
            score += 1
        lines.append(f"- [{mark}] {name}")
    lines.append(f"\n**{score}/6** sinais encontrados no texto. Isso não é nota de escola — é o que o recrutador sente em 60 segundos.")
    lines.append("")
    lines.append("### O que um projeto Cloud Support precisa ter")
    lines.append("1. README PT + resumo EN")
    lines.append("2. Diagrama e decisões (por que SSM, por que sem NAT)")
    lines.append("3. Como implantar e como destruir")
    lines.append("4. Testes / validação e evidências")
    lines.append("5. Custo real ou estimado")
    lines.append("6. Segurança (sem key, MFA, menor privilégio)")
    lines.append("7. Troubleshooting e lições aprendidas")
    lines.append("8. STAR de 6–8 linhas para LinkedIn")
    lines.append("")
    if score < 4:
        lines.append("Ainda está mais 'anotação de estudo' do que portfólio. Não tem problema — é o próximo increment.")
    else:
        lines.append("Já dá para mostrar. Agora endureça segurança e o teardown.")
    lines.append("\nNão inventei nada que você não escreveu. Se quiser, cole o README de novo depois do patch.")
    return {"content": "\n".join(lines)}


def _review_cv(state: dict, text: str) -> dict:
    state["awaiting"] = None
    state["mode"] = "idle"
    db.add_evidence("carreira", "cv", text[:5000])
    t = fold(text)
    lines = [
        "## Revisão de currículo — Cloud Support (sem inventar)",
        "",
        "### Como eu reposicionaria o que você JÁ tem",
        "- **Headline:** Technical Support / TAM → Cloud Support Engineer (em transição) · AWS · troubleshooting · integrações",
        "- **Resumo (4 linhas):** anos de atendimento + análise de log + REST/SOAP/SFTP + SQL/Python + dono de cliente. Objetivo: Cloud Support AWS. FATEC GTI (previsão dez/2026).",
        "- **Experiência:** reescreva bullets com verbo + problema + ação + efeito. Tire ‘responsável por atender chamados’.",
        "- **Gap / marketplaces:** uma linha honesta — atividade atual + estudo estruturado de cloud. Não esconda; não peça desculpas.",
        "- **Projetos:** labs com link GitHub, stack, o problema que o lab ensina, teardown.",
        "- **Não escreva:** ‘especialista AWS’, ‘arquiteto’, certificações que não tem, métricas que não pode defender.",
        "",
    ]
    if "aws" not in t:
        lines.append("- No texto colado, AWS quase não aparece — ok se ainda não fez lab. Aí o portfólio precisa aparecer já na primeira página.")
    if any(k in t for k in ("especialista", "expert", "guru", "ninja")):
        lines.append("- Remova adjetivo inflado. Painel técnico detesta isso.")
    if "star" not in t and "resultado" not in t and "%" not in text:
        lines.append("- Pouco resultado mensurável. Se não há %, use efeito concreto (reduziu idas e voltas, desbloqueou go-live).")
    lines.append("")
    lines.append("### Ordem sugerida para uma vaga de Cloud Support")
    lines.append("1. Resumo  2. Skills (Linux, redes, HTTP, AWS labs, Python, SQL, inglês intermediário)  3. Projetos cloud  4. Experiência TI  5. Formação")
    lines.append("")
    lines.append("Cole uma vaga específica se ainda não colou — eu alinho as palavras da vaga **só onde há evidência**.")
    return {"content": "\n".join(lines)}


# ---------- status e freeform ----------

def _status_md(state: dict) -> str:
    topics = db.list_topics()
    ev = db.list_evidence(8)
    groups = {"dominado": [], "em desenvolvimento": [], "pendente": []}
    for t in topics:
        groups.setdefault(t["status"], []).append(t)
    def blk(title, items):
        if not items:
            return f"### {title}\nNenhum.\n"
        lines = [f"### {title}"]
        for i in items:
            extra = f" — {i['notes']}" if i.get("notes") else ""
            lines.append(f"- **{i['name']}**{extra}")
        return "\n".join(lines) + "\n"

    scores = state.get("domain_scores") or {}
    score_txt = ", ".join(f"{k} {v}" for k, v in scores.items()) or "diagnóstico ainda não feito"
    ev_txt = "\n".join(f"- [{e['kind']}] {e['content'][:140]}" for e in ev) or "- nenhuma ainda"
    plan = db.get_plan()
    week = state.get("current_week") or 1
    wtitle = ""
    if plan:
        w = next((p for p in plan if p["week"] == week), plan[0])
        wtitle = w.get("title", "")
    return f"""## Status de {STUDENT_NAME}

- Diagnóstico: **{"sim" if state.get("diagnostic_complete") else "não"}** ({score_txt})
- Semana do plano: **{week}** {("· " + wtitle) if wtitle else ""}
- Sessões registradas: **{state.get("sessions_completed") or 0}**
- Último tema: **{state.get("last_topic") or "—"}**
- Energia / tempo da sessão: **{state.get("energy") or "—"}** / **{state.get("available_minutes") or "—"} min**

{blk("Dominados", groups.get("dominado") or [])}
{blk("Em desenvolvimento", groups.get("em desenvolvimento") or [])}
{blk("Pendentes", groups.get("pendente") or [])}

### Evidências recentes
{ev_txt}

Regra: ler ≠ dominar. Para promover um tópico, me explique + mostre lab.

Comandos: `Planejar minha semana` · `Aula sobre [tema]` · `Laboratório de [tema]` · `Me dê um incidente`.
"""


def _freeform(state: dict, text: str) -> dict:
    t = fold(text)
    if t in ("oi", "ola", "olá", "e ai", "eai", "hey", "bom dia", "boa tarde", "boa noite"):
        if not state.get("diagnostic_complete"):
            return {
                "content": "Olá, Erick. Ainda não fechamos o diagnóstico — é o que impede eu de te tratar como ‘já sabe porque foi TAM’. Vamos?",
                "ui": {
                    "kind": "choices",
                    "id": "start",
                    "options": [
                        {"id": "diag-60-media", "label": "Começar o diagnóstico"},
                        {"id": "comandos", "label": "Ver temas"},
                    ],
                },
            }
        return {
            "content": (
                f"Olá. Semana **{state.get('current_week', 1)}**, último tema **{state.get('last_topic') or 'nenhum'}**. "
                "Quanto tempo você tem agora e como está a energia? Ou mande um comando."
            ),
            "ui": {
                "kind": "choices",
                "id": "time_energy",
                "options": [
                    {"id": "30-baixa", "label": "30 min · baixa"},
                    {"id": "60-media", "label": "1 h · média"},
                    {"id": "120-alta", "label": "2 h · alta"},
                ],
            },
        }

    if t.startswith("star deste") or t == "star deste lab":
        return {
            "content": (
                "## STAR a partir do último lab\n\n"
                f"**S**ituação: lab `{state.get('current_lab') or state.get('last_topic')}` no caminho para Cloud Support.\n"
                "**T**arefa: cumprir objetivo com segurança e custo controlado.\n"
                "**A**ção: (complete com O QUE VOCÊ fez — comandos, policy mínima, destroy).\n"
                "**R**esultado: evidência no GitHub + recurso destruído + uma falha diagnosticada.\n\n"
                "Reescreva em primeira pessoa, 6–8 linhas, sem inflar. Cole aqui que eu corto o excesso."
            )
        }

    lesson = resolve_lesson(text)
    # only auto-teach if it looks like a question about a topic
    questionish = any(k in t for k in ("o que e", "o que é", "como funciona", "explica", "me explica", "diferenca", "diferença", "por que", "porque"))
    if lesson and questionish:
        return {
            "content": (
                f"## {lesson['title']} — versão curta\n\n"
                f"{lesson['simple']}\n\n"
                f"**Ponte:** {lesson['bridge']}\n\n"
                f"{lesson['deep'][:900]}\n\n"
                f"Vocabulário: "
                + ", ".join(f"{a} ({b})" for a, b in lesson.get("vocab") or [])
                + f"\n\nSe quiser a sessão completa (revisão + lab + falha): `Aula sobre {lesson['id']}`.\n"
                f"Confira detalhes atuais: {lesson.get('docs')}"
            )
        }

    if any(k in t for k in ("403", "accessdenied", "access denied")):
        return {
            "content": (
                "## 403 / AccessDenied — método, não chute\n\n"
                "Sintoma: autorização falhou. Escopo: qual principal (user/role), qual action, qual resource, qual horário UTC.\n"
                "Hipóteses comuns: IAM identity policy, resource policy (bucket), SCP, KMS, BPA, VPC endpoint policy, região errada.\n"
                "Evidência: mensagem completa + CloudTrail. Correção: o *menor* allow, não AdministratorAccess.\n\n"
                "Me passe o JSON do erro (sem keys) que eu te ajudo a montar hipóteses. "
                "Ou `Me dê um incidente` para treinar o 403 de S3."
            )
        }

    if any(k in t for k in ("nao conecta", "não conecta", "timeout", "site fora", "offline")):
        return {
            "content": (
                "## ‘Não conecta’ em camadas\n\n"
                "1. DNS resolve? (`dig`)\n"
                "2. TCP na porta sobe? (`curl -Iv`, SG/NACL/rota)\n"
                "3. TLS ok? (cert, SNI, relógio)\n"
                "4. App responde localmente?\n"
                "Ping não prova HTTPS. Status check 2/2 não prova SG.\n\n"
                "Descreva origem, destino, porta e o que mudou. Ou peça `Me dê um incidente`."
            )
        }

    # fallback
    hints = []
    if resolve_lesson(text):
        lid = resolve_lesson(text)["id"]
        hints.append(f"`Aula sobre {lid}`")
    if resolve_lab(text):
        hints.append(f"`Laboratório de {resolve_lab(text)['id']}`")
    hint_txt = (" Sugestão: " + " · ".join(hints) + ".") if hints else ""
    return {
        "content": (
            "Entendi o tema, mas no **motor local** eu sou mais forte com comando ou pergunta direta "
            f"(`o que é IAM?`, `por que 403 no S3?`).{hint_txt}\n\n"
            "Se você colar uma chave em Configurações (OpenAI / Anthropic / Gemini), eu respondo de forma mais aberta, "
            "ainda preso aos princípios do mentor.\n\n"
            "Enquanto isso: `Status`, `Aula sobre [tema]`, `Laboratório de [tema]`, `Me dê um incidente`."
        ),
        "allow_llm": True,
    }


def _looks_like_secret(text: str) -> bool:
    if not text:
        return False
    patterns = [
        r"AKIA[0-9A-Z]{16}",
        r"ASIA[0-9A-Z]{16}",
        r"aws_secret_access_key\s*=\s*\S+",
        r"-----BEGIN (RSA |OPENSSH )?PRIVATE KEY-----",
        r"ghp_[A-Za-z0-9]{20,}",
        r"sk-[A-Za-z0-9]{20,}",
    ]
    if any(re.search(p, text) for p in patterns):
        return True
    # crude: long token assigned
    if re.search(r"(secret|password|token)\s*[:=]\s*\S{16,}", text, re.I) and "example" not in fold(text):
        return True
    return False


def _maybe_llm(state: dict, user_text: str, local_draft: str, cfg: dict) -> str:
    """Usa a API para redigir, com o rascunho local como chão."""
    public = _public_state(state)
    system = build_system_prompt(
        {
            **public,
            "plan_summary": plan_markdown(public.get("plan") or [], public.get("domain_scores")),
            "pending_ui": state.get("awaiting"),
        }
    )
    extra = (
        "\n\nVocê recebeu um RASCUNHO LOCAL obrigatório. Preserve fatos, comandos, causas ocultas "
        "(NÃO revele causa-raiz de incidente se o rascunho não revelou), scores e o método. "
        "Pode deixar a linguagem mais viva e personalizada, sem inventar experiência do Erick.\n\n"
        "--- RASCUNHO LOCAL ---\n"
        f"{local_draft}\n"
        "--- FIM DO RASCUNHO ---"
    )
    history = db.recent_transcript(16)
    # drop last assistant (not saved yet) — history already has user
    messages = history[-12:]
    if not messages or messages[-1].get("role") != "user":
        messages.append({"role": "user", "content": user_text})
    return llm_client.complete(
        cfg.get("provider") or "openai",
        cfg.get("api_key"),
        cfg.get("model") or "",
        system + extra,
        messages,
    )


def student_context_for_api() -> dict:
    db.init_db()
    _ensure_topics()
    return _public_state(db.get_state())
