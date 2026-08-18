# Publicar só no GitHub (sem Render, sem Neon)

O mentor agora é um site estático. O GitHub Pages hospeda a interface. O progresso fica no seu navegador e, se você quiser o mesmo histórico no desktop e no notebook, sincroniza num **Gist secreto** (ainda é GitHub).

Não comece o diagnóstico neste preview da Arena. Publique primeiro.

---

## 1. Criar o repositório

1. Entre em [github.com/new](https://github.com/new).
2. Nome: `mentor-cloud`.
3. Pode ser **Public**. Não há senha nem chave no código — só o material de estudo.
   - Repositório **private** + GitHub Pages exige plano pago.
4. **não** marque README automático.
5. Create repository.

## 2. Enviar esta pasta

No notebook, na pasta `mentor-cloud`:

```bash
git init
git add .
git commit -m "Mentor Cloud no GitHub Pages"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/mentor-cloud.git
git push -u origin main
```

Substitua `SEU_USUARIO`. Se pedir senha, use um Personal Access Token, não a senha da conta.

## 3. Ligar o GitHub Pages

1. No repo: **Settings → Pages**.
2. **Source:** GitHub Actions (não “Deploy from a branch”).
3. Abra a aba **Actions**. O workflow `GitHub Pages` deve aparecer. Se estiver amarelo, clique e dê **Enable**.
4. Espere ficar verde.
5. Volte em **Settings → Pages**. O endereço aparece, algo como:

`https://SEU_USUARIO.github.io/mentor-cloud/`

Favoritar esse link nos dois PCs. É o mentor.

## 4. Sincronizar desktop ↔ notebook (mesmo progresso)

No site, abra **Configurações**.

1. Crie um token só com gist:  
   [github.com/settings/tokens/new?scopes=gist&description=Mentor%20Cloud](https://github.com/settings/tokens/new?scopes=gist&description=Mentor%20Cloud)
2. Expiration: 90 dias ou mais. Marque **somente** `gist`.
3. Generate e copie.
4. Cole no campo **Token GitHub** → **Ativar sincronização**.
5. No outro computador, abra o mesmo site e cole o **mesmo token**.

O app cria/atualiza um Gist **secreto** chamado `mentor-cloud-progress`. Não aparece no perfil público.

Se o token vazar, revogue em Settings → Developer settings → Tokens.

## 5. Aí sim, comece o diagnóstico

Com o link do Pages aberto e o sync ligado, faça as 20 perguntas. O plano de 12 semanas fica salvo e reaparece nos dois aparelhos.

---

## Sem token

Funciona. O progresso fica só naquele navegador. Dá para **Baixar backup** e importar depois (o backup é o JSON).

## Se a Action falhar

- Settings → Actions → General → permita Actions neste repo.
- Settings → Pages → Source tem que ser **GitHub Actions**.
- O site leva 1–2 minutos no primeiro deploy.
