"""Diagnóstico inicial — 18 perguntas curtas de conhecimento + 2 de contexto."""

DOMAINS = {
    "linux": "Linux e Bash",
    "redes": "Redes, DNS e TCP/IP",
    "http": "HTTP, TLS, JSON e REST",
    "git": "Git e GitHub",
    "python": "Python",
    "sql": "SQL",
    "seguranca": "Segurança",
    "containers": "Containers",
    "aws": "Fundamentos AWS",
    "ops": "Troubleshooting e operação",
}

# Cada questão: score 0 (errado), 1 (parcial se aplicável), 2 (certo)
# kind: choice | scale
QUESTIONS = [
    {
        "id": "q01_linux_chmod",
        "domain": "linux",
        "prompt": "No Linux, o que `chmod 644 arquivo.txt` faz na prática?",
        "options": [
            {"id": "a", "label": "Dono lê/escreve; grupo e outros só leem", "score": 2},
            {"id": "b", "label": "Todo mundo lê, escreve e executa", "score": 0},
            {"id": "c", "label": "Só o root consegue abrir o arquivo", "score": 0},
            {"id": "d", "label": "Não sei / nunca usei chmod", "score": 0},
        ],
    },
    {
        "id": "q02_linux_port",
        "domain": "linux",
        "prompt": "Um serviço não sobe e a mensagem é “address already in use”. Qual é o primeiro movimento sólido?",
        "options": [
            {"id": "a", "label": "Reiniciar o servidor inteiro", "score": 0},
            {"id": "b", "label": "Descobrir qual processo está na porta (ss/lsof) e então decidir", "score": 2},
            {"id": "c", "label": "Apagar o serviço e instalar de novo", "score": 0},
            {"id": "d", "label": "Não sei como investigar isso", "score": 0},
        ],
    },
    {
        "id": "q03_tcp",
        "domain": "redes",
        "prompt": "O three-way handshake do TCP é, nesta ordem:",
        "options": [
            {"id": "a", "label": "SYN → SYN-ACK → ACK", "score": 2},
            {"id": "b", "label": "ACK → SYN → FIN", "score": 0},
            {"id": "c", "label": "GET → 200 OK → FIN", "score": 0},
            {"id": "d", "label": "Não lembro / nunca estudei isso com esse nome", "score": 0},
        ],
    },
    {
        "id": "q04_dns",
        "domain": "redes",
        "prompt": "Qual a diferença essencial entre um registro DNS A e um CNAME?",
        "options": [
            {"id": "a", "label": "A aponta um nome para um IPv4; CNAME aponta um nome para outro nome", "score": 2},
            {"id": "b", "label": "CNAME é só para e-mail; A é só para site", "score": 0},
            {"id": "c", "label": "São a mesma coisa com nomes diferentes", "score": 0},
            {"id": "d", "label": "Não sei", "score": 0},
        ],
    },
    {
        "id": "q05_http_status",
        "domain": "http",
        "prompt": "Em uma API, 401 Unauthorized e 403 Forbidden significam:",
        "options": [
            {"id": "a", "label": "401 = não autenticado (quem é você?); 403 = autenticado, mas sem permissão", "score": 2},
            {"id": "b", "label": "401 = servidor fora; 403 = timeout", "score": 0},
            {"id": "c", "label": "São equivalentes; o cliente trata igual", "score": 0},
            {"id": "d", "label": "Não tenho segurança nisso", "score": 0},
        ],
    },
    {
        "id": "q06_rest",
        "domain": "http",
        "prompt": "Em REST, dizer que GET é idempotente significa principalmente que:",
        "options": [
            {"id": "a", "label": "Repetir a mesma chamada não deve alterar o recurso no servidor", "score": 2},
            {"id": "b", "label": "A resposta sempre vem em menos de 100 ms", "score": 0},
            {"id": "c", "label": "O endpoint só aceita JSON", "score": 0},
            {"id": "d", "label": "Não sei o que é idempotência", "score": 0},
        ],
    },
    {
        "id": "q07_git",
        "domain": "git",
        "prompt": "Você commitou na branch errada, o commit AINDA NÃO foi enviado (push). O movimento mais seguro para desfazer o commit mantendo as alterações é:",
        "options": [
            {"id": "a", "label": "git reset --soft HEAD~1", "score": 2},
            {"id": "b", "label": "git push --force origin main direto", "score": 0},
            {"id": "c", "label": "apagar a pasta .git", "score": 0},
            {"id": "d", "label": "Não sei / evito Git avançado", "score": 0},
        ],
    },
    {
        "id": "q08_git_pr",
        "domain": "git",
        "prompt": "Para contribuir num repositório no GitHub sem quebrar a main, o fluxo saudável é:",
        "options": [
            {"id": "a", "label": "Branch a partir de main → commits → pull request → review → merge", "score": 2},
            {"id": "b", "label": "Commitar direto em main no computador de qualquer um", "score": 0},
            {"id": "c", "label": "Enviar zip por e-mail", "score": 0},
            {"id": "d", "label": "Nunca fiz um pull request", "score": 0},
        ],
    },
    {
        "id": "q09_python",
        "domain": "python",
        "prompt": "Você precisa ler um JSON de um arquivo e pegar o campo `status`. Qual caminho é o mais idiomático?",
        "options": [
            {"id": "a", "label": "json.load(arquivo) e depois data['status']", "score": 2},
            {"id": "b", "label": "print() no arquivo e copiar no olho", "score": 0},
            {"id": "c", "label": "Só sei fazer isso em JavaScript, não em Python", "score": 1},
            {"id": "d", "label": "Não sei manipular JSON em Python", "score": 0},
        ],
    },
    {
        "id": "q10_sql",
        "domain": "sql",
        "prompt": "INNER JOIN vs LEFT JOIN:",
        "options": [
            {"id": "a", "label": "INNER só linhas com correspondência nas duas tabelas; LEFT mantém todas da esquerda", "score": 2},
            {"id": "b", "label": "LEFT é mais rápido, por isso sempre se usa", "score": 0},
            {"id": "c", "label": "São iguais se as tabelas tiverem primary key", "score": 0},
            {"id": "d", "label": "Já usei SQL, mas não saberia explicar a diferença agora", "score": 1},
        ],
    },
    {
        "id": "q11_sec_least",
        "domain": "seguranca",
        "prompt": "“Least privilege” (menor privilégio) significa:",
        "options": [
            {"id": "a", "label": "Conceder só as permissões necessárias para a tarefa, pelo menor tempo útil", "score": 2},
            {"id": "b", "label": "Dar AdministratorAccess para não travar o time", "score": 0},
            {"id": "c", "label": "Desligar o firewall", "score": 0},
            {"id": "d", "label": "Já ouvi o termo, mas não aplicaria com segurança", "score": 1},
        ],
    },
    {
        "id": "q12_secrets",
        "domain": "seguranca",
        "prompt": "Onde NÃO devem ficar access keys, tokens ou senhas?",
        "options": [
            {"id": "a", "label": "No código, no README ou em commit no GitHub", "score": 2},
            {"id": "b", "label": "Em um gerenciador de segredos / variáveis de ambiente fora do Git", "score": 0},
            {"id": "c", "label": "Tanto faz, se o repo for privado", "score": 0},
            {"id": "d", "label": "Não pensei nisso com rigor", "score": 1},
        ],
    },
    {
        "id": "q13_docker",
        "domain": "containers",
        "prompt": "Qual problema o Docker resolve melhor no dia a dia de suporte/engenharia?",
        "options": [
            {"id": "a", "label": "Empacotar app + dependências para rodar igual em qualquer máquina", "score": 2},
            {"id": "b", "label": "Substituir o Git", "score": 0},
            {"id": "c", "label": "Criptografar o disco automaticamente", "score": 0},
            {"id": "d", "label": "Nunca usei Docker na prática", "score": 0},
        ],
    },
    {
        "id": "q14_iam",
        "domain": "aws",
        "prompt": "Na AWS, a diferença principal entre IAM user e IAM role é:",
        "options": [
            {"id": "a", "label": "User é identidade permanente (pessoa/serviço com chaves); role é assumida temporariamente", "score": 2},
            {"id": "b", "label": "Role é só para root; user é só para billing", "score": 0},
            {"id": "c", "label": "Não existe diferença prática", "score": 0},
            {"id": "d", "label": "Ainda não estudei IAM", "score": 0},
        ],
    },
    {
        "id": "q15_vpc",
        "domain": "aws",
        "prompt": "Uma VPC, em uma frase honesta:",
        "options": [
            {"id": "a", "label": "Rede virtual isolada na AWS onde você controla subnets, rotas, gateways e segurança", "score": 2},
            {"id": "b", "label": "Um tipo de disco para EC2", "score": 0},
            {"id": "c", "label": "O painel de cobrança", "score": 0},
            {"id": "d", "label": "Já ouvi o termo, mas não saberia desenhar uma", "score": 1},
        ],
    },
    {
        "id": "q16_s3",
        "domain": "aws",
        "prompt": "O Amazon S3 é principalmente:",
        "options": [
            {"id": "a", "label": "Object storage (objetos/arquivos via API), não um disco de sistema operacional", "score": 2},
            {"id": "b", "label": "Um banco relacional gerenciado", "score": 0},
            {"id": "c", "label": "Um sistema operacional Linux da AWS", "score": 0},
            {"id": "d", "label": "Não conheço S3", "score": 0},
        ],
    },
    {
        "id": "q17_observ",
        "domain": "ops",
        "prompt": "Logs, métricas e traces servem para coisas diferentes. Qual afirmação é a mais correta?",
        "options": [
            {"id": "a", "label": "Métrica mostra tendência/saúde; log mostra evento detalhado; trace mostra o caminho de um pedido", "score": 2},
            {"id": "b", "label": "São três nomes para o mesmo arquivo em /var/log", "score": 0},
            {"id": "c", "label": "Trace substitui backup", "score": 0},
            {"id": "d", "label": "Nunca separei esses conceitos", "score": 1},
        ],
    },
    {
        "id": "q18_troubleshoot",
        "domain": "ops",
        "prompt": "Ticket: “o site está fora”. Sem mais dados. Qual é a melhor PRIMEIRA sequência?",
        "options": [
            {"id": "a", "label": "Confirmar o sintoma, o escopo (quem/onde/desde quando) e coletar evidências antes de mudar qualquer coisa", "score": 2},
            {"id": "b", "label": "Reiniciar tudo que estiver com nome parecido", "score": 0},
            {"id": "c", "label": "Pedir para o cliente abrir outro ticket amanhã", "score": 0},
            {"id": "d", "label": "Ir direto para o código-fonte da aplicação", "score": 1},
        ],
    },
    {
        "id": "q19_aws_hands",
        "domain": "aws",
        "kind": "scale",
        "prompt": "Há quanto tempo você mexeu de verdade numa conta AWS (console ou CLI), mesmo que em laboratório?",
        "options": [
            {"id": "a", "label": "Nunca", "score": 0},
            {"id": "b", "label": "Já cliquei no console, sem projeto meu", "score": 1},
            {"id": "c", "label": "Já fiz labs (free tier / curso) nos últimos 12 meses", "score": 2},
            {"id": "d", "label": "Uso AWS com alguma regularidade", "score": 2},
        ],
    },
    {
        "id": "q20_english",
        "domain": "ops",
        "kind": "scale",
        "prompt": "Como você se sente lendo um ticket ou uma página de docs da AWS em inglês?",
        "options": [
            {"id": "a", "label": "Travo e dependo de tradutor o tempo todo", "score": 0},
            {"id": "b", "label": "Entendo o geral, preciso de vocabulário e prática (intermediário)", "score": 2},
            {"id": "c", "label": "Leio com fluência e responderia o cliente em inglês", "score": 2},
            {"id": "d", "label": "Nunca tentei docs em inglês", "score": 0},
        ],
    },
]


def get_question(index: int) -> dict | None:
    if 0 <= index < len(QUESTIONS):
        return QUESTIONS[index]
    return None


def score_answer(question: dict, option_id: str) -> int:
    for opt in question["options"]:
        if opt["id"] == option_id:
            return int(opt.get("score", 0))
    return 0


def compute_domain_scores(answers: list[dict]) -> dict:
    """answers: [{question_id, option_id, score}]"""
    buckets: dict[str, list[int]] = {d: [] for d in DOMAINS}
    qmap = {q["id"]: q for q in QUESTIONS}
    for a in answers:
        q = qmap.get(a["question_id"])
        if not q:
            continue
        buckets[q["domain"]].append(int(a.get("score", 0)))
    scores = {}
    for domain, vals in buckets.items():
        if not vals:
            scores[domain] = 0
            continue
        # max 2 pontos por questão
        scores[domain] = int(round(100 * (sum(vals) / (2 * len(vals)))))
    return scores


def interpret_level(score: int) -> str:
    if score >= 75:
        return "avancado"
    if score >= 40:
        return "intermediario"
    return "base"


def diagnostic_summary(scores: dict) -> str:
    lines = ["## Resultado do diagnóstico", ""]
    lines.append("Não tratei cargo anterior como prova de conhecimento. Isto é o que as respostas mostraram:")
    lines.append("")
    for domain, label in DOMAINS.items():
        s = scores.get(domain, 0)
        level = interpret_level(s)
        bar = "█" * (s // 10) + "░" * (10 - s // 10)
        lines.append(f"- **{label}**: {s}/100 · `{bar}` · trilha *{level}*")
    lines.append("")
    weak = [DOMAINS[d] for d, s in scores.items() if s < 40]
    strong = [DOMAINS[d] for d, s in scores.items() if s >= 75]
    if strong:
        lines.append(f"**Base já demonstrada:** {', '.join(strong)}.")
    if weak:
        lines.append(f"**Vamos construir com mais laboratório:** {', '.join(weak)}.")
    lines.append("")
    lines.append(
        "Isso alimenta o plano de 12 semanas. Nada aqui é sentença — "
        "é ponto de partida. Em Cloud Support, o que conta é hipótese + evidência."
    )
    return "\n".join(lines)
