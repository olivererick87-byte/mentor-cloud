#!/usr/bin/env python3
"""Gera frontend/js/content-data.js a partir do conteúdo Python."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.content.diagnostic import DOMAINS, QUESTIONS  # noqa: E402
from backend.content.incidents import INCIDENTS  # noqa: E402
from backend.content.interview import BEHAVIORAL, PITCH_EN, PITCH_PT, TECHNICAL  # noqa: E402
from backend.content.labs import LAB_ALIASES, LABS  # noqa: E402
from backend.content.lessons import ALIASES, LESSONS  # noqa: E402
from backend.content.plan import BASE_WEEKS, DEFAULT_TOPICS  # noqa: E402

data = {
    "studentName": "Erick Oliveira Santos",
    "domains": DOMAINS,
    "questions": QUESTIONS,
    "lessons": LESSONS,
    "lessonAliases": ALIASES,
    "labs": LABS,
    "labAliases": LAB_ALIASES,
    "incidents": INCIDENTS,
    "technical": TECHNICAL,
    "behavioral": BEHAVIORAL,
    "pitchPt": PITCH_PT,
    "pitchEn": PITCH_EN,
    "baseWeeks": BASE_WEEKS,
    "defaultTopics": DEFAULT_TOPICS,
}

out = ROOT / "frontend" / "js" / "content-data.js"
out.write_text(
    "/* gerado por tools/export_content.py — não edite na mão */\n"
    "window.MENTOR_CONTENT = "
    + json.dumps(data, ensure_ascii=False, indent=None)
    + ";\n",
    encoding="utf-8",
)
print(f"wrote {out} ({out.stat().st_size} bytes)")
