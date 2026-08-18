"""Laboratórios seguros, reproduzíveis, com limpeza e custo."""

LABS: dict[str, dict] = {
    "linux-local": {
        "id": "linux-local",
        "title": "Laboratório: Linux local — evidência em 30 minutos",
        "domain": "linux",
        "duration_min": 40,
        "cost": "US$ 0 (sua máquina, WSL ou VM local)",
        "free_tier": True,
        "objective": "Produzir um mini runbook pessoal de diagnóstico Linux com saídas reais.",
        "architecture": "Workstation → shell Bash → sistema de arquivos + journal/processos. Sem nuvem.",
        "prereqs": [
            "Linux, WSL2 Ubuntu ou VM",
            "Usuário sem necessidade de root para a maior parte (sudo só se precisar)",
        ],
        "steps": [
            "Crie `~/cloud-labs/linux-01` e um arquivo `EVIDENCIAS.md`.",
            "Colete identidade e host: `hostnamectl` ou `uname -a`, `whoami`, `id`.",
            "Disco e memória: `df -h`, `free -h`.",
            "Top 5 processos por memória.",
            "Crie `sample.log` com 20 linhas misturando INFO/ERROR. Use `grep -c ERROR sample.log`.",
            "Permissões: `chmod 600 EVIDENCIAS.md` e explique o `ls -l`.",
            "Opcional: `ss -lptn` e descreva o que está escutando.",
        ],
        "validation": [
            "EVIDENCIAS.md tem os comandos E um recorte da saída (sem dados pessoais demais).",
            "Você explica chmod 600 em uma frase.",
            "Há pelo menos um ERROR contado via grep.",
        ],
        "failures": [
            "Simule `chmod 000 EVIDENCIAS.md` e recupere. Documente o caminho.",
            "Tente `cat` num arquivo inexistente e registre o exit code (`echo $?`).",
        ],
        "cleanup": [
            "Remova só o que você criou: `rm -rf ~/cloud-labs/linux-01` se quiser.",
            "Não há recurso de nuvem.",
        ],
        "security": [
            "Não cole senhas no EVIDENCIAS.md.",
            "Não publique logs com IP interno de empregador antigo.",
        ],
        "iac": False,
        "docs": "man grep, man chmod, man ss",
    },
    "git-portfolio": {
        "id": "git-portfolio",
        "title": "Laboratório: repositório de portfólio",
        "domain": "git",
        "duration_min": 40,
        "cost": "US$ 0",
        "free_tier": True,
        "objective": "Publicar um GitHub limpo que um recrutador entenda em 60 segundos.",
        "architecture": "Laptop → Git → GitHub (repo público) → Pull Request.",
        "prereqs": ["Conta GitHub", "git instalado", "Nenhum secret na pasta"],
        "steps": [
            "Crie `erick-cloud-journey` local e no GitHub (sem README automático se preferir controlar).",
            "Adicione `.gitignore` com `.env`, `*.pem`, `.aws/`, `.terraform/`, `__pycache__/`.",
            "README.md em português: quem você é (sem inventar), objetivo Cloud Support, como estudar, status.",
            "Bloco curto em inglês no topo ou no final (5–8 linhas).",
            "Pasta `labs/` com um placeholder e `docs/estudo.md`.",
            "Branch `docs/initial-readme`, abra PR, faça merge.",
            "Ative 2FA no GitHub se ainda não tiver.",
        ],
        "validation": [
            "URL pública abre e o README se entende sem clicar em mais nada.",
            "Não há arquivo de credencial.",
            "Histórico tem pelo menos 2 commits e 1 PR.",
        ],
        "failures": [
            "Simule (sem push) um `.env` no staging e recuse o commit. Mostre `git status`.",
        ],
        "cleanup": ["Nada para destruir na AWS. Repo fica — é o portfólio."],
        "security": [
            "2FA no GitHub.",
            "Nunca force push na main depois que outra pessoa existir — aqui só você, mas treine o hábito.",
        ],
        "iac": False,
        "docs": "https://docs.github.com/en/repositories/creating-and-managing-repositories",
    },
    "vpc-ec2-ssm": {
        "id": "vpc-ec2-ssm",
        "title": "Laboratório: EC2 privada + Session Manager",
        "domain": "aws",
        "duration_min": 90,
        "cost": "Free tier se t2.micro/t3.micro e < 750h. NAT Gateway NÃO entra neste lab (custa caro).",
        "free_tier": True,
        "objective": "Acessar uma EC2 sem SSH público, usando SSM, e destruir tudo no mesmo dia.",
        "architecture": (
            "VPC 10.0.0.0/16 → subnet pública (só endpoints ou, se precisar, uma ENI) + "
            "subnet privada 10.0.2.0/24 → EC2 Amazon Linux com instance profile SSM → "
            "VPC endpoints interface: ssm, ssmmessages, ec2messages (+ gateway S3 opcional). "
            "Sem IGW na route da privada. Sem porta 22 aberta. Sem NAT Gateway."
        ),
        "prereqs": [
            "Conta AWS com MFA e budget de US$ 5",
            "AWS CLI configurado via SSO ou usuário de lab (não root)",
            "Permissão para IAM, EC2, VPC, SSM",
            "Região única escolhida (anote)",
            "Validar nomes de serviço e preços na documentação oficial do dia",
        ],
        "steps": [
            "Anote região e horário de início no lab-diary.",
            "Crie VPC, 2 subnets em AZs diferentes se possível; use uma privada para a EC2.",
            "Security group da EC2: NENHUMA entrada 22; saída 443 para os endpoints (ou SG dos endpoints).",
            "Crie endpoints SSM na VPC (interface) com SG que aceite 443 vindo da EC2.",
            "Role IAM `lab-ec2-ssm` com política gerenciada AmazonSSMManagedInstanceCore. Sem outras policies largas.",
            "Lance Amazon Linux (free tier) com esse instance profile, EBS gp3 pequeno, IMDSv2 required.",
            "Espere o agente aparecer em Fleet Manager / Session Manager (pode levar alguns minutos).",
            "Abra sessão, rode `hostname && whoami && curl -s http://169.254.169.254/latest/meta-data/iam/security-credentials/ || true`.",
            "Preferir IMDSv2: token PUT. Confirme que não há access key permanente.",
            "Tire evidências (texto) para o README do lab.",
        ],
        "validation": [
            "Session Manager conecta.",
            "SG não tem 22/tcp de 0.0.0.0/0.",
            "Não existe NAT Gateway neste lab.",
            "Você explica por que a instância não precisa de IP público.",
        ],
        "failures": [
            "Pare o SSM agent (`sudo systemctl stop amazon-ssm-agent`) e veja o sintoma no console. Suba de novo.",
            "Remova a role e veja 'instance not available'. Recoloque. Documente.",
        ],
        "cleanup": [
            "Terminate a EC2.",
            "Delete os 3 VPC endpoints.",
            "Delete a role e instance profile.",
            "Delete SG, subnets, route tables extras, VPC.",
            "Confirme no console EC2 e VPC que zerou. Confira Billing no dia seguinte.",
        ],
        "security": [
            "Sem chave SSH se não precisar; se criar, NÃO commitar o .pem.",
            "IMDSv2 required.",
            "Role mínima.",
        ],
        "iac": (
            "Opcional na segunda passagem: Terraform com `terraform destroy` obrigatório. "
            "Não comece por IaC se VPC ainda estiver confusa — entenda o clique, depois codifique."
        ),
        "docs": "https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-getting-started.html",
    },
    "s3-seguro": {
        "id": "s3-seguro",
        "title": "Laboratório: S3 privado, versionamento e presigned URL",
        "domain": "aws",
        "duration_min": 50,
        "cost": "Quase zero (centavos se muito request). Sem CloudFront neste lab para baratear.",
        "free_tier": True,
        "objective": "Guardar um objeto privado e compartilhá-lo por tempo limitado, como em suporte.",
        "architecture": "Usuário IAM de lab → bucket privado (BPA + versioning + SSE-S3) → objeto evidencias/ticket-001.txt → presigned GET.",
        "prereqs": ["AWS CLI", "Budget ativo", "Usuário sem Administrator se possível (S3 + IAM read)"],
        "steps": [
            "Crie bucket com nome global único. Região da sua escolha. Block Public Access ON.",
            "Ative versionamento e default encryption SSE-S3.",
            "Suba um arquivo de evidência fictícia (sem dado real de cliente).",
            "Tente GetObject com um perfil sem permissão — deve 403.",
            "Gere presigned URL de 300 segundos e teste.",
            "Espere expirar e teste de novo (deve falhar).",
            "Faça overwrite do objeto e liste versões.",
        ],
        "validation": [
            "BPA on, listagem pública falha.",
            "URL expirada falha.",
            "Há pelo menos 2 versões do objeto.",
        ],
        "failures": [
            "Adicione uma bucket policy deny para o seu user e diagnostique o 403 (depois remova).",
        ],
        "cleanup": [
            "Delete todas as versões (não só o delete marker).",
            "Delete o bucket.",
            "Confirme que o `ls` na CLI não lista o bucket.",
        ],
        "security": [
            "Sem ACL pública.",
            "Sem política `Principal: *`.",
            "Nome do bucket não precisa ser secreto, conteúdo sim.",
        ],
        "iac": "Segunda passagem: aws_s3_bucket + public_access_block + versioning em Terraform.",
        "docs": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/ShareObjectPreSignedURL.html",
    },
    "iam-menor-privilegio": {
        "id": "iam-menor-privilegio",
        "title": "Laboratório: policy mínima e AccessDenied",
        "domain": "seguranca",
        "duration_min": 50,
        "cost": "US$ 0",
        "free_tier": True,
        "objective": "Ler um AccessDenied e corrigir com o menor allow possível — não com AdministratorAccess.",
        "architecture": "Usuário ou role `lab-support` → policy iterativa → um bucket de teste + DescribeInstances.",
        "prereqs": ["Permissão para IAM limitado ou use uma conta 100% sandbox"],
        "steps": [
            "Crie um usuário ou role de experimento (nunca root).",
            "Anexe só `ec2:DescribeInstances` num único recurso `*`.",
            "Tente `s3:ListBucket` e capture o erro completo.",
            "Adicione só o action que faltou, no ARN do bucket de lab.",
            "Ative MFA no usuário humano.",
            "Gere um Credential Report e note se há key com mais de 90 dias (se houver, apague).",
        ],
        "validation": [
            "Existe evidência do AccessDenied original (mensagem).",
            "A policy final NÃO contém `Action: *` nem `AdministratorAccess`.",
            "MFA visível.",
        ],
        "failures": [
            "Coloque um Deny explícito no mesmo action do Allow e preveja o resultado antes de testar.",
        ],
        "cleanup": ["Apague users/keys de lab. Não deixe access key viva."],
        "security": [
            "Nenhuma key no Git.",
            "Se gerou key para CLI, prefira SSO. Se criou, apague ao final.",
        ],
        "iac": False,
        "docs": "https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html",
    },
    "lambda-http": {
        "id": "lambda-http",
        "title": "Laboratório: API HTTP mínima (Lambda + API Gateway)",
        "domain": "aws",
        "duration_min": 70,
        "cost": "Free tier costuma cobrir. Cuidado com loops e logs sem retenção.",
        "free_tier": True,
        "objective": "Expor GET /health e GET /echo que devolve JSON, com log e request id.",
        "architecture": "Cliente curl → API Gateway HTTP API → Lambda Python → CloudWatch Logs (retenção 7 dias).",
        "prereqs": ["IAM para Lambda, API GW, logs", "Python básico", "Budget"],
        "steps": [
            "Função `lab_health` com handler que responde 200 `{\"status\":\"ok\"}`.",
            "Timeout 5s, memória 128 MB, role só com AWSLambdaBasicExecutionRole.",
            "HTTP API com rota GET /health. Sem authorizer neste lab (é público — não coloque secret no código).",
            "Ative log com retenção 7 dias (não 'never expire').",
            "Chame com curl, anote request id e ache a linha no CloudWatch.",
            "Quebre o código de propósito (exception) e observe 502 + stack no log.",
            "Corrija.",
        ],
        "validation": [
            "curl /health → 200 JSON.",
            "Você achou o request id no log.",
            "Retenção de log = 7 dias.",
        ],
        "failures": [
            "Suba o timeout da integração vs o da função de forma inconsistente e explique o 504.",
        ],
        "cleanup": [
            "Delete API, função, log group, role.",
            "Confirme que não restou Function URL esquecida.",
        ],
        "security": [
            "Nenhum secret no código.",
            "API pública só devolve health. Não conecte em RDS neste lab.",
        ],
        "iac": "Terceira passagem: SAM ou Terraform. Só depois do clique estar claro.",
        "docs": "https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api.html",
    },
    "observabilidade-alarme": {
        "id": "observabilidade-alarme",
        "title": "Laboratório: alarme e runbook",
        "domain": "ops",
        "duration_min": 45,
        "cost": "SNS e alarme: praticamente zero. Evite métricas custom em alta frequência.",
        "free_tier": True,
        "objective": "Um alarme real no e-mail e um runbook no GitHub.",
        "architecture": "Métrica (EC2 CPU ou Lambda Errors) → Alarme CloudWatch → SNS e-mail → runbook.md no repo.",
        "prereqs": ["Um recurso de lab existente OU métrica de billing EstimatedCharges"],
        "steps": [
            "Crie tópico SNS e confirme a inscrição do e-mail.",
            "Alarme simples (ex.: EstimatedCharges > 5 USD ou Invocations de Lambda de lab).",
            "Dispare um teste (ou estado de alarme forçado) e receba o e-mail.",
            "Escreva `runbooks/cpu-alta.md` no seu repo com o método de 8 passos de troubleshooting.",
        ],
        "validation": ["E-mail recebido", "Runbook no GitHub", "Alarme tem descrição útil"],
        "failures": ["Crie um alarme sem ação e explique por que é inútil."],
        "cleanup": ["Delete alarme e tópico SNS se não for manter o budget."],
        "security": ["E-mail do alarme pode revelar account id — ok, não é secret, mas não reencaminhe a esmo."],
        "iac": False,
        "docs": "https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html",
    },
    "python-log-triage": {
        "id": "python-log-triage",
        "title": "Laboratório: triagem de log com Python",
        "domain": "python",
        "duration_min": 50,
        "cost": "US$ 0",
        "free_tier": True,
        "objective": "Um script testável que resume erros — peça de portfólio.",
        "architecture": "arquivo .log → summarize_log.py → stdout JSON + exit code.",
        "prereqs": ["Python 3", "git"],
        "steps": [
            "Gere um log sintético com request ids, 200 e 500.",
            "Script com argparse, encoding resiliente, saída JSON: counts, top 3 erros, primeiros request ids de 5xx.",
            "Exit 0 se não houver ERROR; 2 se houver (útil em CI).",
            "2 testes manuais ou pytest.",
            "README com exemplo de uso e limitação (não é um SIEM).",
        ],
        "validation": ["Repo atualizado", "JSON de exemplo colado", "Trata arquivo inexistente com exit 1"],
        "failures": ["Arquivo em UTF-16. O script não pode morrer sem mensagem."],
        "cleanup": ["Nada na nuvem."],
        "security": ["Não commitar logs reais de empregador."],
        "iac": False,
        "docs": "https://docs.python.org/3/library/argparse.html",
    },
    "sqs-dlq": {
        "id": "sqs-dlq",
        "title": "Laboratório: SQS + DLQ e idempotência",
        "domain": "aws",
        "duration_min": 60,
        "cost": "Free tier SQS é folgado. Delete as filas no fim.",
        "free_tier": True,
        "objective": "Ver uma mensagem má ir para a DLQ e explicar por quê.",
        "architecture": "Produtor CLI → fila principal (maxReceiveCount=3) → DLQ. Consumer Python local que falha em payload ruim.",
        "prereqs": ["AWS CLI", "Python", "Permissão SQS limitada às duas filas"],
        "steps": [
            "Crie DLQ e fila principal com redrive policy.",
            "Envie 1 mensagem boa e 1 ruim.",
            "Consumer: boa = delete; ruim = explode (não delete).",
            "Observe a mensagem ruim aparecer na DLQ após 3 receives.",
            "Documente visibility timeout escolhido.",
        ],
        "validation": ["Print da DLQ com a mensagem ruim", "Mensagem boa não duplicou efeito (idemp.)"],
        "failures": ["Visibility timeout de 1 segundo com processamento de 5s — descreva o caos."],
        "cleanup": ["Purge e delete as duas filas."],
        "security": ["Policy da fila não deve ser Principal *."],
        "iac": "Opcional.",
        "docs": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html",
    },
    "rds-backup": {
        "id": "rds-backup",
        "title": "Laboratório leve: backup e restore (SQLite + S3) — sem RDS caro",
        "domain": "ops",
        "duration_min": 45,
        "cost": "Centavos de S3. Evitamos RDS neste lab inicial de propósito (custo e complexidade).",
        "free_tier": True,
        "objective": "Provar RPO/RTO com restore de verdade, sem gastar com Multi-AZ.",
        "architecture": "SQLite local → snapshot timestamped → S3 versionado → restore em pasta nova → checagem SQL.",
        "prereqs": ["Lab s3-seguro feito ou bucket temporário", "sqlite3"],
        "steps": [
            "Crie db de tickets.",
            "Script `backup.py` envia snapshot nomeado por UTC.",
            "Apague uma tabela 'sem querer'.",
            "Restaure em outro caminho e prove que o dado voltou.",
            "Anote RPO (intervalo do backup) e RTO (tempo que você levou).",
        ],
        "validation": ["Restore testado", "Números de RPO/RTO no README"],
        "failures": ["Restaure o snapshot ERRADO (mais velho) e mostre como você percebeu."],
        "cleanup": ["Delete objetos e bucket se for só deste lab."],
        "security": ["DB fictício. Sem PII real."],
        "iac": False,
        "docs": "Princípio: backup sem restore testado não é backup.",
    },
}

LAB_ALIASES = {
    "linux": "linux-local",
    "git": "git-portfolio",
    "github": "git-portfolio",
    "vpc": "vpc-ec2-ssm",
    "ec2": "vpc-ec2-ssm",
    "ssm": "vpc-ec2-ssm",
    "s3": "s3-seguro",
    "iam": "iam-menor-privilegio",
    "lambda": "lambda-http",
    "api": "lambda-http",
    "cloudwatch": "observabilidade-alarme",
    "alarme": "observabilidade-alarme",
    "python": "python-log-triage",
    "log": "python-log-triage",
    "sqs": "sqs-dlq",
    "fila": "sqs-dlq",
    "backup": "rds-backup",
    "rds": "rds-backup",
}


def list_labs() -> list[dict]:
    return [
        {
            "id": l["id"],
            "title": l["title"],
            "domain": l["domain"],
            "duration_min": l["duration_min"],
            "cost": l["cost"],
            "free_tier": l["free_tier"],
        }
        for l in LABS.values()
    ]


def resolve_lab(theme: str) -> dict | None:
    if not theme:
        return None
    key = theme.strip().lower()
    if key in LABS:
        return LABS[key]
    if key in LAB_ALIASES:
        return LABS[LAB_ALIASES[key]]
    for alias, lid in LAB_ALIASES.items():
        if alias in key:
            return LABS[lid]
    for lid, lab in LABS.items():
        if key in lid or key in lab["title"].lower():
            return lab
    return None
