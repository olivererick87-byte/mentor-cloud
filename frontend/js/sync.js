/* Sincroniza o progresso com um Gist secreto. Só GitHub — sem Render. */
(function (global) {
  const TOKEN_KEY = "mentor-cloud-gh-token";
  const GIST_KEY = "mentor-cloud-gh-gist";
  const DESC = "mentor-cloud-progress";
  const FILE = "mentor-cloud-backup.json";

  let timer = null;
  let lastStatus = "desligado";

  function token() {
    return (localStorage.getItem(TOKEN_KEY) || "").trim();
  }
  function gistId() {
    return (localStorage.getItem(GIST_KEY) || "").trim();
  }
  function setToken(v) {
    if (v) localStorage.setItem(TOKEN_KEY, v.trim());
    else localStorage.removeItem(TOKEN_KEY);
  }
  function setGist(v) {
    if (v) localStorage.setItem(GIST_KEY, v.trim());
    else localStorage.removeItem(GIST_KEY);
  }

  function headers() {
    return {
      Accept: "application/vnd.github+json",
      Authorization: "Bearer " + token(),
      "X-GitHub-Api-Version": "2022-11-28",
      "Content-Type": "application/json",
    };
  }

  async function api(path, opts) {
    const r = await fetch("https://api.github.com" + path, Object.assign({ headers: headers() }, opts || {}));
    const text = await r.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch {
      data = { raw: text };
    }
    if (!r.ok) {
      const msg = (data && (data.message || data.error)) || r.statusText;
      throw new Error("GitHub: " + msg);
    }
    return data;
  }

  async function findGist() {
    const known = gistId();
    if (known) return known;
    const list = await api("/gists?per_page=50");
    const found = (list || []).find((g) => g.description === DESC && g.files && g.files[FILE]);
    if (found) {
      setGist(found.id);
      return found.id;
    }
    return null;
  }

  async function pull() {
    if (!token()) {
      lastStatus = "local";
      return null;
    }
    const id = await findGist();
    if (!id) {
      lastStatus = "sem gist ainda";
      return null;
    }
    const gist = await api("/gists/" + id);
    const file = gist.files && gist.files[FILE];
    if (!file || !file.content) return null;
    const payload = JSON.parse(file.content);
    lastStatus = "baixado " + new Date().toLocaleTimeString("pt-BR");
    return payload;
  }

  async function push() {
    if (!token()) {
      lastStatus = "local (sem token)";
      return;
    }
    const payload = global.MentorDB.exportBackup();
    const body = {
      description: DESC,
      public: false,
      files: { [FILE]: { content: JSON.stringify(payload) } },
    };
    let id = await findGist();
    if (!id) {
      const created = await api("/gists", { method: "POST", body: JSON.stringify(body) });
      setGist(created.id);
      lastStatus = "gist criado";
      return created;
    }
    const updated = await api("/gists/" + id, { method: "PATCH", body: JSON.stringify(body) });
    lastStatus = "sincronizado " + new Date().toLocaleTimeString("pt-BR");
    return updated;
  }

  function schedule() {
    if (!token()) return;
    clearTimeout(timer);
    timer = setTimeout(() => {
      push().catch((err) => {
        lastStatus = String(err.message || err);
      });
    }, 2500);
  }

  async function enableAndSync() {
    const remote = await pull();
    const local = global.MentorDB.exportBackup();
    const remoteAt = remote && remote.exported_at ? Date.parse(remote.exported_at) : 0;
    const localAt = local && local.exported_at ? Date.parse(local.exported_at) : 0;
    const localEmpty = !(local.messages && local.messages.length);
    if (remote && (localEmpty || remoteAt > localAt)) {
      global.MentorDB.importBackup(remote);
      lastStatus = "restaurado do GitHub";
      return { imported: true };
    }
    await push();
    return { imported: false };
  }

  global.MentorSync = {
    token,
    setToken,
    gistId,
    status: () => (token() ? lastStatus : "desligado"),
    schedule,
    pull,
    push,
    enableAndSync,
    clear() {
      setToken("");
      setGist("");
      lastStatus = "desligado";
    },
  };
})(window);
