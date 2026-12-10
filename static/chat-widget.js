(() => {
  const widget = document.getElementById("closet-chat");
  if (!widget) return;
  const panel = document.getElementById("chat-panel");
  const launcher = document.getElementById("chat-launcher");
  const log = document.getElementById("chat-transcript");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const send = document.getElementById("chat-send");
  const status = document.getElementById("chat-status");
  const key = "closet-chat-open-" + widget.dataset.user;
  let pending = false;
  let timer;
  let lastRendered = "";
  function element(tag, text, className) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function hidden(name, value) {
    const node = document.createElement("input");
    node.type = "hidden";
    node.name = name;
    node.value = value;
    return node;
  }
  function readOpen() {
    try {
      return sessionStorage.getItem(key) === "true";
    } catch {
      return false;
    }
  }
  function remember(open) {
    try {
      sessionStorage.setItem(key, String(open));
    } catch {}
  }
  function renderOutfit(outfit) {
    const card = element("article", "", "chat-outfit");
    card.append(element("h3", outfit.name), element("p", outfit.reason));
    const items = element("ul", "", "chat-outfit-pieces");
    for (const item of outfit.items) {
      const piece = element("li", "");
      if (item.image) {
        const image = document.createElement("img");
        image.src = item.image;
        image.alt = "";
        image.addEventListener("error", () => image.remove());
        piece.append(image);
      }
      piece.append(element("span", item.name), element("small", item.source));
      items.append(piece);
    }
    const save = document.createElement("form");
    save.method = "post";
    save.action = widget.dataset.saveUrl;
    save.append(
      hidden("csrf_token", widget.dataset.token),
      hidden("name", outfit.name),
    );
    for (const item of outfit.items) save.append(hidden("items", item.id));
    save.append(element("button", "Save this outfit"));
    card.append(items, save);
    return card;
  }
  function render(messages) {
    const signature = JSON.stringify(messages);
    if (signature === lastRendered) return;
    lastRendered = signature;
    log.replaceChildren();
    if (!messages.length) {
      log.append(
        element(
          "p",
          "What are you dressing for? Tell me your plans and a style you like.",
          "chat-bubble assistant",
        ),
      );
      const prompts = element("div", "", "chat-starters");
      for (const text of [
        "A day on campus",
        "A casual date",
        "Help me layer my clothes",
      ]) {
        const button = element("button", text);
        button.type = "button";
        button.addEventListener("click", () => {
          input.value = text;
          input.focus();
        });
        prompts.append(button);
      }
      log.append(prompts);
      log.append(
        element(
          "p",
          "Sending a message shares your question, recent chat, and clothing names and categories with Google Gemini.",
          "chat-sharing-note",
        ),
      );
    }
    for (const message of messages) {
      const bubble = element(
        "p",
        message.content,
        "chat-bubble " + message.role + (message.error ? " chat-error" : ""),
      );
      bubble.setAttribute(
        "aria-label",
        message.role === "user" ? "You" : "Outfit assistant",
      );
      log.append(bubble);
      for (const outfit of message.outfits || [])
        log.append(renderOutfit(outfit));
    }
    log.scrollTop = log.scrollHeight;
  }
  async function load() {
    clearTimeout(timer);
    try {
      const response = await fetch(widget.dataset.threadUrl);
      if (response.redirected) {
        window.location.assign(response.url);
        return;
      }
      if (!response.ok)
        throw new Error(
          "Your conversation could not be loaded. Refresh and try again.",
        );
      const data = await response.json();
      render(data.messages);
      pending = data.pending;
      send.disabled = pending || widget.dataset.configured !== "true";
      if (pending) {
        status.textContent = "Your stylist is putting a few ideas together…";
        if (!panel.hidden) timer = setTimeout(load, 1500);
      } else if (widget.dataset.configured !== "true")
        status.textContent =
          "The assistant is waiting for its Google Gemini connection.";
      else status.textContent = "";
      return data;
    } catch (error) {
      status.textContent = error.message || "Unable to load the conversation.";
    }
  }
  function open() {
    panel.hidden = false;
    launcher.setAttribute("aria-expanded", "true");
    remember(true);
    load();
    input.focus();
  }
  function close() {
    panel.hidden = true;
    launcher.setAttribute("aria-expanded", "false");
    remember(false);
    clearTimeout(timer);
    launcher.focus();
  }
  launcher.addEventListener("click", () => (panel.hidden ? open() : close()));
  document.getElementById("chat-close").addEventListener("click", close);
  document
    .querySelectorAll("[data-open-stylist]")
    .forEach((button) => button.addEventListener("click", open));
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") close();
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || pending || send.disabled) return;
    pending = true;
    input.value = "";
    log.append(element("p", message, "chat-bubble user"));
    log.scrollTop = log.scrollHeight;
    send.disabled = true;
    status.textContent = "Your stylist is putting a few ideas together…";
    try {
      const response = await fetch(widget.dataset.chatUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": widget.dataset.token,
        },
        body: JSON.stringify({ message, conversation: [] }),
      });
      if (response.redirected) {
        window.location.assign(response.url);
        return;
      }
      const result = await response.json();

      const thread = await load();
      if (!response.ok && !input.value) input.value = message;
      if (!response.ok) {
        const last = thread?.messages.at(-1);
        if (!last?.error || last.content !== result.error)
          status.textContent =
            result.error || "Could not complete your request.";
      }
    } catch {
      await load();
      status.textContent = pending
        ? "Your request is still being processed."
        : "Connection interrupted. Please try again.";
    } finally {
      send.disabled = pending || widget.dataset.configured !== "true";
    }
  });
  if (readOpen() || widget.dataset.autoOpen === "true") open();
})();
