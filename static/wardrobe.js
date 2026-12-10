const outfitForm = document.getElementById("wardrobe-form");
const checkboxes = [...outfitForm.querySelectorAll('input[name="items"]')];
const selectedPieces = document.getElementById("selected-pieces");
const search = document.getElementById("wardrobe-search");
const upload = document.getElementById("add-clothing");
let category = "all";
function openUpload() {
  upload.open = true;
  upload.dataset.returnFocus = "tile";
  document.getElementById("photo-name").focus();
}
document
  .querySelectorAll("[data-open-upload]")
  .forEach((button) => button.addEventListener("click", openUpload));
document.querySelector("[data-close-upload]").addEventListener("click", () => {
  upload.open = false;
  (document.querySelector(".add-piece-tile") || upload.querySelector("summary")).focus();
});
function renderSelection() {
  const selected = checkboxes.filter((input) => input.checked);
  selectedPieces.replaceChildren();
  document.getElementById("selected-count").textContent =
    `${selected.length} selected`;
  document.getElementById("clear-selection").disabled = !selected.length;
  outfitForm.querySelector(".save-outfit").disabled = !selected.length;
  if (!selected.length) {
    const empty = document.createElement("p");
    empty.className = "selection-empty";
    empty.textContent =
      "Select pieces from your wardrobe to put a look together.";
    selectedPieces.append(empty);
  }
  for (const input of selected) {
    const piece = document.createElement("div");
    piece.className = "selected-piece";
    if (input.dataset.image) {
      const image = document.createElement("img");
      image.src = input.dataset.image;
      image.alt = "";
      piece.append(image);
    }
    const name = document.createElement("span");
    name.textContent = input.dataset.pieceName;
    piece.append(name);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Deselect " + input.dataset.pieceName);
    remove.addEventListener("click", () => {
      input.checked = false;
      renderSelection();
    });
    piece.append(remove);
    selectedPieces.append(piece);
  }
}
function filterPieces() {
  const query = search.value.trim().toLowerCase();
  const cards = [...document.querySelectorAll("[data-piece-category]")];
  for (const card of cards)
    card.hidden =
      !(category === "all" || card.dataset.pieceCategory === category) ||
      !card.dataset.name.toLowerCase().includes(query);
  const visible = cards.filter(
    (card) => card.dataset.owned && !card.hidden,
  ).length;
  document.getElementById("visible-count").textContent = `${visible} pieces`;
  document.getElementById("no-matches").hidden = cards.some(
    (card) => !card.hidden,
  );
}
checkboxes.forEach((input) =>
  input.addEventListener("change", renderSelection),
);
document.getElementById("clear-selection").addEventListener("click", () => {
  checkboxes.forEach((input) => {
    input.checked = false;
  });
  renderSelection();
});
search.addEventListener("input", filterPieces);
document.querySelectorAll("[data-category]").forEach((button) =>
  button.addEventListener("click", () => {
    category = button.dataset.category;
    document
      .querySelectorAll("[data-category]")
      .forEach((item) =>
        item.setAttribute("aria-pressed", String(item === button)),
      );
    filterPieces();
  }),
);
renderSelection();

const sort = document.getElementById("wardrobe-sort");
function sortPieces() {
  const grid = document.querySelector(".personal-grid");
  const cards = [...grid.querySelectorAll("[data-owned]")];
  cards.sort((a, b) =>
    sort.value === "name"
      ? a.dataset.name.localeCompare(b.dataset.name)
      : Number(b.dataset.pieceId) - Number(a.dataset.pieceId),
  );
  cards.forEach((card) => grid.append(card));
}
sort.addEventListener("change", sortPieces);
sortPieces();

// Close the upload panel with Escape.
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && upload.open) {
    upload.open = false;
    document.querySelector(".add-piece-tile").focus();
  }
});
