/* Persistência local. Sincroniza com Gist quando houver token. */
(function (global) {
  const KEY = "mentor-cloud-store-v1";

  function now() {
    return new Date().toISOString();
  }

  function defaultState() {
    return {
      welcomed: false,
      diagnostic_complete: false,
      diagnostic_index: 0,
      diagnostic_answers: [],
      domain_scores: {},
      mode: "idle",
      available_minutes: null,
      energy: null,
      session_date: null,
      asked_time_today: false,
      current_lesson: null,
      current_lab: null,
      current_incident: null,
      interview: null,
      current_week: 1,
      sessions_completed: 0,
      hours_logged: 0,
      last_topic: null,
      awaiting: null,
      review_buffer: null,
      incident_history: [],
      pending_command: null,
    };
  }

  function empty() {
    return {
      settings: {},
      messages: [],
      topics: [],
      evidence: [],
      plan: [],
      state: defaultState(),
      nextMsg: 1,
      nextEv: 1,
    };
  }

  function load() {
    try {
      const raw = localStorage.getItem(KEY);
      if (!raw) return empty();
      const data = JSON.parse(raw);
      return Object.assign(empty(), data, {
        state: Object.assign(defaultState(), data.state || {}),
      });
    } catch {
      return empty();
    }
  }

  function persist(store) {
    localStorage.setItem(KEY, JSON.stringify(store));
    if (global.MentorSync && typeof global.MentorSync.schedule === "function") {
      global.MentorSync.schedule();
    }
  }

  let store = load();

  function replaceStore(next) {
    store = Object.assign(empty(), next, {
      state: Object.assign(defaultState(), (next && next.state) || {}),
    });
    persist(store);
  }

  const api = {
    defaultState,
    loadRaw: () => store,
    replaceStore,
    getState() {
      return store.state;
    },
    saveState(state) {
      store.state = state;
      persist(store);
    },
    getSetting(key, fallback) {
      const v = store.settings[key];
      return v === undefined ? fallback : v;
    },
    setSetting(key, value) {
      store.settings[key] = value;
      persist(store);
    },
    addMessage(role, content, ui) {
      const msg = {
        id: store.nextMsg++,
        role,
        content,
        ui: ui || null,
        created_at: now(),
      };
      store.messages.push(msg);
      persist(store);
      return msg;
    },
    listMessages(limit) {
      const n = limit || 400;
      return store.messages.slice(0, n);
    },
    recentTranscript(max) {
      return store.messages.slice(-(max || 24)).map((m) => ({ role: m.role, content: m.content }));
    },
    upsertTopic(id, name, domain, status, notes) {
      const i = store.topics.findIndex((t) => t.id === id);
      const prev = i >= 0 ? store.topics[i] : null;
      const row = {
        id,
        name,
        domain,
        status: status || (prev && prev.status) || "pendente",
        notes: notes !== undefined && notes !== null ? notes : (prev && prev.notes) || "",
        updated_at: now(),
      };
      if (i >= 0) store.topics[i] = row;
      else store.topics.push(row);
      persist(store);
    },
    listTopics() {
      return store.topics.slice().sort((a, b) => a.name.localeCompare(b.name, "pt"));
    },
    addEvidence(topicId, kind, content) {
      store.evidence.unshift({
        id: store.nextEv++,
        topic_id: topicId,
        kind,
        content,
        created_at: now(),
      });
      persist(store);
    },
    listEvidence(limit) {
      return store.evidence.slice(0, limit || 50);
    },
    savePlan(plan) {
      store.plan = (plan || []).map((w) => Object.assign({}, w, { status: w.status || "pendente" }));
      persist(store);
    },
    getPlan() {
      return store.plan.slice();
    },
    setWeekStatus(week, status) {
      const w = store.plan.find((p) => p.week === week);
      if (w) w.status = status;
      persist(store);
    },
    resetAll() {
      store = empty();
      persist(store);
    },
    exportBackup() {
      return {
        version: 1,
        exported_at: now(),
        state: store.state,
        messages: store.messages,
        topics: store.topics,
        evidence: store.evidence,
        plan: store.plan,
        nextMsg: store.nextMsg,
        nextEv: store.nextEv,
      };
    },
    importBackup(payload) {
      if (!payload || typeof payload !== "object") throw new Error("Backup inválido");
      store = empty();
      store.state = Object.assign(defaultState(), payload.state || {});
      store.messages = payload.messages || [];
      store.topics = payload.topics || [];
      store.evidence = payload.evidence || [];
      store.plan = payload.plan || [];
      store.nextMsg = payload.nextMsg || store.messages.length + 1;
      store.nextEv = payload.nextEv || store.evidence.length + 1;
      persist(store);
    },
  };

  global.MentorDB = api;
})(window);
