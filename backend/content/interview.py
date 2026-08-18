"""Banco de entrevista técnica + comportamental, alinhado ao histórico real do Erick."""

TECHNICAL = [
    {
        "id": "t01",
        "q": "Um cliente diz: 'o site está fora'. Você tem 30 segundos até a primeira pergunta. O que você pergunta e por quê?",
        "look_for": [
            "Escopo (quem, onde, desde quando)",
            "O que mudou",
            "Sintoma objetivo (erro, timeout, 5xx)",
            "Não chutar restart",
        ],
        "sample": (
            "Desde quando, quem é afetado, qual URL, qual erro exato, se DNS resolve, se houve deploy. "
            "Estou delimitando escopo antes de tocar em qualquer coisa."
        ),
    },
    {
        "id": "t02",
        "q": "Explique 401 vs 403 como se eu fosse o analista de negócio e depois como se eu fosse o engenheiro.",
        "look_for": ["Duas linguagens", "authn vs authz"],
        "sample": "Negócio: 401 não reconhecemos você; 403 reconhecemos, mas essa ação não é permitida. Eng: authentication vs authorization.",
    },
    {
        "id": "t03",
        "q": "O que é uma VPC e o que um security group faz que uma NACL não faz igual?",
        "look_for": ["rede isolada", "stateful vs stateless", "nível ENI vs subnet"],
        "sample": "SG stateful na ENI; NACL stateless na subnet. Retorno automático no SG.",
    },
    {
        "id": "t04",
        "q": "Por que não abrimos SSH 22 para 0.0.0.0/0 numa EC2 de laboratório que vai para o GitHub?",
        "look_for": ["superfície de ataque", "SSM", "portfólio demonstra security mindset"],
        "sample": "Qualquer um tenta senha/chave. Session Manager + role elimina a exposição. Recrutador lê o SG.",
    },
    {
        "id": "t05",
        "q": "Cliente: AccessDenied no S3, mas 'eu sou admin'. Como você investiga?",
        "look_for": ["principal diferente", "bucket policy", "KMS", "SCP", "BPA", "não acreditar em 'admin'"],
        "sample": "Admin humano ≠ role da app. Ver encryption, resource policy, CloudTrail.",
    },
    {
        "id": "t06",
        "q": "O que você olha num `curl -Iv https://api.cliente.com`?",
        "look_for": ["DNS time", "TCP connect", "TLS/cert", "HTTP status", "redirect"],
        "sample": "Camada por camada no verbose: resolveu? conectou? handshake? qual cert? qual status?",
    },
    {
        "id": "t07",
        "q": "Lambda atrás de API Gateway devolve 502. Cite 3 causas que NÃO são 'bug na regra de negócio'.",
        "look_for": ["timeout integração", "permissão invoke", "função na VPC sem rede", "exception não tratada", "payload grande"],
        "sample": "Permissão da integração, timeout 29s, ENI/VPC, exception, throttling.",
    },
    {
        "id": "t08",
        "q": "Qual a diferença entre CloudWatch e CloudTrail? Dê um exemplo de ticket para cada.",
        "look_for": ["métrica/log vs auditoria de API"],
        "sample": "Watch: CPU 90%. Trail: quem fez StopLogging às 03:12 UTC.",
    },
    {
        "id": "t09",
        "q": "Explique least privilege com um exemplo de policy ruim e uma boa para 'ler um bucket de logs'.",
        "look_for": ["s3:* vs GetObject/ListBucket no ARN certo", "sem * no resource se possível"],
        "sample": "Ruim: Action * Resource *. Boa: ListBucket no bucket e GetObject no prefixo logs/.",
    },
    {
        "id": "t10",
        "q": "O que é idempotência e por que importa num consumer de SQS?",
        "look_for": ["at-least-once", "duplicata", "mesmo efeito"],
        "sample": "SQS standard pode entregar de novo. Processar duas vezes não pode criar dois pedidos.",
    },
    {
        "id": "t11",
        "q": "Como você controlaria custo numa conta de estudo de 12 semanas?",
        "look_for": ["budget", "MFA", "sem NAT ocioso", "destroy", "uma região", "alarme"],
        "sample": "Budget 5/10, região única, sem NAT, destroy no mesmo dia, tags, e-mail verificado.",
    },
    {
        "id": "t12",
        "q": "Um colega quer commitar o arquivo `.pem` e o `.env` 'só neste PR'. O que você faz?",
        "look_for": ["recusa", "gitignore", "rotação se já vazou", "sem humilhar"],
        "sample": "Bloqueio o merge, explico o risco, ajudo a tirar do histórico se já commitou, rotaciono.",
    },
    {
        "id": "t13",
        "q": "Desenhe (em palavras) o caminho de um GET HTTPS até um nginx numa EC2 pública.",
        "look_for": ["DNS", "TCP", "TLS", "SG/NACL", "rota/IGW", "processo"],
        "sample": "Resolver A → rota até IGW → NACL → SG 443 → processo :443 → resposta inversa (SG stateful).",
    },
    {
        "id": "t14",
        "q": "RDS connection timeout depois de failover Multi-AZ. Hipótese principal?",
        "look_for": ["IP cacheado", "SG por IP", "DNS hostname"],
        "sample": "App cacheou IP. Sempre hostname. SG deve referenciar SG, não IP da ENI antiga.",
    },
    {
        "id": "t15",
        "q": "Como você usaria sua experiência com SOAP/REST/SFTP num time de Cloud Support AWS?",
        "look_for": ["traduzir integrações", "contratos", "timeout/retry", "evidência", "sem inventar AWS sênior"],
        "sample": "Já li contrato, timeout e log de integração. Na AWS isso vira API GW, S3, fila, IAM. Eu começo do contrato e da evidência.",
    },
]

BEHAVIORAL = [
    {
        "id": "b01",
        "q": "Me conte um incidente difícil com cliente no limite. Use STAR. Sem inventar.",
        "look_for": ["ação SUA", "comunicação", "resultado", "aprendizado"],
        "coach": "Se não lembrar número, seja concreto no efeito (desbloqueou go-live, evitou retrabalho).",
    },
    {
        "id": "b02",
        "q": "Você está há mais de um ano fora de uma função formal de TI e faz entregas para marketplaces. Por quê e por que cloud agora?",
        "look_for": ["honestidade", "plano", "FATEC", "portfólio", "sem auto-piedade e sem romance"],
        "coach": "Uma ponte: disciplina operacional + volta estruturada. Não peça desculpas longas.",
    },
    {
        "id": "b03",
        "q": "Descreva um momento em que você disse não a um cliente ou a um colega (risco, prazo, acesso admin).",
        "look_for": ["menor privilégio", "expectativa", "alternativa"],
        "coach": "TAM de verdade sabe recusar admin e oferecer caminho seguro.",
    },
    {
        "id": "b04",
        "q": "Como você lida com um ticket que não é o seu, mas o cliente só fala com você?",
        "look_for": ["ownership", "handoff", "não abandonar", "não assar o outro time"],
        "coach": "Dono da comunicação até o handoff claro.",
    },
    {
        "id": "b05",
        "q": "Me explique um assunto técnico que você aprendeu nas últimas duas semanas, como se eu fosse o hiring manager não-técnico.",
        "look_for": ["simples primeiro", "analogia", "sem mentir profundidade"],
        "coach": "Princípio 2 do mentor: simples, depois profundo se pedirem.",
    },
    {
        "id": "b06",
        "q": "Conflito com desenvolvedor que diz 'é a rede' e o de rede que diz 'é a aplicação'. Seu papel?",
        "look_for": ["evidência", "camadas", "sem lado"],
        "coach": "Você já fez isso como suporte/TAM. Traga evidência, não opinião.",
    },
    {
        "id": "b07",
        "q": "Por que Cloud Support e não já Solutions Architect?",
        "look_for": ["autoconhecimento", "trilha", "não se diminuir"],
        "coach": "Support é a porta honesta: troubleshooting + cliente + AWS. SA é evolução com portfólio.",
    },
    {
        "id": "b08",
        "q": "Como você estuda 11–15h/semana com trabalho de entregas e FATEC?",
        "look_for": ["calendário realista", " ritmos", "energia"],
        "coach": "Mostre o plano semanal. Disciplina é o argumento.",
    },
    {
        "id": "b09",
        "q": "Uma falha sua que afetou alguém. O que mudou depois?",
        "look_for": ["responsabilidade", "prevenção", "sem drama"],
        "coach": "Post-mortem pessoal.",
    },
    {
        "id": "b10",
        "q": "Responda em inglês, 60–90 segundos: tell me about yourself.",
        "look_for": ["estrutura", "inglês intermediário ok se claro", "não inventar AWS sênior"],
        "coach": "Permita erros de sotaque. Cobre clareza e honestidade. Depois corrija 5 palavras.",
    },
]

PITCH_PT = (
    "Sou o Erick, quase 10 anos em TI — service desk, suporte técnico e TAM. "
    "Trabalhei no limite entre cliente, log e integração (REST, SOAP, SFTP, SQL, Python). "
    "Estou concluindo Gestão de TI na FATEC (dez/2026) e reconstruindo a trilha para Cloud Support na AWS, "
    "com laboratório, portfólio e método de troubleshooting. "
    "O objetivo imediato é uma vaga de Cloud Support Engineer; o horizonte é engenharia e arquitetura de soluções."
)

PITCH_EN = (
    "I'm Erick, with almost ten years in IT — service desk, technical support and TAM. "
    "I've worked the boundary between customers, logs and integrations (REST, SOAP, SFTP, SQL, Python). "
    "I'm finishing an IT Management degree (Dec 2026) and rebuilding toward AWS Cloud Support "
    "with labs, a public portfolio and a structured troubleshooting method. "
    "The immediate target is Cloud Support Engineer; the longer path is engineering and solutions architecture."
)
