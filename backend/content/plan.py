"""Plano de 12 semanas, ajustável pelos scores do diagnóstico."""

from .diagnostic import interpret_level

BASE_WEEKS = [
    {
        "week": 1,
        "title": "Linux, Bash e o hábito de evidência",
        "domains": ["linux"],
        "focus": "Permissões, processos, logs, exit codes. Relacionar a tickets que você já atendeu.",
        "lessons": ["linux-fundamentos"],
        "labs": ["linux-local"],
        "hours": {"teoria": 3, "lab": 7, "revisao": 2},
        "deliverable": "EVIDENCIAS.md no repo + 6 comandos explicados.",
        "english": "Read 1 man page and write 5 lines in English: what you did.",
    },
    {
        "week": 2,
        "title": "Redes, DNS, TCP e o mapa do 'não conecta'",
        "domains": ["redes"],
        "focus": "Camadas, dig, curl timings, desenho do caminho HTTPS.",
        "lessons": ["redes-tcp-dns"],
        "labs": ["linux-local"],
        "hours": {"teoria": 3, "lab": 7, "revisao": 2},
        "deliverable": "Diagrama ASCII do caminho cliente → EC2 e 3 hipóteses para timeout.",
        "english": "Vocabulary: handshake, TTL, packet loss. Read one AWS VPC FAQ paragraph.",
    },
    {
        "week": 3,
        "title": "HTTP, REST, TLS, Git e Python de operação",
        "domains": ["http", "git", "python"],
        "focus": "curl -v, status codes, repo limpo, script de triagem de log.",
        "lessons": ["http-rest-tls", "git-github", "python-ops"],
        "labs": ["git-portfolio", "python-log-triage"],
        "hours": {"teoria": 4, "lab": 8, "revisao": 2},
        "deliverable": "Repo público com README PT+EN e summarize_log.py.",
        "english": "Write the README summary in English (8 lines).",
    },
    {
        "week": 4,
        "title": "SQL, segurança e a conta AWS (custo + MFA)",
        "domains": ["sql", "seguranca", "aws"],
        "focus": "JOIN, least privilege, budget, sem root no dia a dia.",
        "lessons": ["sql-dados", "seguranca-iam", "aws-contas-custo"],
        "labs": ["iam-menor-privilegio"],
        "hours": {"teoria": 4, "lab": 7, "revisao": 2},
        "deliverable": "Budget ativo + MFA + lab-diary da conta. SQL dos tickets no SQLite.",
        "english": "Explain least privilege in 4 English sentences.",
    },
    {
        "week": 5,
        "title": "VPC, EC2 e SSM sem SSH público",
        "domains": ["aws"],
        "focus": "Rede isolada, instance profile, Session Manager, destroy no mesmo dia.",
        "lessons": ["vpc-ec2-ssm"],
        "labs": ["vpc-ec2-ssm"],
        "hours": {"teoria": 3, "lab": 9, "revisao": 2},
        "deliverable": "Lab EC2 privada documentado com cleanup evidenciado.",
        "english": "Ticket-style note: why SSM instead of port 22.",
    },
    {
        "week": 6,
        "title": "S3 seguro e o 403 de verdade",
        "domains": ["aws", "seguranca"],
        "focus": "BPA, versioning, presigned URL, causas de AccessDenied.",
        "lessons": ["s3-cloudfront"],
        "labs": ["s3-seguro"],
        "hours": {"teoria": 3, "lab": 8, "revisao": 2},
        "deliverable": "Bucket destruído + README com 403 intencional e URL expirada.",
        "english": "Read S3 GetObject error docs; list 4 AccessDenied causes in English.",
    },
    {
        "week": 7,
        "title": "Dados, backup e RPO/RTO honestos",
        "domains": ["sql", "ops"],
        "focus": "Backup testado > backup teórico. Sem RDS caro ainda.",
        "lessons": ["ha-backup", "sql-dados"],
        "labs": ["rds-backup"],
        "hours": {"teoria": 3, "lab": 7, "revisao": 2},
        "deliverable": "Restore drill com números de RPO/RTO no README.",
        "english": "Define RPO and RTO for a recruiter.",
    },
    {
        "week": 8,
        "title": "Lambda + API Gateway e o 502",
        "domains": ["aws", "http"],
        "focus": "Request id, timeout, role da função, log com retenção.",
        "lessons": ["lambda-apigw"],
        "labs": ["lambda-http"],
        "hours": {"teoria": 3, "lab": 9, "revisao": 2},
        "deliverable": "GET /health no ar por 24h, depois teardown + request id no README.",
        "english": "Write a 6-line customer reply about a 502.",
    },
    {
        "week": 9,
        "title": "Mensageria: SQS, DLQ e a integração que você já viveu",
        "domains": ["aws"],
        "focus": "Desacoplar REST/SFTP. Idempotência. DLQ.",
        "lessons": ["mensageria"],
        "labs": ["sqs-dlq"],
        "hours": {"teoria": 3, "lab": 8, "revisao": 2},
        "deliverable": "Diagrama S3→SQS→worker + evidência de mensagem na DLQ.",
        "english": "Explain at-least-once vs exactly-once simply.",
    },
    {
        "week": 10,
        "title": "Observabilidade, incidentes e runbook",
        "domains": ["ops"],
        "focus": "CloudWatch, CloudTrail, alarme, post-mortem sem culpa.",
        "lessons": ["observabilidade"],
        "labs": ["observabilidade-alarme"],
        "hours": {"teoria": 3, "lab": 8, "revisao": 3},
        "deliverable": "1 runbook no GitHub + 2 incidentes simulados resolvidos com o mentor.",
        "english": "Read a mock ticket in English and reply in English (mentor command).",
    },
    {
        "week": 11,
        "title": "Docker, Terraform leve e CI",
        "domains": ["containers"],
        "focus": "Reprodutibilidade. destroy. nenhum secret no Git.",
        "lessons": ["docker-terraform"],
        "labs": ["python-log-triage"],
        "hours": {"teoria": 3, "lab": 9, "revisao": 2},
        "deliverable": "Dockerfile + terraform fmt/validate (apply só se o custo estiver controlado).",
        "english": "Pipeline description in English in the README.",
    },
    {
        "week": 12,
        "title": "Portfólio, currículo, STAR e entrevista",
        "domains": ["ops"],
        "focus": "Empacotar evidências. Honestidade sobre o gap. Simulações.",
        "lessons": ["entrevista-star"],
        "labs": ["git-portfolio"],
        "hours": {"teoria": 2, "lab": 6, "entrevista": 5},
        "deliverable": "README-mestre, 4 STAR, currículo adaptado a 1 vaga real, 2 mocks.",
        "english": "Tell me about yourself em 90 segundos (grava e revise com o mentor).",
    },
]


def _adjust_week(week: dict, scores: dict) -> dict:
    w = dict(week)
    w["hours"] = dict(week["hours"])
    notes = []
    for domain in week["domains"]:
        score = (scores or {}).get(domain, 40)
        level = interpret_level(score)
        if level == "base":
            notes.append(
                f"{domain}: score {score} — mantenha a teoria mínima e AUMENTE o lab; não pule o básico."
            )
            if "teoria" in w["hours"]:
                w["hours"]["teoria"] = min(5, w["hours"].get("teoria", 3) + 1)
        elif level == "avancado":
            notes.append(
                f"{domain}: score {score} — pule a intro longa; troque 2h de teoria por incidente extra."
            )
            if "teoria" in w["hours"] and w["hours"]["teoria"] > 2:
                w["hours"]["teoria"] -= 1
                w["hours"]["lab"] = w["hours"].get("lab", 7) + 1
        else:
            notes.append(f"{domain}: score {score} — trilha padrão, com quiz obrigatório.")
    w["adjustment"] = notes
    total = sum(w["hours"].values())
    if total < 11:
        w["hours"]["lab"] = w["hours"].get("lab", 7) + (11 - total)
    if total > 15:
        # shrink lab first
        extra = total - 15
        w["hours"]["lab"] = max(5, w["hours"].get("lab", 7) - extra)
    w["hours_total"] = sum(w["hours"].values())
    return w


def build_plan(scores: dict | None) -> list[dict]:
    return [_adjust_week(w, scores or {}) for w in BASE_WEEKS]


def plan_markdown(plan: list[dict], scores: dict | None = None) -> str:
    lines = [
        "## Plano inicial de 12 semanas",
        "",
        "Carga-alvo: **11–15 h/semana**. Proporção: ~30% teoria, ~70% prática. "
        "Ajustado pelo diagnóstico — não pelo cargo que você já teve.",
        "",
    ]
    if scores:
        lines.append("Ajustes usam seus scores por domínio. Podemos recalibrar com o comando **Status**.")
        lines.append("")
    for w in plan:
        hours = ", ".join(f"{k} {v}h" for k, v in w["hours"].items())
        lines.append(f"### Semana {w['week']} — {w['title']}")
        lines.append(f"- **Foco:** {w['focus']}")
        lines.append(f"- **Horas:** {hours} (total ~{w.get('hours_total', sum(w['hours'].values()))}h)")
        lines.append(f"- **Aulas:** {', '.join(w['lessons'])}")
        lines.append(f"- **Labs:** {', '.join(w['labs'])}")
        lines.append(f"- **Entrega:** {w['deliverable']}")
        lines.append(f"- **Inglês:** {w['english']}")
        if w.get("adjustment"):
            lines.append("- **Calibragem:**")
            for n in w["adjustment"]:
                lines.append(f"  - {n}")
        lines.append("")
    lines.append(
        "Depois da semana 12 o horizonte permanece aberto: Cloud Engineer, TAM Cloud, "
        "Integration/Solutions Engineer, Solutions Architect. Não fechamos essa porta."
    )
    lines.append("")
    lines.append(
        "Comandos úteis: `Aula sobre [tema]`, `Laboratório de [tema]`, `Me dê um incidente`, "
        "`Planejar minha semana`, `Simular entrevista`, `Status`."
    )
    return "\n".join(lines)


def week_schedule(week: dict, available_hours: int = 13) -> str:
    """Agenda concreta de uma semana (blocos)."""
    hours = max(11, min(15, int(available_hours or 13)))
    # 5 blocos em 5–6 dias, 1 folga
    lab_h = week["hours"].get("lab", 8)
    th = week["hours"].get("teoria", 3)
    rh = week["hours"].get("revisao", 2) + week["hours"].get("entrevista", 0)
    # scale to requested hours
    base = max(1, sum(week["hours"].values()))
    scale = hours / base
    def h(x):
        return max(1, round(x * scale))

    blocks = [
        ("Segunda", h(th * 0.6), "Teoria mínima + vocabulário. Sem tutorial infinito."),
        ("Terça", h(lab_h * 0.35), "Lab parte 1 — setup, MFA/custo, primeiros passos."),
        ("Quarta", h(lab_h * 0.35), "Lab parte 2 — falha simulada e evidências."),
        ("Quinta", h(rh * 0.5 + 1), "Quiz + inglês técnico (ler docs / ticket curto)."),
        ("Sábado", h(lab_h * 0.3 + rh * 0.5), "Fechar entrega, README, destroy/cleanup, Status com o mentor."),
        ("Domingo", 0, "Folga ou revisão leve de 20 min se a energia estiver alta."),
    ]
    lines = [
        f"## Agenda da semana {week['week']} — {week['title']}",
        f"Carga combinada: **{hours} h** (dentro de 11–15).",
        "",
        "| Dia | Horas | Bloco |",
        "|---|---:|---|",
    ]
    for day, hh, desc in blocks:
        lines.append(f"| {day} | {hh} | {desc} |")
    lines.append("")
    lines.append(f"**Entrega da semana:** {week['deliverable']}")
    lines.append("")
    lines.append(
        "Se a energia estiver baixa num dia útil, troque teoria por 25 min de quiz — "
        "não zere a semana. Consistência vence heroísmo."
    )
    return "\n".join(lines)


DEFAULT_TOPICS = [
    {"id": "linux", "name": "Linux e Bash", "domain": "linux"},
    {"id": "redes", "name": "Redes, DNS e TCP/IP", "domain": "redes"},
    {"id": "http", "name": "HTTP, TLS, JSON e REST", "domain": "http"},
    {"id": "git", "name": "Git e GitHub", "domain": "git"},
    {"id": "python", "name": "Python para operação", "domain": "python"},
    {"id": "sql", "name": "SQL", "domain": "sql"},
    {"id": "seguranca", "name": "Segurança e IAM", "domain": "seguranca"},
    {"id": "aws-fundamentos", "name": "Conta AWS, custo e IAM prático", "domain": "aws"},
    {"id": "vpc-ec2", "name": "VPC, EC2 e SSM", "domain": "aws"},
    {"id": "s3", "name": "S3 e CloudFront", "domain": "aws"},
    {"id": "compute-serverless", "name": "Lambda e API Gateway", "domain": "aws"},
    {"id": "mensageria", "name": "SQS, SNS e EventBridge", "domain": "aws"},
    {"id": "dados-aws", "name": "RDS/DynamoDB e backup", "domain": "aws"},
    {"id": "observabilidade", "name": "CloudWatch, CloudTrail e incidentes", "domain": "ops"},
    {"id": "containers", "name": "Docker, Terraform e CI/CD", "domain": "containers"},
    {"id": "carreira", "name": "Portfólio, currículo e entrevista", "domain": "ops"},
]
