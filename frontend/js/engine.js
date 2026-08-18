/* Motor local do Mentor Cloud — espelho do backend Python, roda no navegador. */
(function (global) {
  const C = () => global.MENTOR_CONTENT;
  const db = () => global.MentorDB;

  function fold(text) {
    return String(text || "")
      .trim()
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function listLessons() {
    return Object.values(C().lessons).map((l) => ({
      id: l.id,
      title: l.title,
      domain: l.domain,
      duration_min: l.duration_min,
    }));
  }

  function listLabs() {
    return Object.values(C().labs).map((l) => ({
      id: l.id,
      title: l.title,
      domain: l.domain,
      duration_min: l.duration_min,
      cost: l.cost,
      free_tier: l.free_tier,
    }));
  }

  function resolveLesson(theme) {
    if (!theme) return null;
    const key = String(theme).trim().toLowerCase();
    const L = C().lessons;
    const A = C().lessonAliases;
    if (L[key]) return L[key];
    if (A[key]) return L[A[key]];
    for (const [alias, lid] of Object.entries(A)) {
      if (alias.includes(key) || key.includes(alias)) return L[lid];
    }
    for (const [lid, lesson] of Object.entries(L)) {
      if (key.includes(lid) || lid.includes(key) || lesson.title.toLowerCase().includes(key)) return lesson;
    }
    return null;
  }

  function resolveLab(theme) {
    if (!theme) return null;
    const key = String(theme).trim().toLowerCase();
    const L = C().labs;
    const A = C().labAliases;
    if (L[key]) return L[key];
    if (A[key]) return L[A[key]];
    for (const [alias, lid] of Object.entries(A)) {
      if (key.includes(alias) || alias.includes(key)) return L[lid];
    }
    for (const [lid, lab] of Object.entries(L)) {
      if (key.includes(lid) || lab.title.toLowerCase().includes(key)) return lab;
    }
    return null;
  }

  function getQuestion(i) {
    const qs = C().questions;
    return i >= 0 && i < qs.length ? qs[i] : null;
  }

  function scoreAnswer(q, optionId) {
    const opt = (q.options || []).find((o) => o.id === optionId);
    return opt ? Number(opt.score || 0) : 0;
  }

  function computeDomainScores(answers) {
    const buckets = {};
    Object.keys(C().domains).forEach((d) => (buckets[d] = []));
    const qmap = {};
    C().questions.forEach((q) => (qmap[q.id] = q));
    (answers || []).forEach((a) => {
      const q = qmap[a.question_id];
      if (q) buckets[q.domain].push(Number(a.score || 0));
    });
    const scores = {};
    Object.keys(buckets).forEach((d) => {
      const vals = buckets[d];
      scores[d] = vals.length ? Math.round((100 * vals.reduce((s, v) => s + v, 0)) / (2 * vals.length)) : 0;
    });
    return scores;
  }

  function interpretLevel(score) {
    if (score >= 75) return "avancado";
    if (score >= 40) return "intermediario";
    return "base";
  }

  function diagnosticSummary(scores) {
    const lines = [
      "## Resultado do diagnóstico",
      "",
      "Não tratei cargo anterior como prova de conhecimento. Isto é o que as respostas mostraram:",
      "",
    ];
    const weak = [];
    const strong = [];
    Object.entries(C().domains).forEach(([domain, label]) => {
      const s = scores[domain] || 0;
      const level = interpretLevel(s);
      const bar = "█".repeat(Math.floor(s / 10)) + "░".repeat(10 - Math.floor(s / 10));
      lines.push(`- **${label}**: ${s}/100 · \`${bar}\` · trilha *${level}*`);
      if (s < 40) weak.push(label);
      if (s >= 75) strong.push(label);
    });
    lines.push("");
    if (strong.length) lines.push(`**Base já demonstrada:** ${strong.join(", ")}.`);
    if (weak.length) lines.push(`**Vamos construir com mais laboratório:** ${weak.join(", ")}.`);
    lines.push("");
    lines.push("Isso alimenta o plano de 12 semanas. Nada aqui é sentença — é ponto de partida. Em Cloud Support, o que conta é hipótese + evidência.");
    return lines.join("\n");
  }

  function adjustWeek(week, scores) {
    const w = JSON.parse(JSON.stringify(week));
    w.hours = Object.assign({}, week.hours);
    w.adjustment = [];
    (week.domains || []).forEach((domain) => {
      const score = (scores || {})[domain] ?? 40;
      const level = interpretLevel(score);
      if (level === "base") {
        w.adjustment.push(`${domain}: score ${score} — mantenha a teoria mínima e AUMENTE o lab; não pule o básico.`);
        if (w.hours.teoria) w.hours.teoria = Math.min(5, (w.hours.teoria || 3) + 1);
      } else if (level === "avancado") {
        w.adjustment.push(`${domain}: score ${score} — pule a intro longa; troque 2h de teoria por incidente extra.`);
        if (w.hours.teoria > 2) {
          w.hours.teoria -= 1;
          w.hours.lab = (w.hours.lab || 7) + 1;
        }
      } else {
        w.adjustment.push(`${domain}: score ${score} — trilha padrão, com quiz obrigatório.`);
      }
    });
    let total = Object.values(w.hours).reduce((a, b) => a + b, 0);
    if (total < 11) w.hours.lab = (w.hours.lab || 7) + (11 - total);
    total = Object.values(w.hours).reduce((a, b) => a + b, 0);
    if (total > 15) w.hours.lab = Math.max(5, (w.hours.lab || 7) - (total - 15));
    w.hours_total = Object.values(w.hours).reduce((a, b) => a + b, 0);
    return w;
  }

  function buildPlan(scores) {
    return C().baseWeeks.map((w) => adjustWeek(w, scores || {}));
  }

  function planMarkdown(plan, scores) {
    const lines = [
      "## Plano inicial de 12 semanas",
      "",
      "Carga-alvo: **11–15 h/semana**. Proporção: ~30% teoria, ~70% prática. Ajustado pelo diagnóstico — não pelo cargo que você já teve.",
      "",
    ];
    if (scores) {
      lines.push("Ajustes usam seus scores por domínio. Podemos recalibrar com o comando **Status**.", "");
    }
    plan.forEach((w) => {
      const hours = Object.entries(w.hours || {})
        .map(([k, v]) => `${k} ${v}h`)
        .join(", ");
      lines.push(`### Semana ${w.week} — ${w.title}`);
      lines.push(`- **Foco:** ${w.focus}`);
      lines.push(`- **Horas:** ${hours} (total ~${w.hours_total || ""}h)`);
      lines.push(`- **Aulas:** ${(w.lessons || []).join(", ")}`);
      lines.push(`- **Labs:** ${(w.labs || []).join(", ")}`);
      lines.push(`- **Entrega:** ${w.deliverable}`);
      lines.push(`- **Inglês:** ${w.english}`);
      if (w.adjustment && w.adjustment.length) {
        lines.push("- **Calibragem:**");
        w.adjustment.forEach((n) => lines.push(`  - ${n}`));
      }
      lines.push("");
    });
    lines.push(
      "Depois da semana 12 o horizonte permanece aberto: Cloud Engineer, TAM Cloud, Integration/Solutions Engineer, Solutions Architect. Não fechamos essa porta."
    );
    lines.push("");
    lines.push(
      "Comandos úteis: `Aula sobre [tema]`, `Laboratório de [tema]`, `Me dê um incidente`, `Planejar minha semana`, `Simular entrevista`, `Status`."
    );
    return lines.join("\n");
  }

  function weekSchedule(week, availableHours) {
    const hours = Math.max(11, Math.min(15, parseInt(availableHours || 13, 10)));
    const labH = week.hours.lab || 8;
    const th = week.hours.teoria || 3;
    const rh = (week.hours.revisao || 2) + (week.hours.entrevista || 0);
    const base = Math.max(1, Object.values(week.hours).reduce((a, b) => a + b, 0));
    const scale = hours / base;
    const h = (x) => Math.max(1, Math.round(x * scale));
    const blocks = [
      ["Segunda", h(th * 0.6), "Teoria mínima + vocabulário. Sem tutorial infinito."],
      ["Terça", h(labH * 0.35), "Lab parte 1 — setup, MFA/custo, primeiros passos."],
      ["Quarta", h(labH * 0.35), "Lab parte 2 — falha simulada e evidências."],
      ["Quinta", h(rh * 0.5 + 1), "Quiz + inglês técnico (ler docs / ticket curto)."],
      ["Sábado", h(labH * 0.3 + rh * 0.5), "Fechar entrega, README, destroy/cleanup, Status com o mentor."],
      ["Domingo", 0, "Folga ou revisão leve de 20 min se a energia estiver alta."],
    ];
    const lines = [
      `## Agenda da semana ${week.week} — ${week.title}`,
      `Carga combinada: **${hours} h** (dentro de 11–15).`,
      "",
      "| Dia | Horas | Bloco |",
      "|---|---:|---|",
    ];
    blocks.forEach(([day, hh, desc]) => lines.push(`| ${day} | ${hh} | ${desc} |`));
    lines.push("", `**Entrega da semana:** ${week.deliverable}`, "");
    lines.push("Se a energia estiver baixa num dia útil, troque teoria por 25 min de quiz — não zere a semana. Consistência vence heroísmo.");
    return lines.join("\n");
  }

  function ensureTopics() {
    if (db().listTopics().length) return;
    C().defaultTopics.forEach((t) => db().upsertTopic(t.id, t.name, t.domain, "pendente", ""));
  }

  function publicState(state) {
    return {
      welcomed: state.welcomed,
      diagnostic_complete: state.diagnostic_complete,
      domain_scores: state.domain_scores || {},
      mode: state.mode,
      current_week: state.current_week || 1,
      sessions_completed: state.sessions_completed || 0,
      hours_logged: state.hours_logged || 0,
      last_topic: state.last_topic,
      energy: state.energy,
      available_minutes: state.available_minutes,
      topics: db().listTopics(),
      plan: db().getPlan(),
      lessons: listLessons(),
      labs: listLabs(),
      evidence: db().listEvidence(12),
      awaiting: state.awaiting,
      incident: !!state.current_incident,
      interview: !!state.interview,
    };
  }

  function welcome() {
    return {
      content: `# Olá, Erick. Eu sou o Mentor Cloud.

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
- \`Planejar minha semana\`
- \`Aula sobre [tema]\`
- \`Laboratório de [tema]\`
- \`Me dê um incidente\`
- \`Revisar meu projeto\`
- \`Simular entrevista\`
- \`Revisar meu currículo\`
- \`Status\`

Também aceito pergunta solta (“o que é um security group?”, “por que 403 no S3?”).

Este mentor roda **no seu navegador** e pode sincronizar o progresso por um Gist secreto no GitHub — sem Render e sem Neon. Em Configurações você cola um token só com permissão de gist.

---

Antes do diagnóstico de 20 perguntas curtas: como está o terreno hoje?`,
      ui: {
        kind: "choices",
        id: "start",
        allow_custom: true,
        options: [
          { id: "diag-60-media", label: "Começar o diagnóstico · 1h · energia ok" },
          { id: "diag-30-baixa", label: "Diagnóstico curto · 30 min · energia baixa" },
          { id: "diag-120-alta", label: "Tenho 2h+ · energia alta · vamos" },
          { id: "comandos", label: "Quero ver temas e comandos primeiro" },
        ],
      },
      allow_llm: false,
    };
  }

  function bootstrap() {
    ensureTopics();
    const state = db().getState();
    let messages = db().listMessages();
    if (!messages.length && !state.welcomed) {
      const msg = welcome();
      state.welcomed = true;
      state.mode = "awaiting_start";
      state.awaiting = "start";
      db().saveState(state);
      db().addMessage("assistant", msg.content, msg.ui);
      messages = db().listMessages();
    }
    return { state: publicState(state), messages };
  }

  function handleChat(message, uiResponse) {
    ensureTopics();
    const state = db().getState();
    const userText = (message || "").trim();
    let reply;
    if (uiResponse) {
      const stored = userText || uiResponse.label || uiResponse.option_id || "(escolha)";
      db().addMessage("user", stored);
      reply = routeUi(state, uiResponse, userText);
    } else {
      if (!userText) return { ok: false, error: "Mensagem vazia." };
      db().addMessage("user", userText);
      reply = routeText(state, userText);
    }
    db().saveState(state);
    const saved = db().addMessage("assistant", reply.content, reply.ui || null);
    return { ok: true, message: saved, state: publicState(state), used_llm: false };
  }

  function routeUi(state, ui, extra) {
    const uid = ui.id || "";
    const opt = ui.option_id || "";
    if (uid === "start") return handleStart(state, opt);
    if (uid.startsWith("diag_")) return handleDiagAnswer(state, uid.replace("diag_", ""), opt);
    if (uid === "time_energy") return applyTimeEnergy(state, opt);
    if (uid === "incident_action") return incidentAction(state, opt);
    if (uid === "week_hours") return planWeekWithHours(state, opt);
    if (uid === "lesson_pick") {
      const lesson = resolveLesson(opt);
      return lesson ? startLesson(state, lesson) : { content: "Não achei essa aula. Tente `Aula sobre linux`." };
    }
    if (uid === "lab_pick") {
      const lab = resolveLab(opt);
      return lab ? startLab(state, lab) : { content: "Não achei esse laboratório. Tente `Laboratório de s3`." };
    }
    return routeText(state, extra || opt);
  }

  function handleStart(state, opt) {
    const mapping = { "diag-60-media": [60, "media"], "diag-30-baixa": [30, "baixa"], "diag-120-alta": [120, "alta"] };
    if (opt === "comandos") {
      state.mode = "idle";
      state.awaiting = null;
      return { content: helpCatalog(), allow_llm: false };
    }
    if (mapping[opt]) {
      state.available_minutes = mapping[opt][0];
      state.energy = mapping[opt][1];
      markSessionOpen(state);
      return startDiagnostic(state);
    }
    return startDiagnostic(state);
  }

  function helpCatalog() {
    const lessons = listLessons()
      .map((l) => `- \`${l.id}\` — ${l.title}`)
      .join("\n");
    const labs = listLabs()
      .map((l) => `- \`${l.id}\` — ${l.title} · ${l.cost}`)
      .join("\n");
    return `## Temas e comandos

Escreva naturalmente ou use um comando. Exemplos: \`Aula sobre IAM\`, \`Laboratório de vpc\`, \`Me dê um incidente\`.

### Aulas
${lessons}

### Laboratórios
${labs}

Quando quiser, diga **começar diagnóstico** — são 20 perguntas objetivas e depois o plano de 12 semanas.

Lembrete de segurança: nunca cole access key, senha ou \`.pem\` aqui.`;
  }

  function looksLikeSecret(text) {
    if (!text) return false;
    const pats = [
      /AKIA[0-9A-Z]{16}/,
      /ASIA[0-9A-Z]{16}/,
      /aws_secret_access_key\s*=\s*\S+/i,
      /-----BEGIN (RSA |OPENSSH )?PRIVATE KEY-----/,
      /ghp_[A-Za-z0-9]{20,}/,
      /github_pat_[A-Za-z0-9_]{20,}/,
      /sk-[A-Za-z0-9]{20,}/,
    ];
    if (pats.some((p) => p.test(text))) return true;
    return /(secret|password|token)\s*[:=]\s*\S{16,}/i.test(text) && !fold(text).includes("example");
  }

  function letterFromText(text) {
    const t = fold(text).trim();
    if (["a", "b", "c", "d"].includes(t)) return t;
    const m = t.match(/^([abcd])[\).:-]/);
    return m ? m[1] : null;
  }

  function afterKeyword(text, keys) {
    const low = fold(text);
    const orig = text.trim();
    for (const k of keys) {
      const kf = fold(k);
      if (low.startsWith(kf)) return orig.slice(k.length).replace(/^[\s:\-—]+/, "");
    }
    const parts = orig.split(" ");
    return parts[parts.length - 1] || orig;
  }

  function parseCommand(t, original) {
    if (["status", "meu status", "progresso"].includes(t)) return { name: "status" };
    if (t.startsWith("planejar")) return { name: "plan_week" };
    if (t.includes("incidente") && ["me de", "me dê", "gera", "simula", "ticket", "de um", "novo"].some((k) => t.includes(fold(k)) || t.includes(k)))
      return { name: "incident" };
    if (["me de um incidente", "incidente"].includes(t)) return { name: "incident" };
    if (t.includes("simular entrevista") || t.startsWith("entrevista") || t.includes("mock interview")) return { name: "interview" };
    if (t.includes("revisar meu projeto") || t.startsWith("revisar projeto")) return { name: "project" };
    if (t.includes("curriculo") || t.includes("curriculum") || t === "cv" || t.startsWith("revisar meu curr")) return { name: "cv" };
    if (t.startsWith("laboratorio") || t.startsWith("lab "))
      return { name: "lab", theme: afterKeyword(original, ["laboratório de", "laboratorio de", "lab de", "laboratório", "laboratorio", "lab"]) };
    if (t.startsWith("aula") || t.startsWith("me ensina") || t.startsWith("ensinar"))
      return { name: "lesson", theme: afterKeyword(original, ["aula sobre", "aula de", "aula", "me ensina", "ensina"]) };
    if (t.includes("comecar diagnostico") || t.includes("comecar o diagnostico")) return { name: "diagnostic" };
    if (["ajuda", "help", "comandos", "o que voce faz"].includes(t)) return { name: "help" };
    if (["dica", "hint", "me da uma dica", "me de uma dica"].includes(t)) return { name: "hint" };
    if (t.includes("revelar") && t.includes("causa")) return { name: "reveal" };
    return null;
  }

  function routeText(state, text) {
    const t = fold(text);
    if (looksLikeSecret(text)) {
      return {
        content:
          "## Pare. Isso parece credencial.\n\nTrate o que você colou como vazado.\n1. Inative/rotacione agora.\n2. Não commite.\n3. Cole só a descrição do erro — nunca o secret.",
        allow_llm: false,
      };
    }
    if (state.mode === "diagnostic" && !state.diagnostic_complete) {
      const letter = letterFromText(text);
      if (letter) {
        const q = getQuestion(Number(state.diagnostic_index || 0));
        if (q) return handleDiagAnswer(state, q.id, letter);
      }
      if (t.includes("cancelar") || t.includes("parar diagnostico")) {
        state.mode = "idle";
        state.awaiting = null;
        return { content: "Diagnóstico pausado. Quando quiser, diga `começar diagnóstico`.", allow_llm: false };
      }
      return {
        content: "Estamos no diagnóstico. Escolha uma alternativa nos botões ou escreva a letra (a, b, c ou d).",
        ui: diagUi(state),
        allow_llm: false,
      };
    }
    const cmd = parseCommand(t, text);
    if (cmd) return dispatch(state, cmd, text);
    const awaiting = state.awaiting;
    if (awaiting === "start" && ["diag", "comecar", "vamos", "pronto"].some((k) => t.includes(k))) return startDiagnostic(state);
    if (awaiting === "project") return reviewProject(state, text);
    if (awaiting === "cv") return reviewCv(state, text);
    if (awaiting === "evidence") return captureEvidence(state, text);
    if (awaiting === "interview_answer") return interviewReceive(state, text);
    if (awaiting === "incident_hyp") return incidentReceive(state, text);
    if (awaiting === "lesson_quiz") return lessonQuizReceive(state, text);
    if (awaiting === "time_energy") return parseTimeEnergyText(state, text);
    if (state.current_incident && !state.current_incident.revealed) return incidentReceive(state, text);
    return freeform(state, text);
  }

  function dispatch(state, cmd, original) {
    if (cmd.name === "help") return { content: helpCatalog(), allow_llm: false };
    if (cmd.name === "status") return { content: statusMd(state), allow_llm: false };
    if (cmd.name === "diagnostic") return startDiagnostic(state);
    if (cmd.name === "plan_week") return askWeekHours(state);
    if (cmd.name === "lesson") {
      const lesson = resolveLesson(cmd.theme || "");
      if (!lesson) {
        return {
          content: "Qual aula? Escolha um tema ou escreva `Aula sobre iam`.",
          ui: { kind: "choices", id: "lesson_pick", options: listLessons().slice(0, 8).map((l) => ({ id: l.id, label: l.title })) },
          allow_llm: false,
        };
      }
      return startLesson(state, lesson);
    }
    if (cmd.name === "lab") {
      const lab = resolveLab(cmd.theme || "");
      if (!lab) {
        return {
          content: "Qual laboratório?",
          ui: { kind: "choices", id: "lab_pick", options: listLabs().map((l) => ({ id: l.id, label: l.title })) },
          allow_llm: false,
        };
      }
      return startLab(state, lab);
    }
    if (cmd.name === "incident") return startIncident(state);
    if (cmd.name === "hint") return incidentAction(state, "hint");
    if (cmd.name === "reveal") return incidentAction(state, "reveal");
    if (cmd.name === "interview") return startInterview(state);
    if (cmd.name === "project") {
      state.awaiting = "project";
      state.mode = "project";
      return {
        content:
          "## Revisão de projeto\n\nCole o README, o diagrama em texto e, se quiser, trechos de código **sem secrets**. Eu avalio arquitetura, segurança, documentação, custo, testes, troubleshooting e como isso vira STAR.\n\nSe ainda não existe projeto, diga `Laboratório de git`.",
      };
    }
    if (cmd.name === "cv") {
      state.awaiting = "cv";
      state.mode = "cv";
      return {
        content:
          "## Revisão de currículo\n\nCole **(1) o currículo atual** e **(2) o texto da vaga**. Eu adapto ênfase **sem inventar experiência**. Se não tiver vaga, cole só o CV e eu devolvo uma versão para Cloud Support Engineer.",
      };
    }
    return freeform(state, original);
  }

  function markSessionOpen(state) {
    state.session_date = new Date().toISOString().slice(0, 10);
    state.asked_time_today = true;
  }

  function applyTimeEnergy(state, opt) {
    const parts = String(opt || "").split("-");
    state.available_minutes = parseInt(parts[0], 10) || 60;
    state.energy = parts[1] || "media";
    markSessionOpen(state);
    state.pending_command = null;
    state.awaiting = null;
    return {
      content: `Anotado: **${state.available_minutes} min**, energia **${state.energy}**. O que você quer: \`Aula sobre …\`, \`Laboratório de …\`, \`Me dê um incidente\` ou \`Status\`?`,
    };
  }

  function parseTimeEnergyText(state, text) {
    const t = fold(text);
    let minutes = 60;
    let energy = "media";
    if (t.includes("30") || t.includes("meia")) minutes = 30;
    else if (t.includes("2h") || t.includes("120") || t.includes("duas")) minutes = 120;
    else if (t.includes("3h") || t.includes("180")) minutes = 180;
    if (t.includes("baixa") || t.includes("cansad")) energy = "baixa";
    else if (t.includes("alta") || t.includes("disposto") || t.includes("focado")) energy = "alta";
    return applyTimeEnergy(state, `${minutes}-${energy}`);
  }

  function askWeekHours(state) {
    if (!state.diagnostic_complete) {
      return {
        content: "Antes de planejar a semana com precisão, o diagnóstico de 20 perguntas muda a carga. Quer começar agora?",
        ui: {
          kind: "choices",
          id: "start",
          options: [
            { id: "diag-60-media", label: "Fazer o diagnóstico agora" },
            { id: "comandos", label: "Ver temas primeiro" },
          ],
        },
        allow_llm: false,
      };
    }
    state.awaiting = null;
    return {
      content: "Quantas horas reais você tem **nesta** semana (11–15 é o alvo, mas a vida acontece)?",
      ui: {
        kind: "choices",
        id: "week_hours",
        options: [
          { id: "11", label: "11 h — semana apertada" },
          { id: "13", label: "13 h — padrão" },
          { id: "15", label: "15 h — semana cheia" },
          { id: "8", label: "8 h — modo sobrevivência" },
        ],
      },
      allow_llm: false,
    };
  }

  function planWeekWithHours(state, opt) {
    let hours = parseInt(String(opt).split(" ")[0], 10);
    if (Number.isNaN(hours)) hours = 13;
    hours = Math.max(6, Math.min(18, hours));
    let plan = db().getPlan();
    if (!plan.length) {
      plan = buildPlan(state.domain_scores);
      db().savePlan(plan);
    }
    const weekN = Number(state.current_week || 1);
    const week = plan.find((w) => w.week === weekN) || plan[0];
    let md = weekSchedule(week, hours);
    md += `\n\nEnergia recente: **${state.energy || "não informada"}**. Se estiver baixa, priorize o lab menor e o quiz.\nPróximo passo imediato: \`Aula sobre ${week.lessons[0]}\` ou \`Laboratório de ${week.labs[0]}\`.`;
    return { content: md, allow_llm: false };
  }

  function questionToUi(q) {
    return {
      kind: "choices",
      id: "diag_" + q.id,
      options: q.options.map((o) => ({ id: o.id, label: `${o.id.toUpperCase()}) ${o.label}` })),
    };
  }

  function diagUi(state) {
    const q = getQuestion(Number(state.diagnostic_index || 0));
    return q ? questionToUi(q) : null;
  }

  function startDiagnostic(state) {
    state.mode = "diagnostic";
    state.diagnostic_complete = false;
    state.diagnostic_index = 0;
    state.diagnostic_answers = [];
    state.awaiting = "diagnostic";
    const q = getQuestion(0);
    return {
      content: `## Diagnóstico inicial\n\n20 perguntas curtas. Não é prova de emprego — é para eu **não presumir** o que você sabe. Se não souber, escolha a opção honesta.\n\n**1/${C().questions.length}** · ${q.prompt}`,
      ui: questionToUi(q),
      allow_llm: false,
    };
  }

  function handleDiagAnswer(state, questionId, optionId) {
    let idx = Number(state.diagnostic_index || 0);
    let q = getQuestion(idx);
    if (!q) return finishDiagnostic(state);
    if (q.id !== questionId) {
      const i = C().questions.findIndex((c) => c.id === questionId);
      if (i >= 0) {
        q = C().questions[i];
        idx = i;
      }
    }
    let oid = String(optionId || "").toLowerCase();
    if (oid.startsWith("diag_")) oid = oid.slice(-1);
    if (oid && "abcd".includes(oid[0])) oid = oid[0];
    const sc = scoreAnswer(q, oid);
    state.diagnostic_answers = (state.diagnostic_answers || []).concat([{ question_id: q.id, option_id: oid, score: sc }]);
    idx += 1;
    state.diagnostic_index = idx;
    const nxt = getQuestion(idx);
    if (!nxt) return finishDiagnostic(state);
    return {
      content: `**${idx + 1}/${C().questions.length}** · ${nxt.prompt}`,
      ui: questionToUi(nxt),
      allow_llm: false,
    };
  }

  function applyScoresToTopics(scores) {
    const mapping = {
      linux: "linux",
      redes: "redes",
      http: "http",
      git: "git",
      python: "python",
      sql: "sql",
      seguranca: "seguranca",
      containers: "containers",
      aws: "aws-fundamentos",
      ops: "observabilidade",
    };
    const names = {};
    C().defaultTopics.forEach((t) => (names[t.id] = t));
    Object.entries(mapping).forEach(([domain, topicId]) => {
      const score = scores[domain] || 0;
      let status = "pendente";
      let note = `Diagnóstico ${score}/100.`;
      if (score >= 75) {
        status = "em desenvolvimento";
        note += " Base demonstrada — falta laboratório para dominar.";
      } else if (score >= 40) {
        status = "em desenvolvimento";
        note += " Trilha padrão.";
      } else note += " Vamos construir do zero com lab.";
      const meta = names[topicId] || { name: topicId, domain };
      db().upsertTopic(topicId, meta.name, meta.domain, status, note);
    });
  }

  function finishDiagnostic(state) {
    const scores = computeDomainScores(state.diagnostic_answers || []);
    state.domain_scores = scores;
    state.diagnostic_complete = true;
    state.mode = "idle";
    state.awaiting = null;
    state.current_week = 1;
    const plan = buildPlan(scores);
    db().savePlan(plan);
    applyScoresToTopics(scores);
    const body = `${diagnosticSummary(scores)}\n\n${planMarkdown(plan, scores)}\n\n---\n\nErick, a partir daqui cada sessão pede tempo e energia, faz 3 perguntas de revisão, declara um objetivo e te joga no lab. Sem atalho de ‘li o artigo então dominei’.\n\nEscolha o primeiro movimento.`;
    return {
      content: body,
      ui: {
        kind: "choices",
        id: "lesson_pick",
        options: [
          { id: "linux-fundamentos", label: "Aula: Linux e Bash" },
          { id: "redes-tcp-dns", label: "Aula: Redes e DNS" },
          { id: "git-github", label: "Aula: Git e portfólio" },
        ],
      },
      allow_llm: false,
    };
  }

  function sample(arr, n) {
    const copy = arr.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy.slice(0, n);
  }

  function reviewBlock(state, domain) {
    const pool = [];
    const related = [];
    Object.values(C().lessons).forEach((lesson) => {
      (lesson.review || []).forEach((item) => {
        pool.push(item);
        if (lesson.domain === domain) related.push(item);
      });
    });
    if (!pool.length) return "";
    const use = related.length >= 3 ? related : pool;
    const picks = sample(use, Math.min(3, use.length));
    state.review_buffer = picks;
    const lines = ["### Revisão espaçada (responda depois, na sua, sem google se aguentar)", ""];
    picks.forEach((p, i) => lines.push(`${i + 1}. ${p.q}`));
    lines.push("", "Não precisa acertar 3/3 para seguir. Precisa tentar.");
    return lines.join("\n");
  }

  function markTopicActive(domain, title, status) {
    status = status || "em desenvolvimento";
    const idMap = {};
    C().defaultTopics.forEach((t) => {
      if (!idMap[t.domain]) idMap[t.domain] = t.id;
    });
    const topicId = idMap[domain] || domain || "carreira";
    const meta = C().defaultTopics.find((t) => t.id === topicId);
    db().upsertTopic(topicId, meta ? meta.name : title, domain || "ops", status, "Última sessão: " + title);
  }

  function startLesson(state, lesson) {
    state.mode = "lesson";
    state.current_lesson = lesson.id;
    state.last_topic = lesson.id;
    state.awaiting = "lesson_quiz";
    markTopicActive(lesson.domain || "", lesson.title);
    const minutes = state.available_minutes || 60;
    const energy = state.energy || "não informada";
    const trim = energy === "baixa" || minutes <= 30;
    const review = reviewBlock(state, lesson.domain);
    const vocab = (lesson.vocab || []).map((p) => `**${p[0]}** (${p[1]})`).join(", ");
    const deep = trim
      ? String(lesson.deep).slice(0, 700) + "\n\n*(Energia/tempo baixos: cortei o fundo. Peça `aprofundar` se sobrar gás.)*"
      : lesson.deep;
    const content = `## Objetivo desta sessão
${lesson.objective}

Tempo declarado: **${minutes} min** · energia **${energy}**.

${review}

---

### 1. Em uma frase humana
${lesson.simple}

### 2. Ponte com a sua experiência
${lesson.bridge}

### 3. Um nível mais fundo
${deep}

### Vocabulário
${vocab}

### Documentação
Valide detalhes atuais aqui antes de executar qualquer coisa cobrada: ${lesson.docs || ""}

---

### Atividade prática (~70%)
${lesson.activity}

### Falha para diagnosticar
${lesson.failure}

**Não me peça o gabarito ainda.** Responda:
1. as 3 perguntas de revisão
2. sua hipótese da falha
3. o que você vai produzir de evidência

Quando terminar, cole as respostas. Eu avalio e atualizo o progresso.

### STAR (para o currículo depois)
${lesson.star || ""}
`;
    return { content };
  }

  function lessonQuizReceive(state, text) {
    const t = fold(text);
    if (["aprofundar", "mais fundo", "continua"].includes(t)) {
      const lesson = resolveLesson(state.current_lesson || "");
      if (lesson) return { content: `### Aprofundamento\n\n${lesson.deep}\n\nAgora volte à falha e me dê a hipótese.` };
    }
    const lesson = resolveLesson(state.current_lesson || "");
    db().addEvidence(lesson ? lesson.domain : null, "lesson-response", String(text).slice(0, 4000));
    const quiz = (lesson && lesson.quiz) || [];
    const review = state.review_buffer || [];
    const feedback = [
      "## O que eu vi na sua resposta",
      "",
      "Vou ser direto: se a hipótese só repete o enunciado, ainda não é hipótese. Hipótese tem *causa possível + como testar*.",
      "",
    ];
    if (review.length) {
      feedback.push("### Gabarito da revisão (agora sim)");
      review.forEach((p, i) => feedback.push(`${i + 1}. ${p.q} → **${p.a}**`));
      feedback.push("");
    }
    if (quiz.length) {
      feedback.push("### Para cravar o tópico, responda também (curto):");
      quiz.forEach((q) => feedback.push("- " + q));
      feedback.push("");
    }
    feedback.push("Marquei o tópico como **em desenvolvimento**. Só vai para *dominado* quando chegar evidência de lab.");
    feedback.push("", "Próximo: `Laboratório de " + (state.current_lesson || "linux") + "` ou `Status`.");
    if (lesson) markTopicActive(lesson.domain || "", lesson.title, "em desenvolvimento");
    state.awaiting = null;
    state.mode = "idle";
    state.sessions_completed = Number(state.sessions_completed || 0) + 1;
    return { content: feedback.join("\n") };
  }

  function startLab(state, lab) {
    state.mode = "lab";
    state.current_lab = lab.id;
    state.last_topic = lab.id;
    state.awaiting = "evidence";
    markTopicActive(lab.domain || "", lab.title);
    const steps = lab.steps.map((s, i) => `${i + 1}. ${s}`).join("\n");
    const val = lab.validation.map((v) => "- " + v).join("\n");
    const fails = lab.failures.map((f) => "- " + f).join("\n");
    const clean = lab.cleanup.map((c) => "- " + c).join("\n");
    const sec = lab.security.map((s) => "- " + s).join("\n");
    const prereq = lab.prereqs.map((p) => "- " + p).join("\n");
    const iacTxt = lab.iac ? `\n**IaC:** ${lab.iac}\n` : "\n";
    const content = `## ${lab.title}

**Objetivo:** ${lab.objective}

| | |
|---|---|
| Duração | ~${lab.duration_min} min |
| Custo | ${lab.cost} |
| Free tier | ${lab.free_tier ? "sim, se seguir o roteiro" : "não contar com isso"} |

### Arquitetura
${lab.architecture}

### Pré-requisitos
${prereq}

Confira nomes de serviço, limites e preço na documentação oficial **do dia** antes de criar recurso: ${lab.docs || ""}

### Passos
${steps}

### Validação (você me mostra)
${val}

### Falhas simuladas
${fails}

Não me peça o procedimento completo da falha. Me diga o sintoma observado e a hipótese.

### Limpeza (faz parte do lab)
${clean}

### Segurança
${sec}
${iacTxt}
Quando terminar (ou travar), cole evidências: comandos, trechos de saída, o que destruiu. **Sem keys.**
`;
    return { content };
  }

  function captureEvidence(state, text) {
    const labId = state.current_lab;
    db().addEvidence(labId, "lab", String(text).slice(0, 5000));
    const t = fold(text);
    const lines = ["## Avaliação da evidência", ""];
    if (String(text).length < 80) {
      lines.push("Isso está curto demais para eu promover o tópico. Me mande: comando, recorte da saída, o que você destruiu, e uma frase de causa da falha simulada.");
      return { content: lines.join("\n") };
    }
    lines.push("Recebi o relato. Critério que eu uso:");
    lines.push("1. Tem objetivo claro? 2. Tem validação? 3. Teve falha pensada? 4. Houve cleanup? 5. Vazou secret?");
    if (["destroy", "delete", "apaguei", "removi", "terminate"].some((k) => t.includes(k))) lines.push("- Cleanup: **mencionado**. Bom.");
    else lines.push("- Cleanup: **não vi**. Se havia recurso AWS, volte e destrua hoje. Lab sem destroy é dívida.");
    if (["accessdenied", "403", "falha", "erro", "hypothesis", "hipotese"].some((k) => t.includes(k)))
      lines.push("- Diagnóstico: há cheiro de hipótese. Isso é o que um Cloud Support escreve no ticket.");
    lines.push("", "Atualizei o tópico para *em desenvolvimento* com evidência anexada. Para *dominado*, explique o lab em 8 linhas, como num handoff de turno.");
    lines.push("", "Quer transformar isso em STAR agora? Responda com `STAR deste lab`.");
    state.awaiting = null;
    state.mode = "idle";
    state.sessions_completed = Number(state.sessions_completed || 0) + 1;
    if (labId) {
      const lab = resolveLab(labId);
      if (lab) markTopicActive(lab.domain || "", lab.title, "em desenvolvimento");
    }
    return { content: lines.join("\n") };
  }

  function getIncident(id) {
    return C().incidents.find((i) => i.id === id) || null;
  }

  function startIncident(state) {
    const used = new Set(state.incident_history || []);
    const pool = C().incidents.filter((i) => !used.has(i.id));
    const list = pool.length ? pool : C().incidents;
    const inc = list[Math.floor(Math.random() * list.length)];
    const hist = (state.incident_history || []).concat([inc.id]);
    state.incident_history = hist.slice(-20);
    state.current_incident = { id: inc.id, hints_used: 0, turns: 0, revealed: false };
    state.mode = "incident";
    state.awaiting = "incident_hyp";
    state.last_topic = inc.id;
    return {
      content: `## Ticket recebido · ${inc.severity} · ${inc.service}
### ${inc.title}

${inc.ticket}

---

Eu sou o sistema / o cliente agora. **A causa-raiz não vem neste turno.**

Use o método:
1. Sintomas  
2. Escopo (o que falta perguntar?)  
3. Evidências que você pediria  
4. 2 ou 3 hipóteses testáveis  
5. O primeiro teste

Pode responder em PT. Se quiser treinar inglês, peça \`responder em inglês\`.

Comandos no incidente: \`dica\` · \`revelar causa\` (só depois de tentar).`,
      ui: {
        kind: "choices",
        id: "incident_action",
        options: [
          { id: "hint", label: "Quero uma dica (não a causa)" },
          { id: "english", label: "Mostre uma resposta boa em inglês" },
          { id: "reveal", label: "Revelar causa (desisto deste)" },
        ],
      },
    };
  }

  function incidentAction(state, opt) {
    const cur = state.current_incident;
    if (!cur) return startIncident(state);
    const inc = getIncident(cur.id);
    if (!inc) return startIncident(state);
    if (opt === "hint") {
      const n = Number(cur.hints_used || 0);
      if (n >= inc.hints.length) return { content: "Acabaram as dicas parciais. Feche suas hipóteses ou peça `revelar causa`." };
      cur.hints_used = n + 1;
      state.current_incident = cur;
      return { content: `**Dica ${n + 1}/${inc.hints.length}** — ainda não é a causa.\n\n${inc.hints[n]}\n\nVolte com hipóteses.` };
    }
    if (opt === "english") {
      return {
        content: `### Modelo de primeira resposta ao cliente (EN)\n\n${inc.english_reply}\n\nNote: empatia curta, escopo, próximo passo, sem causa inventada. Agora escreva a **sua** versão.`,
      };
    }
    if (opt === "reveal") return revealIncident(state, inc, true);
    return incidentReceive(state, opt);
  }

  function incidentReceive(state, text) {
    const cur = state.current_incident;
    if (!cur) return startIncident(state);
    const inc = getIncident(cur.id);
    const t = fold(text);
    if (t.includes("dica") || t === "hint") return incidentAction(state, "hint");
    if (t.includes("revelar")) return incidentAction(state, "reveal");
    if (t.includes("ingles") || t.includes("english")) return incidentAction(state, "english");
    cur.turns = Number(cur.turns || 0) + 1;
    state.current_incident = cur;
    db().addEvidence(inc ? inc.id : null, "incident", String(text).slice(0, 4000));
    const markers = ["hipotese", "hypothesis", "sg", "nacl", "kms", "iam", "cloudtrail", "dns", "timeout", "escopo", "evidenc", "role", "subnet", "nat", "cert", "acm", "request id"];
    let quality = markers.filter((m) => t.includes(m)).length;
    if (String(text).length > 180) quality += 1;
    const lines = ["Recebi. Vou responder como o caso evolui — **ainda sem causa-raiz**.", ""];
    if (quality < 2) {
      lines.push("Sua mensagem ainda está genérica. Falta **escopo** ou **teste**. Ex.: ‘quero o ARN da role da task e o CloudTrail de PutBucketEncryption às 06:12 UTC’.");
    } else {
      lines.push("Boa direção: você está pedindo evidência, não chutando restart. Isso é Cloud Support de verdade.");
      const facts = (inc && inc.customer_facts) || [];
      if (facts.length) lines.push("\n**Atualização do cliente:** " + facts[Math.min(cur.turns - 1, facts.length - 1)]);
      if (cur.turns >= 2) lines.push("\nPerguntas que um bom analista faria: " + ((inc && inc.good_questions) || []).join("; "));
    }
    if (cur.turns >= 3 && quality >= 3)
      lines.push("\nVocê já investigou o suficiente para tentarmos fechar. Escreva a causa-raiz que **você** defende. Depois peça `revelar causa`.");
    else lines.push("\nPróximo: mais uma hipótese testável, ou `dica`.");
    return { content: lines.join("\n") };
  }

  function revealIncident(state, inc, forced) {
    const cur = state.current_incident || {};
    cur.revealed = true;
    state.current_incident = cur;
    state.awaiting = null;
    state.mode = "idle";
    state.sessions_completed = Number(state.sessions_completed || 0) + 1;
    markTopicActive("ops", inc.title, "em desenvolvimento");
    const warn =
      forced && Number(cur.turns || 0) < 2
        ? "Você pediu a causa cedo. Na entrevista, isso seria um ponto fraco — anote o método, não só o spoiler.\n\n"
        : "";
    const herrings = (inc.red_herrings || []).map((r) => "- " + r).join("\n");
    return {
      content: `${warn}## Causa-raiz · ${inc.title}

${inc.hidden_cause}

### Iscas que existiam de propósito
${herrings}

### Resolução e prevenção
${inc.resolution}

### Resposta em inglês (modelo)
${inc.english_reply}

---
Transforme em STAR de 6 linhas se quiser. Ou peça outro: \`Me dê um incidente\`.`,
      allow_llm: false,
    };
  }

  function startInterview(state) {
    const tech = sample(C().technical, 3);
    const beh = sample(C().behavioral, 2);
    const queue = [
      Object.assign({ kind: "behavioral" }, beh[0]),
      Object.assign({ kind: "technical" }, tech[0]),
      Object.assign({ kind: "technical" }, tech[1]),
      Object.assign({ kind: "behavioral" }, beh[1]),
      Object.assign({ kind: "technical" }, tech[2]),
    ];
    state.interview = { queue, index: 0, answers: [] };
    state.mode = "interview";
    state.awaiting = "interview_answer";
    const first = queue[0];
    return {
      content: `## Simulação de entrevista — Cloud Support Engineer

Vou ser justo e um pouco seco, como um painel de verdade. 5 perguntas (comportamental + técnica).
Não invente AWS que você não fez. Usar o histórico de suporte/TAM/integrações é desejável.

Pitch de referência (não leia na entrevista; fale com as suas palavras):

> ${C().pitchPt}

> ${C().pitchEn}

---

**Pergunta 1/5** · _${first.kind}_

${first.q}`,
    };
  }

  function interviewReceive(state, text) {
    const iv = state.interview;
    if (!iv) return startInterview(state);
    const queue = iv.queue;
    let idx = Number(iv.index);
    if (idx >= queue.length) return finishInterview(state);
    const current = queue[idx];
    iv.answers = (iv.answers || []).concat([{ q: current.q, a: text, kind: current.kind }]);
    const feedback = gradeInterview(current, text);
    idx += 1;
    iv.index = idx;
    state.interview = iv;
    if (idx >= queue.length) {
      const tail = finishInterview(state);
      return { content: feedback + "\n\n---\n\n" + tail.content };
    }
    const nxt = queue[idx];
    state.awaiting = "interview_answer";
    return { content: `${feedback}\n\n---\n\n**Pergunta ${idx + 1}/5** · _${nxt.kind}_\n\n${nxt.q}` };
  }

  function gradeInterview(item, answer) {
    const t = fold(answer);
    const looks = item.look_for || [];
    const hits = [];
    looks.forEach((look) => {
      const tokens = fold(look)
        .split(/[^a-z0-9]+/)
        .filter((w) => w.length > 3);
      if (tokens.some((tok) => t.includes(tok))) hits.push(look);
    });
    const lines = ["### Feedback imediato"];
    if (String(answer).trim().length < 80) lines.push("- Curto demais. Em painel, complete STAR ou o método de troubleshooting.");
    if (["sou senior aws", "arquiteto ha 5 anos", "certificado professional"].some((p) => t.includes(p)))
      lines.push("- Cuidado: isso soou a experiência que o seu histórico **não** sustenta. Recolha.");
    if (hits.length) lines.push("- Cobriu: " + hits.join("; ") + ".");
    const missing = looks.filter((x) => !hits.includes(x));
    if (missing.length) lines.push("- Eu cobraria ainda: " + missing.slice(0, 3).join("; ") + ".");
    if (item.sample) lines.push("- Direção forte (não é gabarito único): " + item.sample);
    if (item.coach) lines.push("- Coach: " + item.coach);
    if ((item.q || "").toLowerCase().includes("star") || item.kind === "behavioral") {
      if (!["situacao", "quando", "resultado", "consegui", "impacto"].some((k) => t.includes(k)))
        lines.push("- Faltou cheiro de STAR (situação + sua ação + resultado).");
    }
    return lines.join("\n");
  }

  function finishInterview(state) {
    const n = ((state.interview || {}).answers || []).length;
    state.interview = null;
    state.awaiting = null;
    state.mode = "idle";
    state.sessions_completed = Number(state.sessions_completed || 0) + 1;
    db().addEvidence("carreira", "interview", n + " respostas nesta sessão");
    db().upsertTopic("carreira", "Portfólio, currículo e entrevista", "ops", "em desenvolvimento", "Mock realizado");
    return {
      content: `## Encerramento do mock

Você respondeu **${n}** perguntas. Três hábitos que contratam Cloud Support:

1. **Pedir o dado que falta** antes de opinar.
2. **Separar camadas** (DNS / TCP / TLS / app / IAM).
3. **Não inflar o currículo** — laboratório é laboratório, TAM é TAM, e os dois somam.

Pratique o pitch em voz alta (PT e EN). Grave 90 segundos. Depois cole a transcrição que eu reviso.

Comandos: \`Simular entrevista\` · \`Revisar meu currículo\` · \`Status\`.`,
    };
  }

  function reviewProject(state, text) {
    state.awaiting = null;
    state.mode = "idle";
    db().addEvidence("carreira", "project-review", String(text).slice(0, 5000));
    const t = fold(text);
    const checks = [
      ["README em português", ["readme", "objetivo", "como rodar", "arquitetura"].some((k) => t.includes(k))],
      ["Resumo em inglês", ["overview", "this project", "english", "summary"].some((k) => t.includes(k))],
      ["Segurança mencionada", ["iam", "mfa", "secret", "least", "privileg", "gitignore"].some((k) => t.includes(k))],
      ["Custo / cleanup", ["destroy", "custo", "free tier", "budget", "cleanup"].some((k) => t.includes(k))],
      ["Troubleshooting", ["troubleshoot", "runbook", "403", "falha", "incidente"].some((k) => t.includes(k))],
      ["Diagrama", ["diagrama", "vpc", "→", "->", "cliente", "arquitetura"].some((k) => t.includes(k))],
    ];
    const lines = ["## Revisão de projeto (rubrica de portfólio)", ""];
    let score = 0;
    checks.forEach(([name, ok]) => {
      if (ok) score += 1;
      lines.push(`- [${ok ? "OK" : "FALTA"}] ${name}`);
    });
    lines.push(`\n**${score}/6** sinais encontrados no texto.`);
    lines.push("", "### O que um projeto Cloud Support precisa ter");
    lines.push("1. README PT + resumo EN", "2. Diagrama e decisões", "3. Como implantar e destruir", "4. Testes e evidências", "5. Custo", "6. Segurança", "7. Troubleshooting", "8. STAR");
    lines.push("");
    lines.push(score < 4 ? "Ainda está mais 'anotação de estudo' do que portfólio." : "Já dá para mostrar. Agora endureça segurança e o teardown.");
    return { content: lines.join("\n") };
  }

  function reviewCv(state, text) {
    state.awaiting = null;
    state.mode = "idle";
    db().addEvidence("carreira", "cv", String(text).slice(0, 5000));
    const t = fold(text);
    const lines = [
      "## Revisão de currículo — Cloud Support (sem inventar)",
      "",
      "### Como eu reposicionaria o que você JÁ tem",
      "- **Headline:** Technical Support / TAM → Cloud Support Engineer (em transição) · AWS · troubleshooting · integrações",
      "- **Resumo (4 linhas):** anos de atendimento + análise de log + REST/SOAP/SFTP + SQL/Python + dono de cliente. Objetivo: Cloud Support AWS. FATEC GTI (previsão dez/2026).",
      "- **Experiência:** reescreva bullets com verbo + problema + ação + efeito.",
      "- **Gap / marketplaces:** uma linha honesta — atividade atual + estudo estruturado de cloud.",
      "- **Projetos:** labs com link GitHub, stack, o problema que o lab ensina, teardown.",
      "- **Não escreva:** ‘especialista AWS’, ‘arquiteto’, certificações que não tem.",
      "",
    ];
    if (!t.includes("aws")) lines.push("- No texto colado, AWS quase não aparece — o portfólio precisa estar na primeira página.");
    if (["especialista", "expert", "guru", "ninja"].some((k) => t.includes(k))) lines.push("- Remova adjetivo inflado.");
    lines.push("", "### Ordem sugerida", "1. Resumo  2. Skills  3. Projetos cloud  4. Experiência TI  5. Formação");
    return { content: lines.join("\n") };
  }

  function statusMd(state) {
    const topics = db().listTopics();
    const ev = db().listEvidence(8);
    const groups = { dominado: [], "em desenvolvimento": [], pendente: [] };
    topics.forEach((t) => (groups[t.status] || (groups[t.status] = [])).push(t));
    function blk(title, items) {
      if (!items || !items.length) return `### ${title}\nNenhum.\n`;
      return `### ${title}\n` + items.map((i) => `- **${i.name}**${i.notes ? " — " + i.notes : ""}`).join("\n") + "\n";
    }
    const scores = state.domain_scores || {};
    const scoreTxt = Object.keys(scores).length ? Object.entries(scores).map(([k, v]) => `${k} ${v}`).join(", ") : "diagnóstico ainda não feito";
    const evTxt = ev.length ? ev.map((e) => `- [${e.kind}] ${String(e.content).slice(0, 140)}`).join("\n") : "- nenhuma ainda";
    const plan = db().getPlan();
    const week = state.current_week || 1;
    let wtitle = "";
    if (plan.length) wtitle = (plan.find((p) => p.week === week) || plan[0]).title || "";
    return `## Status de ${C().studentName}

- Diagnóstico: **${state.diagnostic_complete ? "sim" : "não"}** (${scoreTxt})
- Semana do plano: **${week}**${wtitle ? " · " + wtitle : ""}
- Sessões registradas: **${state.sessions_completed || 0}**
- Último tema: **${state.last_topic || "—"}**
- Energia / tempo da sessão: **${state.energy || "—"}** / **${state.available_minutes || "—"} min**

${blk("Dominados", groups.dominado)}
${blk("Em desenvolvimento", groups["em desenvolvimento"])}
${blk("Pendentes", groups.pendente)}

### Evidências recentes
${evTxt}

Regra: ler ≠ dominar. Para promover um tópico, me explique + mostre lab.

Comandos: \`Planejar minha semana\` · \`Aula sobre [tema]\` · \`Laboratório de [tema]\` · \`Me dê um incidente\`.`;
  }

  function freeform(state, text) {
    const t = fold(text);
    if (["oi", "ola", "e ai", "eai", "hey", "bom dia", "boa tarde", "boa noite"].includes(t)) {
      if (!state.diagnostic_complete) {
        return {
          content: "Olá, Erick. Ainda não fechamos o diagnóstico — é o que impede eu de te tratar como ‘já sabe porque foi TAM’. Vamos?",
          ui: {
            kind: "choices",
            id: "start",
            options: [
              { id: "diag-60-media", label: "Começar o diagnóstico" },
              { id: "comandos", label: "Ver temas" },
            ],
          },
        };
      }
      return {
        content: `Olá. Semana **${state.current_week || 1}**, último tema **${state.last_topic || "nenhum"}**. Quanto tempo você tem agora e como está a energia?`,
        ui: {
          kind: "choices",
          id: "time_energy",
          options: [
            { id: "30-baixa", label: "30 min · baixa" },
            { id: "60-media", label: "1 h · média" },
            { id: "120-alta", label: "2 h · alta" },
          ],
        },
      };
    }
    if (t.startsWith("star deste") || t === "star deste lab") {
      return {
        content: `## STAR a partir do último lab\n\n**S**ituação: lab \`${state.current_lab || state.last_topic}\` no caminho para Cloud Support.\n**T**arefa: cumprir objetivo com segurança e custo controlado.\n**A**ção: (complete com O QUE VOCÊ fez).\n**R**esultado: evidência no GitHub + recurso destruído + uma falha diagnosticada.\n\nReescreva em primeira pessoa, 6–8 linhas, sem inflar.`,
      };
    }
    const lesson = resolveLesson(text);
    const questionish = ["o que e", "como funciona", "explica", "me explica", "diferenca", "por que", "porque"].some((k) => t.includes(k));
    if (lesson && questionish) {
      const vocab = (lesson.vocab || []).map((p) => `${p[0]} (${p[1]})`).join(", ");
      return {
        content: `## ${lesson.title} — versão curta\n\n${lesson.simple}\n\n**Ponte:** ${lesson.bridge}\n\n${String(lesson.deep).slice(0, 900)}\n\nVocabulário: ${vocab}\n\nSe quiser a sessão completa: \`Aula sobre ${lesson.id}\`.\nConfira detalhes atuais: ${lesson.docs || ""}`,
      };
    }
    if (["403", "accessdenied", "access denied"].some((k) => t.includes(k))) {
      return {
        content:
          "## 403 / AccessDenied — método, não chute\n\nSintoma: autorização falhou. Escopo: qual principal, action, resource, horário UTC.\nHipóteses: IAM, bucket policy, SCP, KMS, BPA, VPC endpoint, região.\nEvidência: mensagem completa + CloudTrail. Correção: o *menor* allow.\n\nOu `Me dê um incidente` para treinar o 403 de S3.",
      };
    }
    if (["nao conecta", "timeout", "site fora", "offline"].some((k) => t.includes(k))) {
      return {
        content:
          "## ‘Não conecta’ em camadas\n\n1. DNS resolve? (`dig`)\n2. TCP na porta sobe? (`curl -Iv`, SG/NACL/rota)\n3. TLS ok?\n4. App responde localmente?\n\nPing não prova HTTPS. Descreva origem, destino, porta e o que mudou. Ou `Me dê um incidente`.",
      };
    }
    const hints = [];
    if (resolveLesson(text)) hints.push("`Aula sobre " + resolveLesson(text).id + "`");
    if (resolveLab(text)) hints.push("`Laboratório de " + resolveLab(text).id + "`");
    const hintTxt = hints.length ? " Sugestão: " + hints.join(" · ") + "." : "";
    return {
      content: `Entendi o tema, mas eu sou mais forte com comando ou pergunta direta (\`o que é IAM?\`, \`por que 403 no S3?\`).${hintTxt}\n\nEnquanto isso: \`Status\`, \`Aula sobre [tema]\`, \`Laboratório de [tema]\`, \`Me dê um incidente\`.`,
    };
  }

  global.MentorEngine = {
    bootstrap,
    handleChat,
    reset() {
      db().resetAll();
      return bootstrap();
    },
    exportBackup: () => db().exportBackup(),
    importBackup(payload) {
      db().importBackup(payload);
      return bootstrap();
    },
    publicState: () => publicState(db().getState()),
  };
})(window);
