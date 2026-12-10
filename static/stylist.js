const shell = document.getElementById("stylist");
const form = document.getElementById("stylist-form");
const input = document.getElementById("stylist-message");
const log = document.getElementById("messages");
const status = document.getElementById("stylist-status");
const suggestions = document.getElementById("suggestions");
let conversation = [];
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
function renderSuggestions(outfits) {
  suggestions.replaceChildren();
  for (const outfit of outfits) {
    const card = element("article", "", "suggested-outfit");
    card.append(element("h2", outfit.name), element("p", outfit.reason));
    const pieces = element("ul", "", "suggested-pieces");
    for (const item of outfit.items) {
      const piece = element("li", "");
      if (item.image) {
        const photo = document.createElement("img");
        photo.src = item.image;
        photo.alt = item.name;
        photo.loading = "lazy";
        piece.append(photo);
      }
      piece.append(element("span", item.name), element("small", item.source));
      pieces.append(piece);
    }
    const save = document.createElement("form");
    save.method = "post";
    save.action = shell.dataset.saveUrl;
    save.append(
      hidden("csrf_token", shell.dataset.token),
      hidden("name", outfit.name),
    );
    for (const item of outfit.items) save.append(hidden("items", item.id));
    save.append(element("button", "Save this outfit"));
    card.append(pieces, save);
    suggestions.append(card);
  }
}
document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt;
    input.focus();
  });
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || form.querySelector("button").disabled) return;
  const send = form.querySelector("button");
  send.disabled = true;
  status.textContent = "Putting a few ideas together…";
  try {
    const response = await fetch(shell.dataset.chatUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": shell.dataset.token,
      },
      body: JSON.stringify({ message, conversation }),
    });
    if (response.redirected) {
      window.location.assign(response.url);
      return;
    }
    const result = await response.json();
    if (!response.ok)
      throw new Error(
        result.error || "Your session may have expired. Refresh and try again.",
      );
    log.append(
      element("p", message, "chat-message user"),
      element("p", result.reply, "chat-message assistant"),
    );
    conversation = [
      ...conversation,
      { role: "user", content: message },
      { role: "assistant", content: result.reply },
    ].slice(-6);
    renderSuggestions(result.outfits);
    input.value = "";
    status.textContent = "Your suggestions are ready.";
    log.lastElementChild.scrollIntoView({ block: "nearest" });
  } catch (error) {
    status.textContent =
      error instanceof SyntaxError
        ? "Your session may have expired. Refresh and try again."
        : error.message || "Could not reach the assistant. Please try again.";
  } finally {
    send.disabled = false;
    input.focus();
  }
});
