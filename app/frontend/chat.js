// Widget de l'assistant IA. Appelle /api/chat (nginx -> microservice chatbot).
// Sécurité : textContent uniquement (jamais innerHTML), la réponse du LLM ne peut donc pas injecter de HTML.
(() => {
  const panel = document.getElementById("chat");
  const toggle = document.getElementById("chat-toggle");
  const log = document.getElementById("chat-log");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const mode = document.getElementById("chat-mode");
  const history = []; // derniers échanges envoyés au chatbot pour garder le contexte

  function bubble(role, text, meta) {
    const div = document.createElement("div");
    div.className = `msg ${role}`;
    div.textContent = text;
    if (meta) {
      const small = document.createElement("small");
      small.textContent = meta;
      div.append(small);
    }
    log.append(div);
    log.scrollTop = log.scrollHeight;
    return div;
  }

  async function status() {
    try {
      const r = await fetch("/api/chat/health");
      const h = await r.json();
      const labels = { ollama: "IA locale (Ollama)", anthropic: "IA (Claude)", rules: "mode règles" };
      mode.textContent = labels[h.engine] || "mode règles";
      mode.className = "badge ok";
    } catch {
      mode.textContent = "indisponible";
      mode.className = "badge ko";
    }
  }

  async function ask(question) {
    document.getElementById("chat-suggestions").hidden = true; // plus de place pour la conversation
    bubble("user", question);
    const pending = bubble("bot", "… (l'IA locale peut prendre quelques secondes)");
    form.querySelector("button").disabled = true;
    try {
      const r = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question, history: history.slice(-6) }),
      });
      if (r.status === 429) throw new Error("Trop de questions, réessaie dans une minute.");
      if (!r.ok) throw new Error(`Erreur HTTP ${r.status}`);
      const data = await r.json();
      pending.remove();
      const engine = { ollama: "IA locale", anthropic: "Claude", rules: "règles" }[data.engine] || data.engine;
      const meta = (data.sources.length ? `sources : ${data.sources.join(", ")} · ` : "") + engine;
      bubble("bot", data.answer, meta);
      history.push({ role: "user", content: question }, { role: "assistant", content: data.answer.slice(0, 2000) });
    } catch (e) {
      pending.textContent = e.message || "Le chatbot est indisponible.";
      pending.classList.add("error");
    } finally {
      form.querySelector("button").disabled = false;
    }
  }

  toggle.onclick = () => {
    panel.hidden = !panel.hidden;
    toggle.setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) { status(); input.focus(); }
  };

  form.onsubmit = (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    input.value = "";
    ask(q);
  };

  document.querySelectorAll("#chat-suggestions button").forEach((b) => {
    b.onclick = () => ask(b.textContent);
  });

  bubble("bot", "Bonjour ! Je peux répondre à tes questions sur les tâches, la santé de l'API, ses performances et les alertes de sécurité.");
})();
