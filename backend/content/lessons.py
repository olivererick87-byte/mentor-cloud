"""Aulas estruturadas — teoria curta, ponte com a experiência do Erick, prática e quiz."""

LESSONS: dict[str, dict] = {
    "linux-fundamentos": {
        "id": "linux-fundamentos",
        "title": "Linux e Bash para quem já fez suporte",
        "domain": "linux",
        "duration_min": 50,
        "objective": "Ao final, Erick explica permissões, processos e logs e demonstra 6 comandos com evidência.",
        "bridge": (
            "No Service Desk e no TAM você já pedia 'manda o print' e 'reinicia o serviço'. "
            "No Linux isso vira evidência: `journalctl`, código de saída, usuário que roda o processo, "
            "e se a porta está em LISTEN. Mesma disciplina de ticket, ferramenta diferente."
        ),
        "simple": (
            "Linux é o sistema em que a maior parte dos servidores vive. Você fala com ele por texto (shell). "
            "Três ideias bastam para começar: **arquivos** (tudo é arquivo), **processos** (programas rodando) "
            "e **permissões** (quem pode ler, escrever, executar). Bash é o idioma desse diálogo."
        ),
        "deep": (
            "O kernel gerencia CPU, memória, disco e rede. O user space (bash, systemd, nginx) pede isso via syscalls. "
            "Permissões clássicas: `rwx` para user/group/other; `644` = rw-r--r--. "
            "Processos têm PID, pai, usuário e file descriptors (0 stdin, 1 stdout, 2 stderr). "
            "`$?` é o exit code do último comando — 0 sucesso, diferente de 0 é falha. "
            "Em suporte, o log do systemd (`journalctl -u servico -n 100 --no-pager`) e `ss -lptn` "
            "substituem o 'não conecta' por evidência. Redirecionamentos `>`, `>>`, `2>&1` e pipes `|` "
            "são a forma de montar uma cadeia de diagnóstico sem GUI."
        ),
        "vocab": [
            ("shell", "interpretador de comandos"),
            ("permissions / mode", "permissões do arquivo"),
            ("process / PID", "processo / identificador"),
            ("exit code", "código de saída"),
            ("stdout / stderr", "saída padrão / erros"),
            ("daemon / service", "serviço em background"),
        ],
        "activity": (
            "No seu Linux (WSL, Ubuntu numa VM ou uma EC2 depois), rode e cole as saídas:\n"
            "1. `whoami && id && pwd`\n"
            "2. `ls -la ~ | head`\n"
            "3. `ps aux --sort=-%mem | head`\n"
            "4. `df -h` e `free -h`\n"
            "5. Crie `~/lab-linux/notas.txt`, escreva uma linha, `chmod 644` e mostre `ls -l`\n"
            "6. `man chmod` — leia só a seção de exemplos e me diga uma coisa que você não sabia."
        ),
        "failure": (
            "Falha simulada: um colega rodou `chmod 000 notas.txt` e agora 'o arquivo sumiu'. "
            "Ele não sumiu. Qual é a sua hipótese? Qual comando confirma? Como você devolve o acesso "
            "sem formatar nada? Me responda ANTES de eu dar o procedimento."
        ),
        "quiz": [
            "Qual a diferença entre `>` e `>>`?",
            "O que significa o `x` em um diretório (não em arquivo)?",
            "Como você descobre qual processo está escutando a porta 8080?",
        ],
        "docs": "man bash, man chmod, man ss — e a página do systemd journalctl",
        "star": (
            "STAR possível: situação em que um serviço 'não abria' → você coletou PID, porta e log "
            "em vez de reiniciar no escuro → impacto: menor downtime e causa-raiz documentada."
        ),
        "review": [
            {"q": "O que é exit code 0?", "a": "Sucesso do último comando."},
            {"q": "chmod 644 deixa o grupo escrever?", "a": "Não. Grupo e other só leem."},
            {"q": "Onde você olha log de um serviço systemd?", "a": "journalctl -u nome-do-servico"},
        ],
    },
    "redes-tcp-dns": {
        "id": "redes-tcp-dns",
        "title": "Redes, TCP/IP e DNS — o mapa do 'não conecta'",
        "domain": "redes",
        "duration_min": 55,
        "objective": "Erick desenha o caminho de um HTTPS até o servidor e escolhe a ferramenta certa para cada camada.",
        "bridge": (
            "Todo ticket de 'não abre o sistema' que você atendeu no suporte já era rede: DNS, rota, firewall, TLS ou app. "
            "Cloud Support formaliza isso em camadas. Quem sabe a camada, não chuta o serviço."
        ),
        "simple": (
            "Para um site abrir, o computador precisa: (1) traduzir o nome em IP (DNS), "
            "(2) encontrar um caminho até esse IP (roteamento), (3) estabelecer uma conversa confiável (TCP), "
            "(4) criptografar (TLS) e (5) falar HTTP. Se qualquer etapa quebra, o usuário só vê 'não carrega'."
        ),
        "deep": (
            "Modelo mental útil (não precisa recitar OSI de cor): "
            "**DNS** resolve `api.cliente.com` → A/AAAA. TTL explica cache 'ainda aponta para o IP velho'. "
            "**TCP** three-way handshake SYN, SYN-ACK, ACK; timeout de SYN costuma ser security group, NACL, "
            "rota ou processo que não escuta. **UDP** não tem handshake — DNS e alguns health checks usam. "
            "ICMP (ping) pode estar bloqueado e o serviço HTTP estar saudável: ping não prova disponibilidade de aplicação. "
            "Em AWS isso vira: Route 53 → VPC route table → IGW/NAT → NACL → Security Group → processo na ENI. "
            "Ferramentas: `dig +short`, `curl -Iv --max-time 10`, `ss -lptn`, `traceroute`/`mtr`. "
            "Registre sempre: origem, destino, porta, horário UTC, se é intermitente e o que mudou."
        ),
        "vocab": [
            ("name resolution", "resolução de nome"),
            ("time to live (TTL)", "tempo de cache do DNS"),
            ("handshake", "negociação inicial"),
            ("packet loss", "perda de pacotes"),
            ("security group", "firewall stateful da ENI"),
            ("ephemeral port", "porta alta de origem do cliente"),
        ],
        "activity": (
            "Do seu computador:\n"
            "1. `dig docs.aws.amazon.com A +noall +answer`\n"
            "2. `curl -o /dev/null -s -w 'dns:%{time_namelookup} tcp:%{time_connect} tls:%{time_appconnect} ttfb:%{time_starttransfer} code:%{http_code}\\n' https://example.com`\n"
            "3. Anote o que cada tempo significa.\n"
            "4. Desenhe em texto o caminho de um usuário em casa até um nginx numa EC2 pública (5 caixas no mínimo)."
        ),
        "failure": (
            "Incidente relâmpago: `curl https://app.cliente.com` trava 10s e cai. `dig` resolve um IP. "
            "`ping` nesse IP não responde. Qual hipótese você testa PRIMEIRO e qual evidência descarta as outras? "
            "Não me peça a resposta pronta — monte 3 hipóteses."
        ),
        "quiz": [
            "Por que ping falhar NÃO prova que o HTTPS está fora?",
            "O que um SYN sem SYN-ACK sugere?",
            "Por que um CNAME no apex (raiz do domínio) costuma ser problema?",
        ],
        "docs": "https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html e man dig",
        "star": "Sintoma 'offline' → você isolou DNS vs TCP vs TLS → cliente recebeu causa, não chute.",
        "review": [
            {"q": "Ordem do handshake TCP?", "a": "SYN, SYN-ACK, ACK."},
            {"q": "Registro A aponta para?", "a": "Um IPv4."},
            {"q": "SG é stateful. O que isso implica para o retorno?", "a": "Tráfego de resposta é permitido automaticamente."},
        ],
    },
    "http-rest-tls": {
        "id": "http-rest-tls",
        "title": "HTTP, REST, JSON e TLS",
        "domain": "http",
        "duration_min": 50,
        "objective": "Erick lê um `curl -v`, classifica o status code e aponta se a falha é auth, rede, contrato ou servidor.",
        "bridge": (
            "Você já integrou REST e SOAP e viu SFTP. REST é o contrato que o Cloud Support mais encontra: "
            "API Gateway, Lambda, webhooks, health checks. SOAP ainda aparece em clientes corporativos — "
            "a disciplina de envelope, timeout e retry é a mesma."
        ),
        "simple": (
            "HTTP é pedido e resposta: método (GET/POST/PUT/PATCH/DELETE), URL, cabeçalhos, corpo. "
            "JSON é o formato mais comum do corpo. TLS (o 'S' de HTTPS) cria o túnel criptografado antes do HTTP. "
            "Status 2xx ok, 4xx erro do cliente/contrato/auth, 5xx erro do servidor ou dependência."
        ),
        "deep": (
            "Idempotência: GET/PUT/DELETE devem poder repetir sem estragar o estado; POST em geral não. "
            "Isso importa em retry de integração — você já viu cobrança duplicada por retry cego de POST. "
            "Auth: `401` sem credencial válida ou token expirado; `403` identidade conhecida sem autorização. "
            "TLS: handshake (certificado, cadeia, SNI, relógio). Erro `certificate has expired` ou `unknown CA` "
            "não se resolve 'liberando a porta 443' de novo. "
            "`curl -Iv https://host` mostra TLS + cabeçalhos. "
            "Contrato: Content-Type, schema, versionamento (`/v1`). Em API Gateway, 502/503 muitas vezes "
            "são integração (Lambda timeout, VPC, permissão) e não o cliente 'usando errado'."
        ),
        "vocab": [
            ("request / response", "pedido / resposta"),
            ("header", "cabeçalho"),
            ("payload / body", "corpo"),
            ("idempotent", "idempotente"),
            ("TLS handshake", "negociação TLS"),
            ("SNI", "Server Name Indication"),
        ],
        "activity": (
            "Rode e interprete linha a linha:\n"
            "`curl -Iv https://httpbin.org/get`\n"
            "`curl -s -o /tmp/out.json -w '%{http_code}' https://httpbin.org/status/403`\n"
            "Depois escreva, em 5 linhas, como você explicaria 403 para um cliente de negócio "
            "(sem jargão) e como registraria no ticket (com jargão)."
        ),
        "failure": (
            "Cliente: 'a API quebrou, ontem ia'. Evidência: POST /v1/orders → 401. Token no header Authorization. "
            "O mesmo token funciona no ambiente de staging. Duas hipóteses boas e um teste para cada. "
            "Não pule para 'é o WAF'."
        ),
        "quiz": [
            "401 vs 403 em uma frase cada.",
            "Por que retry automático de POST é perigoso?",
            "O que o SNI tem a ver com certificado no CloudFront/ALB?",
        ],
        "docs": "RFC 9110 (HTTP) resumo + docs do API Gateway sobre status de integração",
        "star": "Integração REST falhando → você leu status + body + correlação → desbloqueou o cliente sem blame.",
        "review": [
            {"q": "TLS acontece antes ou depois do HTTP?", "a": "Antes. Sem túnel, não há HTTPS."},
            {"q": "GET é idempotente?", "a": "Sim."},
            {"q": "JSON é um protocolo?", "a": "Não. É formato de dados. O protocolo é HTTP."},
        ],
    },
    "git-github": {
        "id": "git-github",
        "title": "Git, GitHub e o hábito de evidência",
        "domain": "git",
        "duration_min": 45,
        "objective": "Erick cria um repositório limpo, faz um PR de verdade e escreve um README que serve de portfólio.",
        "bridge": (
            "No suporte a evidência ficava no ticket. Em cloud, a evidência também vive no Git: "
            "o que mudou, quem, quando, por quê. Entrevistador de Cloud Support olha GitHub."
        ),
        "simple": (
            "Git guarda o histórico do código. Commit é uma foto com mensagem. Branch é uma linha do tempo paralela. "
            "GitHub é o lugar remoto + pull request + Issues. Você nunca trabalha direto na `main` em projeto sério."
        ),
        "deep": (
            "`git status`, `diff`, `log --oneline`, `branch`, `switch`, `restore`, `stash` cobrem 90% do dia. "
            "`reset --soft` vs `--hard`: soft guarda mudanças, hard descarta — perigoso. "
            "`rebase` reescreve história; em branch compartilhada, prefira merge. "
            "Nunca `force push` em `main`. "
            "`.gitignore` para `.env`, chaves, `node_modules`, `.terraform`, `*.pem`. "
            "Se uma key vazar: considere-a comprometida, rotacione, apague do histórico se preciso. "
            "PR bom: contexto, o que mudou, como testar, prints/logs, risco."
        ),
        "vocab": [
            ("commit", "instantâneo versionado"),
            ("branch", "linha de trabalho"),
            ("pull request / merge request", "pedido de revisão e merge"),
            ("remote", "repositório remoto"),
            ("conflict", "conflito de merge"),
        ],
        "activity": (
            "Crie o repositório `erick-cloud-lab` (público sem secrets):\n"
            "1. README em PT + parágrafo em EN\n"
            "2. `.gitignore` decente\n"
            "3. pasta `notes/` com um markdown 'como eu estudo'\n"
            "4. branch `docs/readme`, PR para main\n"
            "Me mande a URL. Eu reviso como recrutador."
        ),
        "failure": (
            "Você deu commit de um arquivo `.env` com `AWS_SECRET_ACCESS_KEY`. "
            "O que você faz nos próximos 15 minutos, em ordem? Pense em rotação, histórico e comunicação."
        ),
        "quiz": [
            "Diferença entre working tree, staging e commit?",
            "Por que force push na main é incidente?",
            "O que um bom PR explica que o diff não mostra?",
        ],
        "docs": "https://docs.github.com/en/get-started",
        "star": "Habito de PR + README vira prova de engenharia mesmo sem emprego formal recente.",
        "review": [
            {"q": "Onde secrets NÃO vão?", "a": "Código, README, commit, issue pública."},
            {"q": "Comando para ver o que vai no próximo commit?", "a": "git status e git diff --staged"},
            {"q": "main é para quê?", "a": "Histórico estável. Trabalho acontece em branch."},
        ],
    },
    "python-ops": {
        "id": "python-ops",
        "title": "Python para operação e automação pequena",
        "domain": "python",
        "duration_min": 55,
        "objective": "Erick escreve um script que lê JSON/log, filtra e gera um resumo — padrão de Cloud Support.",
        "bridge": (
            "Você já usou Python e JavaScript. Aqui o Python não é 'virar dev backend': "
            "é parsear log, chamar API, validar CSV de billing, automatizar o que o TAM fazia no pulso."
        ),
        "simple": (
            "Um script útil de suporte: abre um arquivo, transforma em estrutura (dict/list), "
            "filtra o que importa, imprime um resumo. `if`, `for`, funções e `try/except` resolvem a maior parte."
        ),
        "deep": (
            "Padrões: `pathlib.Path`, `json`, `csv`, `argparse`, logging em vez de print em script que cresce, "
            "`requests` ou `httpx` para HTTP, nunca hardcodar token. "
            "`venv` para isolar dependências. "
            "Trate exit codes: `sys.exit(1)` quando a validação falha — isso pluga em CI e cron. "
            "Para AWS depois: boto3 com role, não com key no código. "
            "Teste mínimo: uma função pura + `assert` ou pytest no caso feliz e no erro."
        ),
        "vocab": [
            ("virtualenv", "ambiente isolado"),
            ("parsing", "análise/interpretação de dado"),
            ("exception", "exceção"),
            ("idempotent script", "script seguro de rodar de novo"),
        ],
        "activity": (
            "Escreva `summarize_log.py` que lê um arquivo de log (pode ser fictício) e conta "
            "quantas linhas têm ERROR, WARNING, INFO. Aceita o caminho por argumento. "
            "Cole o código e a saída. Não precisa de framework."
        ),
        "failure": (
            "O script quebra com `UnicodeDecodeError` num log de cliente Windows. "
            "Hipótese? Como você torna a leitura resiliente sem esconder o problema?"
        ),
        "quiz": [
            "Por que venv importa num lab?",
            "Onde o token da API deve viver?",
            "Por que exit code diferente de 0 importa num cron?",
        ],
        "docs": "https://docs.python.org/3/library/json.html",
        "star": "Script que reduziu tempo de triagem de log — perfeito para LinkedIn e entrevista.",
        "review": [
            {"q": "Como ler JSON de arquivo?", "a": "json.load(f) com context manager."},
            {"q": "print é log?", "a": "Não. Use logging quando o script for reutilizado."},
            {"q": "boto3 com key no código?", "a": "Nunca."},
        ],
    },
    "sql-dados": {
        "id": "sql-dados",
        "title": "SQL para quem já mexeu em dado de cliente",
        "domain": "sql",
        "duration_min": 45,
        "objective": "Erick escreve SELECT com filtro, JOIN e agregação e explica um plano de execução simples.",
        "bridge": (
            "Você já usou SQL. Vamos transformar 'eu sei um SELECT' em 'eu investigo um incidente de dado "
            "sem fazer UPDATE no susto'."
        ),
        "simple": (
            "Tabela = planilha com tipo. SELECT lê, WHERE filtra, JOIN combina, GROUP BY resume. "
            "Em incidente, a regra de ouro: **primeiro SELECT, nunca UPDATE/DELETE sem WHERE testado**."
        ),
        "deep": (
            "INNER vs LEFT: LEFT preserva a esquerda — essencial para achar 'pedido sem pagamento'. "
            "`COUNT(*)` vs `COUNT(col)` (este ignora NULL). "
            "Índice acelera WHERE/JOIN e pode atrasar escrita. "
            "`EXPLAIN` / plano de execução: seq scan em tabela grande é cheiro. "
            "Transação: BEGIN / COMMIT / ROLLBACK. Isolation evita ler lixo no meio de um incidente. "
            "Em RDS: Parameter groups, backups, security group na porta 3306/5432 só de quem precisa, "
            "e nunca expor 0.0.0.0/0. DynamoDB é outro modelo (chave-partição) — não force JOIN."
        ),
        "vocab": [
            ("primary key", "chave primária"),
            ("foreign key", "chave estrangeira"),
            ("index", "índice"),
            ("transaction", "transação"),
            ("cardinality", "cardinalidade"),
        ],
        "activity": (
            "Com SQLite local (sem custo), modele `tickets(id, customer, status, created_at)` e "
            "`events(id, ticket_id, type, created_at)`. Insira 8 tickets e 15 events. "
            "Entregue: (1) tickets abertos sem evento `resolved`; (2) volume por status; "
            "(3) o SQL usado."
        ),
        "failure": (
            "Alguém rodou `UPDATE tickets SET status='closed';` sem WHERE em produção. "
            "O que você faz agora (backup, binlog, comunicação)? E como previne (permissão, review, transação)?"
        ),
        "quiz": [
            "LEFT JOIN serve para achar ausência. Dê um exemplo.",
            "Por que SELECT antes de UPDATE?",
            "RDS público 0.0.0.0/0 é aceitável?",
        ],
        "docs": "https://www.sqlite.org/lang.html e docs Amazon RDS security",
        "star": "Incidente de dado + rollback + prevenção vira história STAR forte de TAM/suporte.",
        "review": [
            {"q": "INNER JOIN descarta o quê?", "a": "Linhas sem correspondência."},
            {"q": "COUNT(col) ignora?", "a": "NULL."},
            {"q": "DynamoDB é relacional?", "a": "Não. Key-value / document."},
        ],
    },
    "seguranca-iam": {
        "id": "seguranca-iam",
        "title": "Segurança, IAM e menor privilégio",
        "domain": "seguranca",
        "duration_min": 60,
        "objective": "Erick desenha um IAM user humano com MFA e uma role de EC2 sem access key estática.",
        "bridge": (
            "Como TAM você já mediava acesso: 'preciso de admin para resolver'. "
            "Em AWS, admin é o último recurso. Cloud Support vive de ler policies e CloudTrail."
        ),
        "simple": (
            "IAM responde: quem é, o que pode, em qual recurso, sob qual condição. "
            "Humanos: usuário ou SSO + MFA. Aplicações: role assumida, credencial temporária. "
            "Access key longa no notebook é dívida de segurança."
        ),
        "deep": (
            "Policy JSON: Effect, Action, Resource, Condition. Implicit deny + explicit deny ganha de allow. "
            "Identity-based vs resource-based (ex.: bucket policy). SCP em Organizations limita a conta inteira. "
            "Role trust policy define QUEM pode assumir; permission policy define O QUE a role pode. "
            "IMDSv2 na EC2 reduz roubo de credencial via SSRF. "
            "Access Analyzer, Credential Report, CloudTrail `AccessDenied` são o kit de diagnóstico. "
            "Segredos: Secrets Manager / SSM Parameter Store SecureString — nunca Git. "
            "Root: MFA, sem uso diário, sem access key."
        ),
        "vocab": [
            ("principal", "quem pede a ação"),
            ("policy", "documento de autorização"),
            ("assume role", "assumir uma função"),
            ("temporary credentials", "credenciais temporárias"),
            ("MFA", "autenticação multifator"),
        ],
        "activity": (
            "No papel (ou draw.io), desenhe: humano Erick → IAM Identity Center ou user + MFA → "
            "role `SupportReadOnly` (EC2 read, S3 list de UM bucket, CloudWatch read) → "
            "e uma EC2 com instance profile, zero access key no `~/.aws/credentials` da instância. "
            "Liste 5 Actions que você NÃO colocaria nessa role."
        ),
        "failure": (
            "Sintoma: usuário recebe `AccessDenied` em `s3:GetObject`. A policy da identidade tem `s3:*` naquele bucket. "
            "Ainda assim 403. Quais OUTRAS causas existem? Pense em bucket policy, SCP, KMS, object ownership, VPC endpoint."
        ),
        "quiz": [
            "Por que role > access key na EC2?",
            "Deny explícito vs allow: quem ganha?",
            "Root account no dia a dia?",
        ],
        "docs": "https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html — valide sempre o JSON no policy simulator",
        "star": "Você recusou admin, entregou role mínima e resolveu o ticket — maturidade de Security mindset.",
        "review": [
            {"q": "Humanos precisam de access key?", "a": "Em geral não. SSO + role."},
            {"q": "Onde MFA é obrigatório no começo?", "a": "Root e qualquer usuário humano."},
            {"q": "Policy no Git com Account ID é secret?", "a": "Account ID não é secreto, mas key/token é."},
        ],
    },
    "aws-contas-custo": {
        "id": "aws-contas-custo",
        "title": "Conta AWS, Organizations e custo",
        "domain": "aws",
        "duration_min": 40,
        "objective": "Erick configura alertas de billing e explica por que lab sem alarme vira surpresa no cartão.",
        "bridge": (
            "Fora do mercado formal, cada real conta. Em Cloud Support, 'minha conta estourou' é ticket clássico. "
            "Quem controla custo cedo passa confiança de operação."
        ),
        "simple": (
            "A conta AWS é uma fronteira de isolamento e de fatura. "
            "Free Tier não é ilimitado. Alarme de orçamento é a primeira linha de defesa, antes de qualquer lab."
        ),
        "deep": (
            "Organizations: conta management + contas-membro (prod/dev/sandbox). SCP impede região ou instância cara. "
            "Cost Explorer, Budgets, Billing alarms (em us-east-1 para métricas de billing), tags de alocação. "
            "Vilões de lab: NAT Gateway ligado, Elastic IP solto, snapshots, Load Balancer parado, "
            "RDS fora do free, transferência de dados, CloudWatch logs sem retenção. "
            "Hábitos: região única (sa-east-1 ou us-east-1), shutdown/destroy no fim da sessão, "
            "`aws ce get-cost-and-usage` ou console no dia seguinte. "
            "Nunca compartilhe a conta pessoal de lab com credencial de produção."
        ),
        "vocab": [
            ("billing alarm", "alarme de cobrança"),
            ("free tier", "camada gratuita"),
            ("cost allocation tag", "tag de alocação de custo"),
            ("sandbox account", "conta de experimento"),
        ],
        "activity": (
            "Checklist obrigatório ANTES do primeiro lab pago:\n"
            "1. MFA no root e no seu usuário\n"
            "2. Budget de US$ 5 e US$ 10 com e-mail\n"
            "3. Preferência de região única\n"
            "4. Anotar o que foi criado num `lab-diary.md`\n"
            "Me confirme os 4 com evidência (print descrito, sem dados sensíveis)."
        ),
        "failure": (
            "Fatura de US$ 80: NAT Gateway 24/7 por 10 dias + 2 EIP não associados. "
            "Como você confirma no Cost Explorer e qual preventivo (orçamento, Terraform destroy, SCP)?"
        ),
        "quiz": [
            "Por que alarme de billing mora em us-east-1?",
            "NAT Gateway é free tier?",
            "O que uma tag `Project=lab-semana5` permite?",
        ],
        "docs": "https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html",
        "star": "Controle de custo é competência de Cloud Support, não detalhe de financeiro.",
        "review": [
            {"q": "Primeira coisa numa conta nova?", "a": "MFA + budget + sem key de root."},
            {"q": "EIP solto cobra?", "a": "Sim, quando não associado."},
            {"q": "SCP serve para quê?", "a": "Guardrail na organização, mesmo se o IAM permitir."},
        ],
    },
    "vpc-ec2-ssm": {
        "id": "vpc-ec2-ssm",
        "title": "VPC, EC2 e Systems Manager",
        "domain": "aws",
        "duration_min": 70,
        "objective": "Erick sobe uma EC2 em subnet privada e acessa via SSM Session Manager, sem SSH aberto ao mundo.",
        "bridge": (
            "Você passou anos em acesso remoto a desktop/servidor. O reflexo 'abre 22 para 0.0.0.0/0' "
            "é o que vamos desaprender. SSM é o jeito de suporte moderno."
        ),
        "simple": (
            "VPC é sua rede. Subnet pública tem rota para Internet Gateway; privada, não. "
            "EC2 é a VM. Security Group é o firewall da instância. "
            "SSM Session Manager abre um shell usando o agente e uma role — sem expor SSH."
        ),
        "deep": (
            "Blocos: CIDR da VPC, subnets em 2 AZs (hábito de HA), route tables, IGW, (opcional) NAT. "
            "SG stateful; NACL stateless (precisa porta efêmera de volta). "
            "IMDSv2, EBS criptografado, detalhamento de monitoramento só se precisar. "
            "Instance profile com `AmazonSSMManagedInstanceCore`. Endpoints SSM (`ssm`, `ssmmessages`, `ec2messages`) "
            "se a instância não tem saída à internet. "
            "Diagnóstico clássico: 'SSM offline' = agente parado, role ausente, SG/endpoint, ou instância sem rede. "
            "User data não é gerenciador de configuração secreto — não coloque senha lá."
        ),
        "vocab": [
            ("subnet", "sub-rede"),
            ("internet gateway", "porta para a internet"),
            ("instance profile", "role anexada à instância"),
            ("Session Manager", "shell gerenciado sem SSH público"),
            ("Availability Zone", "zona de disponibilidade"),
        ],
        "activity": (
            "Lab guiado (veja comando Laboratório de vpc-ec2). Se ainda não for o dia do lab, "
            "escreva o diagrama em ASCII e a lista de recursos que serão destruídos no fim."
        ),
        "failure": (
            "Instância 'running', status check 2/2, mas Session Manager não lista o node. "
            "Monte o método: sintomas, escopo, evidências (agente, role, SG, endpoint), hipóteses, testes."
        ),
        "quiz": [
            "Por que 22/tcp 0.0.0.0/0 é inaceitável num lab de portfólio?",
            "SG vs NACL, uma diferença operacional?",
            "Quais 3 endpoints SSM importam em subnet privada sem NAT?",
        ],
        "docs": "https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html",
        "star": "Acesso sem SSH público é frase de currículo alinhada a Security.",
        "review": [
            {"q": "Subnet privada tem IGW na route table?", "a": "Não."},
            {"q": "SSM precisa de que na instância?", "a": "Agente + role + rede até o endpoint SSM."},
            {"q": "Status check de sistema falhou. É a aplicação?", "a": "Provavelmente não. É hypervisor/rede/disco subjacente."},
        ],
    },
    "s3-cloudfront": {
        "id": "s3-cloudfront",
        "title": "S3 e introdução a CloudFront",
        "domain": "aws",
        "duration_min": 50,
        "objective": "Erick cria um bucket privado, acessa via policy mínima e explica por que bucket público não é default.",
        "bridge": (
            "SFTP que você conhece entrega arquivo ponta a ponta. S3 entrega objeto via API, com IAM, "
            "versionamento e ciclo de vida. Mesma necessidade do cliente ('manda o arquivo'), contrato diferente."
        ),
        "simple": (
            "Bucket contém objetos (chave + dado + metadados). Não é NTFS. "
            "Privado por padrão. Quem acessa: IAM, bucket policy, presigned URL. "
            "CloudFront é CDN na frente, com OAC, para não abrir o bucket ao mundo."
        ),
        "deep": (
            "Block Public Access ligado. Versioning para erro humano. Lifecycle para lixo de lab. "
            "Criptografia SSE-S3 ou SSE-KMS (KMS exige `kms:Decrypt` além de `s3:GetObject` — pegadinha clássica). "
            "403 tem muitas causas: IAM, bucket policy, BPA, KMS, Object Ownership, VPC endpoint policy. "
            "Presigned URL tem validade — bom para suporte enviar evidência sem tornar o bucket público. "
            "CloudFront: cache, HTTPS, WAF opcional. Invalidation tem custo. "
            "Nunca use ACL pública antiga em projeto novo."
        ),
        "vocab": [
            ("object key", "caminho/nome do objeto"),
            ("presigned URL", "URL assinada temporária"),
            ("block public access", "bloqueio de acesso público"),
            ("origin access control", "controle de acesso da origem"),
        ],
        "activity": (
            "Crie bucket com nome único, BPA on, versioning on, um objeto `hello.txt`. "
            "Acesso só pelo seu usuário. Gere uma presigned URL de 5 minutos e teste no navegador anônimo. "
            "Depois delete objeto + bucket. Evidência: comandos e o fato de o anônimo falhar sem a URL."
        ),
        "failure": (
            "Site estático no S3 devolve 403. Bucket policy 'parece' liberar GetObject. "
            "O que você verifica antes de marcar o bucket como público?"
        ),
        "quiz": [
            "S3 é disco de boot de EC2?",
            "Por que KMS muda o diagnóstico de 403?",
            "Presigned URL vaza. Qual o risco e o limite?",
        ],
        "docs": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html",
        "star": "Projeto 'evidências de incidente em bucket privado + URL assinada' é portfólio de suporte.",
        "review": [
            {"q": "Default do bucket é público?", "a": "Não."},
            {"q": "Object storage vs block storage?", "a": "Objeto via API vs disco (EBS)."},
            {"q": "CloudFront serve só para site?", "a": "Não. Também API, download, mídia."},
        ],
    },
    "lambda-apigw": {
        "id": "lambda-apigw",
        "title": "Lambda e API Gateway",
        "domain": "aws",
        "duration_min": 60,
        "objective": "Erick explica um request HTTP até uma função e diagnostica 502/timeout sem chutar.",
        "bridge": (
            "Integrações REST que você implementou agora podem viver sem servidor que você administra. "
            "O ticket muda: de 'reinicia o IIS' para 'olha o timeout, a concurrency e o log do request id'."
        ),
        "simple": (
            "Lambda: você manda o código, a AWS executa sob demanda. "
            "API Gateway: porta HTTP na frente. Juntos viram uma API sem EC2."
        ),
        "deep": (
            "Handler, runtime, memória (que também escala CPU), timeout (max 15 min; API GW REST ~29 s). "
            "Cold start. IAM role da função (não a do usuário). "
            "Variáveis de ambiente não são lugar de secret em texto puro — use Secrets Manager e cache. "
            "Na VPC: ENI, IP, SG de destino (RDS). Timeout + 502 = clássico. "
            "Reserved vs provisioned concurrency. "
            "API GW: 401 authorizer, 403 WAF/resource policy, 429 throttle, 502 bad integration, 504 timeout. "
            "X-Ray / request id liga o JSON do cliente ao log do CloudWatch. Sempre peça o request id."
        ),
        "vocab": [
            ("cold start", "primeira inicialização lenta"),
            ("handler", "função de entrada"),
            ("integration timeout", "tempo esgotado na integração"),
            ("throttling", "limitação de taxa"),
        ],
        "activity": (
            "Desenhe a sequência: cliente → API GW → permissão invoke → Lambda → (opcional) RDS. "
            "Marque onde nasce 401, 403, 502, 504. Sem código ainda, só o mapa."
        ),
        "failure": (
            "Cliente recebe 502. No log da Lambda não há a invocação. Onde você olha primeiro "
            "(permissão de integração, authorizer, path, stage)?"
        ),
        "quiz": [
            "Por que timeout de 30s na Lambda atrás de API GW REST ainda falha?",
            "Cold start afeta quem?",
            "Onde NÃO colocar a database password?",
        ],
        "docs": "https://docs.aws.amazon.com/lambda/latest/dg/welcome.html",
        "star": "Diagnóstico de 502 com request id é exatamente o trabalho de Cloud Support.",
        "review": [
            {"q": "Quem assume a role da Lambda?", "a": "O serviço Lambda, não o usuário chamador."},
            {"q": "502 em API GW significa sempre bug no seu Python?", "a": "Não. Muitas vezes integração/permissão/timeout."},
            {"q": "Pedido-chave ao cliente?", "a": "Request ID, horário UTC, payload sanitizado, stage."},
        ],
    },
    "observabilidade": {
        "id": "observabilidade",
        "title": "CloudWatch, CloudTrail e operação",
        "domain": "ops",
        "duration_min": 55,
        "objective": "Erick monta um mini runbook: métrica, alarme, log e trilha de auditoria para um serviço.",
        "bridge": (
            "Análise de logs já era o seu ofício. Agora os logs têm métrica, alarme e trilha de API. "
            "Cloud Support sem CloudWatch é suporte no escuro."
        ),
        "simple": (
            "CloudWatch: métricas, logs, alarmes, dashboards. "
            "CloudTrail: quem chamou qual API, quando, de onde. "
            "Um é saúde; o outro é auditoria."
        ),
        "deep": (
            "Métrica custom vs nativa (CPUUtilization, 5xx). Namespace, dimensão. "
            "Alarme: threshold, período, datapoints to alarm, ação (SNS). Evite alarme que chora. "
            "Logs: retention (custo!), filter pattern, metric filter. "
            "CloudTrail: management events vs data events (S3/Lambda, custam mais). "
            "Insights de incidente: correlação de horário entre deploy (Trail) e 5xx (Watch). "
            "Runbook: sintoma → consultas → hipóteses → rollback. "
            "Post-mortem sem culpa: o que falhou no sistema, não na pessoa."
        ),
        "vocab": [
            ("metric", "métrica"),
            ("alarm threshold", "limiar do alarme"),
            ("retention", "retenção"),
            ("audit trail", "trilha de auditoria"),
            ("runbook", "roteiro operacional"),
            ("post-mortem / incident report", "análise pós-incidente"),
        ],
        "activity": (
            "Escreva um runbook de uma página para 'EC2 CPU > 80% por 10 min'. "
            "Inclua: o que olhar, o que NÃO fazer no primeiro minuto, como comunicar o cliente, "
            "e um alarme SNS para o seu e-mail."
        ),
        "failure": (
            "Alarme disparou, você 'resolveu', mas CloudTrail mostra RunInstances de uma role desconhecida. "
            "O incidente de CPU era o sintoma. Qual é a linha de investigação de segurança?"
        ),
        "quiz": [
            "CloudWatch substitui CloudTrail?",
            "Por que retenção de log é decisão de custo e compliance?",
            "O que um post-mortem NÃO deve ter?",
        ],
        "docs": "https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html",
        "star": "Runbook publicado no GitHub do lab é evidência de operação, não só de 'ter criado EC2'.",
        "review": [
            {"q": "Trail responde qual pergunta?", "a": "Quem fez o quê na API."},
            {"q": "Métrica responde qual?", "a": "Como o sistema está se comportando."},
            {"q": "Alarme sem ação?", "a": "Quase inútil. Precisa notificar ou auto-remediar com cuidado."},
        ],
    },
    "mensageria": {
        "id": "mensageria",
        "title": "SQS, SNS e EventBridge",
        "domain": "aws",
        "duration_min": 50,
        "objective": "Erick escolhe a ferramenta certa para desacoplar uma integração e explica retry/DLQ.",
        "bridge": (
            "Integração síncrona (REST/SOAP) que você conhece quebra quando o destino está lento. "
            "Fila e evento são o jeito de sobreviver a isso — e ticket de 'mensagem sumiu' é clássico."
        ),
        "simple": (
            "SQS: fila. Um produtor, um ou mais consumidores disputam a mensagem. "
            "SNS: megafone (pub/sub). Um evento, vários inscritos. "
            "EventBridge: barramento de eventos com regras (quando X, faça Y)."
        ),
        "deep": (
            "SQS standard (at-least-once, possível duplicata) vs FIFO (ordem, exactly-once aproximado). "
            "Visibility timeout: se o worker morre, a mensagem volta. Por isso o processamento deve ser idempotente. "
            "DLQ: após N receives, vai para investigação — ouro de suporte. "
            "SNS + SQS: fã-out. EventBridge: conteúdo da regra, archive/replay, Pipes. "
            "SFTP 'chegou arquivo' pode virar evento S3 → EventBridge → Lambda. "
            "Diagnóstico: métricas ApproximateNumberOfMessagesVisible, idade da mensagem, erros do consumer."
        ),
        "vocab": [
            ("producer / consumer", "produtor / consumidor"),
            ("visibility timeout", "tempo em que a mensagem fica invisível"),
            ("dead-letter queue", "fila de mensagens mortas"),
            ("fan-out", "um para muitos"),
            ("at-least-once", "pelo menos uma vez"),
        ],
        "activity": (
            "Desenhe: upload S3 → evento → fila SQS → worker (Lambda ou EC2) → DLQ. "
            "Escreva por que o worker precisa ser idempotente em 4 linhas."
        ),
        "failure": (
            "Fila cresce sem parar. Consumer 'está rodando'. 3 hipóteses e a métrica que confirma cada uma."
        ),
        "quiz": [
            "Standard SQS garante ordem?",
            "O que a DLQ evita?",
            "SNS é fila?",
        ],
        "docs": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html",
        "star": "Desenhar retry + DLQ mostra maturidade de Integration Engineer, não só de suporte L1.",
        "review": [
            {"q": "Mensagem duplicada: o que fazer?", "a": "Idempotência no consumer."},
            {"q": "EventBridge vs SNS em uma frase?", "a": "EventBridge filtra e roteia eventos com regras; SNS é pub/sub mais simples."},
            {"q": "Visibility timeout curto demais causa?", "a": "Outro worker pega a mesma mensagem ainda em processamento."},
        ],
    },
    "docker-terraform": {
        "id": "docker-terraform",
        "title": "Docker, Terraform e GitHub Actions",
        "domain": "containers",
        "duration_min": 65,
        "objective": "Erick explica imagem vs container e por que o lab precisa ser `terraform destroy` no fim.",
        "bridge": (
            "'Na minha máquina funciona' é o primo do ticket de homologação. Docker empacota o ambiente. "
            "Terraform torna a conta AWS reproduzível — e destruível."
        ),
        "simple": (
            "Imagem = receita. Container = processo rodando essa receita. "
            "Terraform = você declara o que quer (VPC, bucket) e ele cria/atualiza/apaga. "
            "GitHub Actions = robô que roda testes/plan quando você dá push."
        ),
        "deep": (
            "Dockerfile: FROM mínimo, USER não-root, sem secret em layer, `.dockerignore`. "
            "Tag imutável > `latest` em produção. "
            "Terraform: state é sensível (pode ter secret). Backend remoto (S3+lock) quando sair do solo. "
            "`plan` antes de `apply`. Workspaces ou contas para isolir lab. "
            "CI: rodar `terraform fmt/validate` e testes do script Python. "
            "OIDC do GitHub → role AWS: sem access key no secret do repositório, se possível. "
            "Não comece TODO lab com Terraform no dia 1 se isso travar o aprendizado do serviço — "
            "introduza quando o clique no console já estiver entendido."
        ),
        "vocab": [
            ("image / container", "imagem / contêiner"),
            ("desired state", "estado desejado"),
            ("state file", "arquivo de estado"),
            ("pipeline", "pipeline de CI/CD"),
            ("OIDC", "federação de identidade para CI"),
        ],
        "activity": (
            "Escreva um Dockerfile de 10 linhas para o `summarize_log.py` e um `main.tf` mínimo de um bucket S3 "
            "(sem aplicar ainda se não for o dia). Cole aqui para revisão de segurança."
        ),
        "failure": (
            "O pipeline imprimiu a access key no log porque alguém deu `echo $AWS_SECRET`. "
            "Ações imediatas + como reescrever o workflow."
        ),
        "quiz": [
            "Por que state do Terraform não vai para repo público?",
            "USER root no container: qual o risco?",
            "apply sem plan em conta compartilhada?",
        ],
        "docs": "https://developer.hashicorp.com/terraform/intro e https://docs.docker.com/get-started/",
        "star": "Repo com Dockerfile + Terraform + Actions é o salto de 'estudei AWS' para 'entrego infraestrutura'.",
        "review": [
            {"q": "destroy é opcional no lab?", "a": "Não. É parte do lab."},
            {"q": "latest em produção?", "a": "Evite. Pin a versão."},
            {"q": "Key no GitHub Secrets vs OIDC?", "a": "OIDC é preferível: credencial temporária."},
        ],
    },
    "entrevista-star": {
        "id": "entrevista-star",
        "title": "Entrevista, currículo e método STAR",
        "domain": "ops",
        "duration_min": 45,
        "objective": "Erick tem 4 histórias STAR verdadeiras e um pitch de 60 segundos sem inventar experiência.",
        "bridge": (
            "Seu histórico é forte: suporte, TAM, integrações, comunicação. O buraco de um ano e as entregas "
            "de marketplace precisam de honestidade e ponte — não de omissão constrangedora nem de ficção."
        ),
        "simple": (
            "STAR: Situação, Tarefa, Ação (a sua), Resultado mensurável. "
            "Currículo: uma linha de impacto, não lista de deveres. A vaga dita a ordem das provas."
        ),
        "deep": (
            "Não invente AWS que você não fez. Traduza o que fez: troubleshooting estruturado, SLAs, "
            "stakeholders, REST/SOAP/SFTP, SQL, Python, dono de cliente (TAM). "
            "Gap: 'mantive disciplina operacional em outra atividade e voltei com plano de cloud e portfólio'. "
            "FATEC GTI (dez/2026) é formação em andamento — coloque. "
            "Inglês intermediário: pratique respostas curtas em EN das histórias, não um discurso. "
            "Perguntas clássicas Cloud Support: diagnostique este 403; o que é um SG; como você prioriza tickets; "
            "conte um incidente difícil. Sempre peça dados faltantes — isso é o trabalho."
        ),
        "vocab": [
            ("ownership", "dono do problema"),
            ("stakeholder", "parte interessada"),
            ("root cause", "causa-raiz"),
            ("trade-off", "concessão consciente"),
            ("customer communication", "comunicação com o cliente"),
        ],
        "activity": (
            "Escreva 4 STAR (máx. 8 linhas cada):\n"
            "1) incidente técnico difícil\n"
            "2) cliente irritado / expectativa\n"
            "3) integração (API/SFTP/SQL)\n"
            "4) quando você disse não (risco, prazo, escopo)\n"
            "Eu devolvo feedback sem embelezar o que não está evidenciado."
        ),
        "failure": (
            "Recrutador: 'Então você é sênior de AWS?'. Você fez 4 labs. Como responde com integridade "
            "e ainda assim vende potencial?"
        ),
        "quiz": [
            "O que STAR NÃO é?",
            "Por que copiar palavra da vaga sem evidência quebra confiança?",
            "Como citar o ano fora de TI formal?",
        ],
        "docs": "Leia 3 vagas reais de Cloud Support Engineer (AWS) e extraia verbos — sem mentir no match.",
        "star": "Este próprio módulo vira o pitch.",
        "review": [
            {"q": "Ação no STAR é do time ou sua?", "a": "A sua. Dê crédito ao time, mas deixe clara a sua parte."},
            {"q": "Resultado precisa de número?", "a": "Melhor se tiver. Se não, seja específico no efeito."},
            {"q": "Inventar lab como se fosse emprego?", "a": "Nunca. Lab é lab, e tem valor se bem documentado."},
        ],
    },
    "ha-backup": {
        "id": "ha-backup",
        "title": "Alta disponibilidade, backup e recuperação",
        "domain": "ops",
        "duration_min": 45,
        "objective": "Erick distingue RPO/RTO e desenha backup de um RDS de lab com teste de restore.",
        "bridge": (
            "Cliente de TAM não quer ouvir 'a gente não tem backup'. Cloud Support precisa falar RPO/RTO "
            "em linguagem de negócio e de runbook."
        ),
        "simple": (
            "HA: sobreviver à falha de um pedaço (AZ, instância) sem drama. "
            "Backup: voltar no tempo quando a falha é humana ou de dado. "
            "São coisas diferentes. Multi-AZ não substitui backup."
        ),
        "deep": (
            "RPO: quanto dado você aceita perder. RTO: quanto tempo para voltar. "
            "EC2: 2 AZs + ALB. RDS Multi-AZ é failover, snapshot é backup. "
            "S3 já é 11 noves de durabilidade em região — versionamento protege delete. "
            "Teste de restore é o backup de verdade; snapshot nunca restaurado é fé. "
            "Chaos simples: desligar 1 instância e ver o alarme + o ALB. "
            "Documente o caminho de recuperação no README do projeto."
        ),
        "vocab": [
            ("RPO", "Recovery Point Objective"),
            ("RTO", "Recovery Time Objective"),
            ("failover", "passagem automática para reserva"),
            ("restore drill", "exercício de restauração"),
        ],
        "activity": "Defina RPO/RTO para um lab de tickets SQLite no S3 versionado. Seja numérico e honesto.",
        "failure": "Restore do snapshot foi ok, mas a application secret rodou a versão velha. O que faltou no runbook?",
        "quiz": ["Multi-AZ é backup?", "O que 11 noves de S3 NÃO cobrem?", "Por que testar restore?"],
        "docs": "https://docs.aws.amazon.com/whitepapers/latest/backup-recovery/backup-and-recovery.html",
        "star": "Falar RPO/RTO com calma diferencia Support Engineer de 'reinicia e reza'.",
        "review": [
            {"q": "HA vs backup?", "a": "HA cobre falha de componente; backup cobre perda de dado/tempo."},
            {"q": "Delete malicioso no S3?", "a": "Versioning + MFA delete / Object Lock conforme o caso."},
            {"q": "RTO zero existe de graça?", "a": "Não. Custa desenho e dinheiro."},
        ],
    },
}

ALIASES = {
    "linux": "linux-fundamentos",
    "bash": "linux-fundamentos",
    "linux-fundamentos": "linux-fundamentos",
    "rede": "redes-tcp-dns",
    "redes": "redes-tcp-dns",
    "dns": "redes-tcp-dns",
    "tcp": "redes-tcp-dns",
    "tcp/ip": "redes-tcp-dns",
    "http": "http-rest-tls",
    "https": "http-rest-tls",
    "rest": "http-rest-tls",
    "tls": "http-rest-tls",
    "api": "http-rest-tls",
    "git": "git-github",
    "github": "git-github",
    "python": "python-ops",
    "sql": "sql-dados",
    "banco": "sql-dados",
    "iam": "seguranca-iam",
    "segurança": "seguranca-iam",
    "seguranca": "seguranca-iam",
    "security": "seguranca-iam",
    "custo": "aws-contas-custo",
    "billing": "aws-contas-custo",
    "contas": "aws-contas-custo",
    "organizations": "aws-contas-custo",
    "vpc": "vpc-ec2-ssm",
    "ec2": "vpc-ec2-ssm",
    "ssm": "vpc-ec2-ssm",
    "s3": "s3-cloudfront",
    "cloudfront": "s3-cloudfront",
    "lambda": "lambda-apigw",
    "api gateway": "lambda-apigw",
    "apigateway": "lambda-apigw",
    "cloudwatch": "observabilidade",
    "cloudtrail": "observabilidade",
    "observabilidade": "observabilidade",
    "logs": "observabilidade",
    "sqs": "mensageria",
    "sns": "mensageria",
    "eventbridge": "mensageria",
    "fila": "mensageria",
    "docker": "docker-terraform",
    "terraform": "docker-terraform",
    "cicd": "docker-terraform",
    "ci/cd": "docker-terraform",
    "github actions": "docker-terraform",
    "entrevista": "entrevista-star",
    "star": "entrevista-star",
    "currículo": "entrevista-star",
    "curriculo": "entrevista-star",
    "backup": "ha-backup",
    "ha": "ha-backup",
    "disponibilidade": "ha-backup",
}


def list_lessons() -> list[dict]:
    return [
        {"id": l["id"], "title": l["title"], "domain": l["domain"], "duration_min": l["duration_min"]}
        for l in LESSONS.values()
    ]


def resolve_lesson(theme: str) -> dict | None:
    if not theme:
        return None
    key = theme.strip().lower()
    if key in LESSONS:
        return LESSONS[key]
    if key in ALIASES:
        return LESSONS[ALIASES[key]]
    # fuzzy contains
    for alias, lid in ALIASES.items():
        if alias in key or key in alias:
            return LESSONS[lid]
    for lid, lesson in LESSONS.items():
        if key in lid or key in lesson["title"].lower():
            return lesson
    return None
