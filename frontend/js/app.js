const LLM_KEY = "mentor-cloud-llm";

const state = {
  messages: [],
  student: null,
  sending: false,
};

const $ = (id) => document.getElementById(id);

function loadLLM() {
  try {
    return JSON.parse(localStorage.getItem(LLM_KEY) || "{}");
  } catch {
    return {};
  }
}
function saveLLM(cfg) {
  localStorage.setItem(LLM_KEY, JSON.stringify(cfg));
}

function toast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.style.display = "block";
  setTimeout(() => {
    el.style.display = "none";
  }, 3200);
}

function fmtTime(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

function renderMessage(msg) {
  const wrap = document.createElement("article");
  wrap.className = "msg " + msg.role;
  const av = document.createElement("div");
  av.className = "avatar " + (msg.role === "user" ? "user" : "bot");
  if (msg.role === "user") av.textContent = "EO";
  else {
    const img = document.createElement("img");
    img.src = "assets/logo.svg";
    img.alt = "";
    av.appendChild(img);
  }
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  const meta = document.createElement("div");
  meta.className = "meta";
  meta.innerHTML = `<span>${msg.role === "user" ? "Erick" : "Mentor Cloud"}</span><span>${fmtTime(msg.created_at)}</span>`;
  const body = document.createElement("div");
  body.className = "md";
  body.innerHTML = window.MentorMD.render(msg.content || "");
  bubble.appendChild(meta);
  bubble.appendChild(body);
  if (msg.ui && msg.ui.kind === "choices" && msg.ui.options) {
    const box = document.createElement("div");
    box.className = "choices";
    msg.ui.options.forEach((opt) => {
      const b = document.createElement("button");
      b.className = "choice";
      b.type = "button";
      b.textContent = opt.label;
      b.addEventListener("click", () => {
        sendChat(opt.label, { id: msg.ui.id, option_id: opt.id, label: opt.label });
      });
      box.appendChild(b);
    });
    bubble.appendChild(box);
  }
  wrap.appendChild(av);
  wrap.appendChild(bubble);
  return wrap;
}

function paintChat() {
  const root = $("chat");
  root.innerHTML = "";
  state.messages.forEach((m) => root.appendChild(renderMessage(m)));
  root.scrollTop = root.scrollHeight;
}

function setView(name) {
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.dataset.view === name));
  document.querySelectorAll(".nav button[data-view], #mobile-tabs button[data-view]").forEach((b) =>
    b.classList.toggle("active", b.dataset.view === name)
  );
}

function paintAside() {
  const s = state.student || {};
  $("stat-week").textContent = s.current_week ? "Semana " + s.current_week : "—";
  $("stat-diag").textContent = s.diagnostic_complete ? "concluído" : "pendente";
  $("stat-sessions").textContent = String(s.sessions_completed || 0);
  $("stat-last").textContent = s.last_topic || "—";
  $("pill-week").textContent = s.current_week ? "Semana " + s.current_week : "Plano não iniciado";
  $("pill-mode").textContent = s.diagnostic_complete ? "Trilha ativa" : "Aguardando diagnóstico";
  $("pill-llm").textContent = window.MentorSync && MentorSync.token() ? "GitHub sync" : "Só neste navegador";

  const scores = s.domain_scores || {};
  const box = $("score-box");
  box.innerHTML = "";
  const labels = {
    linux: "Linux",
    redes: "Redes",
    http: "HTTP",
    git: "Git",
    python: "Python",
    sql: "SQL",
    seguranca: "Segurança",
    containers: "Containers",
    aws: "AWS",
    ops: "Operação",
  };
  Object.keys(labels).forEach((k) => {
    const v = scores[k];
    if (v === undefined) return;
    const row = document.createElement("div");
    row.className = "stat";
    row.innerHTML = `<span>${labels[k]}</span><strong>${v}</strong>`;
    box.appendChild(row);
    const bar = document.createElement("div");
    bar.className = "bar";
    bar.innerHTML = `<span style="width:${Math.max(4, v)}%"></span>`;
    box.appendChild(bar);
  });
}

function paintPlan() {
  const root = $("plan-list");
  const plan = (state.student && state.student.plan) || [];
  if (!plan.length) {
    root.innerHTML = '<p class="muted">O plano de 12 semanas aparece depois do diagnóstico.</p>';
    return;
  }
  root.innerHTML = plan
    .map((w) => {
      const hours = Object.entries(w.hours || {})
        .map(([k, v]) => k + " " + v + "h")
        .join(" · ");
      return `<article class="week"><h3>Semana ${w.week} — ${w.title}</h3><p class="muted">${w.focus || ""}</p><p class="muted">${hours} · entrega: ${w.deliverable || ""}</p></article>`;
    })
    .join("");
}

function paintProgress() {
  const root = $("topic-list");
  const topics = (state.student && state.student.topics) || [];
  if (!topics.length) {
    root.innerHTML = '<p class="muted">Tópicos ainda não inicializados.</p>';
    return;
  }
  const order = { dominado: 0, "em desenvolvimento": 1, pendente: 2 };
  topics.sort((a, b) => (order[a.status] ?? 9) - (order[b.status] ?? 9) || a.name.localeCompare(b.name));
  root.innerHTML = topics
    .map((t) => {
      const color = t.status === "dominado" ? "var(--good)" : t.status === "em desenvolvimento" ? "var(--warn)" : "var(--faint)";
      return `<article class="topic"><h3>${t.name}</h3><p class="muted"><span style="color:${color}">●</span> ${t.status}${t.notes ? " — " + t.notes : ""}</p></article>`;
    })
    .join("");
}

function paintLabs() {
  const root = $("lab-list");
  const labs = (state.student && state.student.labs) || [];
  root.innerHTML = labs
    .map(
      (l) =>
        `<article class="lab-card"><h3>${l.title}</h3><p class="muted">${l.duration_min} min · ${l.cost}</p><button class="chip" data-cmd="Laboratório de ${l.id}">Abrir este lab no chat</button></article>`
    )
    .join("");
  root.querySelectorAll("[data-cmd]").forEach((b) => {
    b.addEventListener("click", () => {
      setView("chat");
      sendChat(b.dataset.cmd);
    });
  });
}

function applyStudent(s) {
  state.student = s;
  paintAside();
  paintPlan();
  paintProgress();
  paintLabs();
}

function applyBootstrap(data) {
  state.messages = data.messages || [];
  applyStudent(data.state);
  paintChat();
}

async function bootstrap() {
  if (window.MentorSync && MentorSync.token()) {
    try {
      const res = await MentorSync.enableAndSync();
      if (res && res.imported) toast("Progresso restaurado do GitHub.");
    } catch (err) {
      toast("Sync GitHub: " + (err.message || err));
    }
  }
  applyBootstrap(window.MentorEngine.bootstrap());
}

function sendChat(text, uiResponse) {
  if (state.sending) return;
  const message = (text || "").trim();
  if (!message && !uiResponse) return;
  state.sending = true;
  $("send").disabled = true;
  $("typing").classList.add("on");
  try {
    const data = window.MentorEngine.handleChat(message, uiResponse || null);
    if (!data.ok) throw new Error(data.error || "Falha");
    applyBootstrap({ messages: window.MentorDB.listMessages(), state: data.state });
  } catch (err) {
    toast(String(err.message || err));
  } finally {
    state.sending = false;
    $("send").disabled = false;
    $("typing").classList.remove("on");
    $("input").value = "";
    autoGrow($("input"));
    $("input").focus();
  }
}

function autoGrow(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 180) + "px";
}

function openSettings() {
  const cfg = loadLLM();
  $("llm-provider").value = cfg.provider || "openai";
  $("llm-model").value = cfg.model || "";
  $("llm-key").value = cfg.apiKey || "";
  $("gh-token").value = window.MentorSync.token();
  $("sync-status").textContent = "Status: " + window.MentorSync.status();
  $("settings").classList.add("open");
}

function closeSettings() {
  $("settings").classList.remove("open");
}

function persistLLM() {
  saveLLM({
    provider: $("llm-provider").value,
    model: $("llm-model").value.trim(),
    apiKey: $("llm-key").value.trim(),
  });
  toast("Preferências de API salvas neste navegador (opcional).");
}

async function saveGithub() {
  const tok = $("gh-token").value.trim();
  window.MentorSync.setToken(tok);
  if (!tok) {
    $("sync-status").textContent = "Sync desligado. Progresso só neste navegador.";
    paintAside();
    return;
  }
  $("sync-status").textContent = "Sincronizando…";
  try {
    const res = await window.MentorSync.enableAndSync();
    applyBootstrap(window.MentorEngine.bootstrap());
    $("sync-status").textContent = res.imported ? "Restaurado do Gist secreto." : "Gist atualizado. Use o mesmo token no outro PC.";
    toast("Sincronização GitHub ativa.");
    paintAside();
  } catch (err) {
    $("sync-status").textContent = String(err.message || err);
  }
}

function exportBackup() {
  const data = window.MentorEngine.exportBackup();
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "mentor-cloud-backup.json";
  a.click();
  URL.revokeObjectURL(a.href);
  toast("Backup baixado.");
}

function resetAll() {
  if (!confirm("Isso apaga conversa, diagnóstico e progresso deste navegador. Continuar?")) return;
  applyBootstrap(window.MentorEngine.reset());
  if (window.MentorSync.token()) window.MentorSync.schedule();
  toast("Mentor reiniciado.");
}

function bind() {
  document.querySelectorAll(".nav button[data-view], #mobile-tabs button[data-view]").forEach((b) => {
    b.addEventListener("click", () => setView(b.dataset.view));
  });
  $("btn-settings").addEventListener("click", openSettings);
  $("close-settings").addEventListener("click", closeSettings);
  $("save-llm").addEventListener("click", persistLLM);
  $("save-gh").addEventListener("click", saveGithub);
  $("btn-export").addEventListener("click", exportBackup);
  $("btn-reset").addEventListener("click", resetAll);
  $("settings").addEventListener("click", (e) => {
    if (e.target.id === "settings") closeSettings();
  });
  $("send").addEventListener("click", () => sendChat($("input").value));
  $("input").addEventListener("input", (e) => autoGrow(e.target));
  $("input").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChat($("input").value);
    }
  });
  document.querySelectorAll(".chip[data-cmd]").forEach((c) => {
    c.addEventListener("click", () => {
      setView("chat");
      sendChat(c.dataset.cmd);
    });
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  bind();
  try {
    await bootstrap();
  } catch (err) {
    toast("Falha ao iniciar: " + err);
  }
});
