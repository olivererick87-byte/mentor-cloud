# Mentor Cloud — Erick Oliveira Santos

Mentor de estudos para voltar ao mercado como **Cloud Support Engineer** (AWS). Roda inteiro no navegador. Hospeda no **GitHub Pages**. Progresso sincroniza com um **Gist secreto**.

## Publicar (o caminho certo)

Siga **[DEPLOY.md](DEPLOY.md)**. Resumo:

1. Suba este repo no GitHub.
2. Settings → Pages → Source = GitHub Actions.
3. Abra `https://SEU_USUARIO.github.io/mentor-cloud/`.
4. Em Configurações, cole um token com escopo **somente gist** para o notebook e o desktop terem o mesmo progresso.
5. Só então faça o diagnóstico.

## Comandos no chat

`Planejar minha semana` · `Aula sobre [tema]` · `Laboratório de [tema]` · `Me dê um incidente` · `Simular entrevista` · `Revisar meu projeto` · `Revisar meu currículo` · `Status`

Nunca cole access key da AWS, senha ou `.pem` no chat. Token do GitHub só no campo de Configurações.

## Desenvolvimento local

Abra `frontend/index.html` por um servidor estático (não precisa de Python):

```bash
cd frontend && python3 -m http.server 8000
```

O backend FastAPI em `backend/` é opcional (legado). O produto é a pasta `frontend/`.
