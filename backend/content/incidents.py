"""Incidentes simulados de Cloud Support — causa-raiz oculta até o momento certo."""

INCIDENTS: list[dict] = [
    {
        "id": "inc-s3-403",
        "title": "S3 GetObject 403 para um objeto que 'está lá'",
        "severity": "Sev-3",
        "service": "S3 / IAM / KMS",
        "ticket": (
            "**Case 00018471** · Sev-3 · Empresa: NorteLog\n"
            "**Subject:** Production app cannot download invoices since 06:12 UTC\n\n"
            "Olá, time AWS.\n\n"
            "Nossa aplicação `billing-worker` (ECS) passou a receber `AccessDenied` em "
            "`GetObject` no bucket `nortelog-invoices-prod` para chaves `2026/08/*`. "
            "Ontem funcionava. O objeto aparece no console quando eu, admin, abro. "
            "Não mudamos o código. Precisamos destravar o fechamento fiscal hoje.\n\n"
            "Request ID (exemplo): `X9F2…7QA`  ·  Região: `sa-east-1`  ·  Horário: 06:12–07:40 UTC\n"
            "Mensagem: `An error occurred (AccessDenied) when calling the GetObject operation`\n\n"
            "Por favor tratem com urgência."
        ),
        "customer_facts": [
            "Objeto visível no console para um humano admin",
            "Falha só na role da task ECS",
            "Começou de manhã, 'sem mudança de código'",
            "Prefixo 2026/08/*",
        ],
        "hidden_cause": (
            "Alguém habilitou SSE-KMS com uma CMK nova no prefixo/bucket e a task role "
            "não tem kms:Decrypt. O IAM da aplicação ainda tem s3:GetObject. "
            "Por isso o admin (com permissão na key) vê o objeto e a role não."
        ),
        "red_herrings": [
            "O nome do bucket parece público — não é o problema.",
            "ECS 'sem mudança de código' não significa sem mudança de infra (KMS default encryption).",
        ],
        "hints": [
            "Peça o ARN da role da task e o output completo do erro, inclusive `KMS.NotFound` ou menção a kms se houver.",
            "Compare DefaultEncryption do bucket agora vs ontem (CloudTrail PutBucketEncryption).",
            "Lembre que GetObject + KMS exige decrypt na key, não só s3:GetObject.",
            "Admin no console usa identidade diferente da task role — visível ≠ autorizável pela app.",
        ],
        "good_questions": [
            "A role da task ou o usuário admin?",
            "Houve mudança de encryption, bucket policy, SCP?",
            "CloudTrail no horário?",
            "O 403 é em List, Get, ou os dois?",
        ],
        "resolution": (
            "Conceder kms:Decrypt (e Grant se necessário) na CMK para a task role, "
            "ou voltar para SSE-S3 se a key foi um engano. Validar GetObject com a role, não com o admin. "
            "Prevenir: IaC + checklist de encryption + alarme de AccessDenied."
        ),
        "english_reply": (
            "Thank you for the request ID and timeframe. AccessDenied on GetObject while an admin "
            "can still open the object usually means a different principal or an extra authorization "
            "point (bucket policy, KMS, SCP). I'll compare the task role against the bucket encryption "
            "events around 06:12 UTC and come back with a specific change, not a guess."
        ),
    },
    {
        "id": "inc-ec2-timeout",
        "title": "Site não abre — timeout no navegador",
        "severity": "Sev-2",
        "service": "EC2 / VPC / SG",
        "ticket": (
            "**Case 00019002** · Sev-2 · Empresa: CaféCloud\n"
            "**Subject:** https://app.cafecloud.com.br hangs then fails\n\n"
            "Usuários em São Paulo relatam que o app não carrega desde ~14:00 BRT. "
            "O ping no IP público às vezes responde. A instância no console está `running`, "
            "status checks 2/2. Já reiniciamos o nginx. DNS parece certo (mesmo IP de sempre).\n"
            "Security group tem 80 e 443. Alguém 'deu uma olhada na ACL' hoje de manhã."
        ),
        "customer_facts": [
            "Instância running 2/2",
            "DNS resolve o IP de sempre",
            "Ping intermitente/às vezes",
            "Alguém mexeu em NACL hoje",
            "Nginx foi reiniciado sem efeito",
        ],
        "hidden_cause": (
            "NACL da subnet ficou sem regras de entrada/saída para portas efêmeras de retorno "
            "(1024–65535) ou alguém colocou deny de 443 outbound. NACL é stateless. "
            "SG está ok; por isso 'tem 80 e 443' não basta. Ping (ICMP) não prova HTTPS."
        ),
        "red_herrings": ["Reiniciar nginx", "Status 2/2", "Ping"],
        "hints": [
            "Separe as camadas: DNS ok, ICMP ≠ TCP/443.",
            "Pergunte o que mudou na NACL e peça screenshot/describe das regras de ENTRADA e SAÍDA.",
            "De uma máquina, `curl -Iv --max-time 8 https://IP` vs do Instance Connect/SSM para localhost:443.",
            "Se localhost responde e o mundo não, a falha é caminho de rede (SG/NACL/rota/WAF), não o processo.",
        ],
        "good_questions": [
            "curl local vs remoto?",
            "Diff da NACL?",
            "Isso afeta 1 AZ/subnet ou tudo?",
            "ALB no caminho?",
        ],
        "resolution": (
            "Restaurar NACL allow ephemeral outbound/inbound conforme o sentido do fluxo. "
            "Validar curl externo. Prevenir: mudança de NACL via PR + deny não improvisado no console."
        ),
        "english_reply": (
            "Instance health checks passing tell us the hypervisor side is up, not that TCP/443 "
            "from the internet is allowed. Because NACLs are stateless, a morning change can break "
            "return traffic even if port 443 still appears on the security group. I'll compare path "
            "from the host versus from the internet."
        ),
    },
    {
        "id": "inc-lambda-502",
        "title": "API Gateway 502 intermitente",
        "severity": "Sev-2",
        "service": "Lambda / API Gateway / VPC",
        "ticket": (
            "**Case 00018720** · Sev-2\n"
            "Nossa API `POST /v1/jobs` está devolvendo 502 em ~30% das chamadas desde o deploy de ontem. "
            "O payload é o mesmo. Timeout da função está 15s. Alguns request ids não aparecem no log da Lambda. "
            "A função foi movida para a VPC 'para acessar o Redis'."
        ),
        "customer_facts": [
            "502 intermitente ~30%",
            "Deploy ontem + move para VPC",
            "Alguns request ids NÃO geram log da função",
            "Timeout declarado 15s",
        ],
        "hidden_cause": (
            "Lambda na VPC sem ENI/IP suficiente ou sem rota/NAT/endpoint para o Redis e/ou para CloudWatch; "
            "ou subnet só privada sem NAT e Redis público. Intermitência por exhaustion de ENI/IP da subnet "
            "(muitos cold starts). Request id sem log = invoke nem chegou a correr (permissão/integração) "
            "OU falhou antes do runtime gravar. No cenário deste lab: subnet pequena / IPs esgotados + "
            "falta de endpoint."
        ),
        "red_herrings": ["Payload do cliente", "Timeout 15s vs 29s do API GW (não é o caso de todos)"],
        "hints": [
            "Separe 502 COM log da função vs SEM log.",
            "Pergunte CIDR da subnet, IPs disponíveis, NAT ou endpoint do Redis.",
            "Métricas: ConcurrentExecutions, Duration, Errors, Throttles, e ENI.",
            "Cold start + VPC é um cheiro clássico pós-migrate.",
        ],
        "good_questions": ["Subnet size?", "Redis onde mora?", "Throttles?", "X-Ray/request id com e sem log?"],
        "resolution": (
            "Subnets com IP, endpoints/NAT corretos, talvez Hyperplane ENI ok hoje mas IP still matters "
            "for other resources; reserved concurrency; ou Redis acessível sem NAT caro se possível. "
            "Validar taxa de 502 → 0. Prevenir: load test após mover Lambda para VPC."
        ),
        "english_reply": (
            "A 502 with no Lambda log means we should not start in the business payload. "
            "Yesterday's VPC move is the prime change window. I'll split requests that never start "
            "from those that start and fail, then inspect subnet IPs and the path to Redis."
        ),
    },
    {
        "id": "inc-bill-shock",
        "title": "Fatura inesperada de US$ 94",
        "severity": "Sev-3",
        "service": "Cost Explorer / VPC",
        "ticket": (
            "**Case 00019110**\n"
            "Sou estudante e liguei uma conta para laboratório. O budget de US$ 10 não apitou "
            "(eu acho). A fatura mostra quase 100 dólares. Não criei nada 'grande'. "
            "Tem uma VPC e eu testei internet de uma instância privada."
        ),
        "customer_facts": [
            "Conta de lab",
            "Budget aparentemente mudo",
            "Mencionou instância privada com internet",
            "Acha que não criou nada grande",
        ],
        "hidden_cause": (
            "NAT Gateway ligado 24/7 por vários dias + possivelmente Elastic IP não associado "
            "e/ou Load Balancer de um wizard. Budget sem ação de e-mail ou em conta/região errada, "
            "ou alarme só em custo 'unblended' futuro. NAT é o vilão mais comum de lab."
        ),
        "red_herrings": ["EC2 t2.micro sozinha não explica US$ 94"],
        "hints": [
            "Cost Explorer por SERVIÇO e por USO (NatGateway-Hours, EU-NatGateway, EIPAddress).",
            "Budgets: destinatário confirmou o e-mail? Métrica correta?",
            "Resource inventory: NAT, ALB, RDS, snapshots, unused volumes.",
        ],
        "good_questions": ["Explorer por serviço?", "NAT na VPC?", "E-mail do budget confirmado?"],
        "resolution": (
            "Apagar NAT/EIP/ALB, validar Cost Explorer no dia seguinte, budget com 50% e 80% "
            "e e-mail verificado. Ensinar que 'internet em subnet privada' tem preço."
        ),
        "english_reply": (
            "Let's separate 'I didn't launch a large instance' from 'I launched a managed network "
            "component that bills hourly'. I'll walk you through Cost Explorer by usage type "
            "and then a teardown checklist."
        ),
    },
    {
        "id": "inc-rds-conn",
        "title": "Aplicação não conecta no RDS",
        "severity": "Sev-2",
        "service": "RDS / SG / DNS",
        "ticket": (
            "**Case 00018888**\n"
            "Após janela de manutenção, a API não conecta no Postgres. Erro: `could not translate host name to address` "
            "em alguns pods e `connection timed out` em outros. O endpoint no painel parece o mesmo. "
            "O time de app já rotacionou a senha 'por via das dúvidas'."
        ),
        "customer_facts": [
            "Pós-manutenção",
            "Dois erros diferentes: DNS e timeout",
            "Senha já foi rotacionada (talvez à toa)",
            "Endpoint 'parece' igual",
        ],
        "hidden_cause": (
            "RDS mudou o IP no failover Multi-AZ; quem cacheou IP em vez do hostname quebrou (DNS). "
            "Quem usa o hostname mas está em SG/subnet antiga sem regra para a nova ENI/AZ toma timeout. "
            "A senha nova pode ter gerado UM TERCEIRO sintoma (auth) em quem já passou de rede."
        ),
        "red_herrings": ["Rotacionar senha primeiro"],
        "hints": [
            "Há dois sintomas — trate como dois escopos.",
            "Nunca grave IP de RDS. TTL / cache de CoreDNS.",
            "SG do RDS autoriza o SG dos pods da AZ nova?",
        ],
        "good_questions": [
            "Hostname ou IP no connection string?",
            "Multi-AZ failover ocorreu?",
            "Erro de password em algum pod?",
        ],
        "resolution": (
            "Connection string só com hostname, TTL baixo, SG referencia SG (não IP de pod). "
            "Se a senha foi rotacionada, alinhar o secret. Validar de um pod: `getent hosts` + `nc -vz`."
        ),
        "english_reply": (
            "Two different errors mean two different layers. Name resolution failing is not the same "
            "as a TCP timeout, and neither is fixed by rotating a password first. Let's split the pods "
            "by error type and check whether the maintenance triggered a failover."
        ),
    },
    {
        "id": "inc-iam-confused",
        "title": "Novo analista não vê nenhum EC2",
        "severity": "Sev-4",
        "service": "IAM / Organizations",
        "ticket": (
            "**Case 00017601**\n"
            "Criei um usuário `joao.suporte` com a policy `AmazonEC2ReadOnlyAccess` e ele não lista instâncias. "
            "A tela vem vazia, sem erro claro no console. Na minha conta (admin) eu vejo 12 instâncias. "
            "Ele está na região `us-east-1`. Nossas instâncias de produção estão em `sa-east-1`."
        ),
        "customer_facts": [
            "Policy gerenciada de read EC2 anexada",
            "Admin vê 12 instâncias",
            "João em us-east-1",
            "Prod em sa-east-1",
            "Console 'vazio' sem erro gritante",
        ],
        "hidden_cause": (
            "Região errada no console — o mais comum e humilde. Pode haver um segundo fator: "
            "SCP que nega ec2:Describe* fora de sa-east-1, o que em us-east-1 também esvazia. "
            "Neste caso a causa primária é região; a SCP é o twist se ele mudar de região e ainda falhar."
        ),
        "red_herrings": ["Policy 'deve estar bugada'", "Recriar o usuário"],
        "hints": [
            "Console é regional. Pergunte o seletor no canto direito.",
            "CLI: `aws ec2 describe-instances --region sa-east-1` com o perfil dele.",
            "Se mesmo em sa-east-1 negar, aí sim CloudTrail + SCP.",
        ],
        "good_questions": ["Qual região no canto da tela?", "CLI com região explícita?", "Organizations/SCP?"],
        "resolution": "Trocar região; bookmark; se SCP, alinhar. Treinar o time: console vazio ≠ sem permissão sempre.",
        "english_reply": (
            "An empty EC2 list is often the region selector, not a broken AWS managed policy. "
            "Let's confirm sa-east-1 with the CLI as that user before we change IAM."
        ),
    },
    {
        "id": "inc-cf-tls",
        "title": "Certificado / HTTPS no domínio do cliente",
        "severity": "Sev-3",
        "service": "CloudFront / ACM / DNS",
        "ticket": (
            "**Case 00019333**\n"
            "Configuramos CloudFront na frente do S3. `https://dxxxx.cloudfront.net` funciona. "
            "`https://www.cliente.com` mostra certificado do CloudFront `*.cloudfront.net` e o navegador reclama, "
            "ou às vezes não resolve. O CNAME no DNS aponta para a distribution. ACM foi pedido em sa-east-1."
        ),
        "customer_facts": [
            "Default domain CloudFront ok",
            "Domínio custom quebrado",
            "CNAME existe",
            "ACM em sa-east-1",
        ],
        "hidden_cause": (
            "Certificado ACM para CloudFront TEM de ser emitido em us-east-1 (N. Virginia). "
            "Além disso o alternate domain name (CNAME) precisa estar na distribution e o certificado "
            "anexado. Sem isso o handshake serve o cert default *.cloudfront.net."
        ),
        "red_herrings": ["S3 bucket policy", "BPA"],
        "hints": [
            "Onde o ACM do CloudFront precisa viver? Vale confirmar na doc oficial hoje.",
            "Alternate domain names (CNAMEs) na aba da distribution?",
            "`curl -Iv https://www.cliente.com` e olhe o certificado servido / SNI.",
        ],
        "good_questions": ["Região do certificado ACM?", "Alias/CNAME e APEX?", "Status do ACM?"],
        "resolution": "Emitir/validar cert em us-east-1, associar, esperar deploy da distribution, validar TLS.",
        "english_reply": (
            "If the default *.cloudfront.net name works but your vanity domain serves the default "
            "certificate, we should look at the certificate region and the alternate domain names "
            "on the distribution before touching the S3 origin."
        ),
    },
    {
        "id": "inc-trail-delete",
        "title": "Alguém desligou o CloudTrail",
        "severity": "Sev-1",
        "service": "CloudTrail / IAM / Security",
        "ticket": (
            "**Case 00019999** · Sev-1 · Security IR\n"
            "Nosso SIEM parou de ver eventos. O trail `org-main` está `stopped` ou sumiu da conta de log. "
            "Há um `StopLogging` suspeito. CPU de algumas EC2 subiu. Pedimos orientação AGORA."
        ),
        "customer_facts": [
            "Trail parado",
            "StopLogging observado",
            "CPU alta em EC2",
            "Tratado como IR, não como 'lab'",
        ],
        "hidden_cause": (
            "Credencial comprometida (access key antiga de um usuário IAM) com permissão demais. "
            "Ator parou o trail para cobrir rastros e subiu mineração (CPU). "
            "Pode haver role assumida depois. Causa operacional + segurança."
        ),
        "red_herrings": ["Só 'reiniciar o trail' e ir embora"],
        "hints": [
            "Isto é incidente de segurança. Contenha antes de 'consertar o log' só.",
            "CloudTrail de organização / trail em outra conta pode ainda ter o StopLogging.",
            "Quem foi o principal do StopLogging? Key velha? Desative a key, não só delete o usuário depois.",
            "CPU alta + trail off = considere crypto mining. Isole SG, instance profile, snapshots forense.",
        ],
        "good_questions": [
            "Trail organizacional ainda registra?",
            "Principal do StopLogging?",
            "Keys ativas e último uso?",
            "Instâncias novas no Trail de ontem?",
        ],
        "resolution": (
            "Conter (key, SG, quarantine), preservar evidência, reabilitar logging em conta segura, "
            "rodar credential report, rotate, post-mortem sem culpa, SCP para impedir StopLogging."
        ),
        "english_reply": (
            "Stopping CloudTrail plus a CPU spike is an incident response problem, not a monitoring "
            "glitch. We'll preserve evidence, identify the principal that called StopLogging, "
            "and contain credentials before we treat the compute symptom."
        ),
    },
]


def get_incident(index: int | None = None, incident_id: str | None = None) -> dict | None:
    if incident_id:
        for inc in INCIDENTS:
            if inc["id"] == incident_id:
                return inc
    if index is not None and 0 <= index < len(INCIDENTS):
        return INCIDENTS[index]
    return None
