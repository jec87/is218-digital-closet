const key = "jiyeon-digital-closet-demo-v1";
const categories = [
  "Tops",
  "Bottoms",
  "Dresses",
  "Outerwear",
  "Shoes",
  "Accessories",
  "Other",
];
const samples = [
  { id: "sample-shirt", name: "Everyday tee", category: "Tops", symbol: "👕" },
  {
    id: "sample-jeans",
    name: "Favorite denim",
    category: "Bottoms",
    symbol: "👖",
  },
  {
    id: "sample-dress",
    name: "Weekend dress",
    category: "Dresses",
    symbol: "👗",
  },
  {
    id: "sample-coat",
    name: "Layering jacket",
    category: "Outerwear",
    symbol: "🧥",
  },
  {
    id: "sample-shoes",
    name: "Everyday sneakers",
    category: "Shoes",
    symbol: "👟",
  },
  {
    id: "sample-bag",
    name: "Campus tote",
    category: "Accessories",
    symbol: "👜",
  },
];
const selected = new Set();
const status = document.getElementById("status");
let state = { items: samples, outfits: [] };
function announce(message) {
  status.textContent = message;
}
function safeImage(value) {
  return (
    typeof value === "string" &&
    /^data:image\/(jpeg|png|webp);base64,/.test(value)
  );
}
try {
  const raw = localStorage.getItem(key);
  if (raw) {
    const saved = JSON.parse(raw);
    if (
      !Array.isArray(saved.items) ||
      !Array.isArray(saved.outfits) ||
      !saved.items.every(
        (item) =>
          item &&
          typeof item.id === "string" &&
          typeof item.name === "string" &&
          categories.includes(item.category),
      ) ||
      !saved.outfits.every(
        (outfit) =>
          outfit &&
          typeof outfit.id === "string" &&
          typeof outfit.name === "string" &&
          Array.isArray(outfit.pieces) &&
          outfit.pieces.every((piece) => typeof piece === "string"),
      )
    )
      throw new Error("Invalid data");
    state = saved;
  }
} catch {
  announce("Saved demo data could not be loaded. Showing sample pieces.");
}
function save(next) {
  try {
    localStorage.setItem(key, JSON.stringify(next));
  } catch {
    announce(
      "Storage is full or unavailable. Try a smaller photo or allow browser storage.",
    );
    return false;
  }
  state = next;
  render();
  return true;
}
function node(tag, text, className) {
  const result = document.createElement(tag);
  result.textContent = text;
  if (className) result.className = className;
  return result;
}
function render() {
  const items = document.getElementById("items");
  items.replaceChildren();
  const category = document.getElementById("filter").value;
  for (const item of state.items.filter(
    (item) => !category || item.category === category,
  )) {
    const card = node("article", "", "piece");
    const label = node("label", "");
    const check = document.createElement("input");
    check.type = "checkbox";
    check.checked = selected.has(item.id);
    check.setAttribute("aria-label", "Select " + item.name);
    check.addEventListener("change", () => {
      if (check.checked) selected.add(item.id);
      else selected.delete(item.id);
    });
    label.append(check);
    if (safeImage(item.image)) {
      const image = document.createElement("img");
      image.src = item.image;
      image.alt = item.name;
      label.append(image);
    } else label.append(node("span", item.symbol || "✦", "symbol"));
    label.append(node("strong", item.name), node("span", item.category));
    const remove = node("button", "Remove");
    remove.setAttribute("aria-label", "Remove " + item.name);
    remove.addEventListener("click", () => {
      if (
        save({
          ...state,
          items: state.items.filter((piece) => piece.id !== item.id),
        })
      ) {
        selected.delete(item.id);
        announce(
          item.name + " removed. Saved outfits retain their piece names.",
        );
      }
    });
    card.append(label, remove);
    items.append(card);
  }
  if (!items.childElementCount)
    items.append(node("p", "No pieces in this category yet."));
  const history = document.getElementById("history");
  history.replaceChildren();
  for (const outfit of state.outfits) {
    const card = node("article", "", "saved");
    card.append(node("h3", outfit.name), node("p", outfit.pieces.join(" · ")));
    const remove = node("button", "Delete outfit");
    remove.setAttribute("aria-label", "Delete outfit " + outfit.name);
    remove.addEventListener("click", () => {
      if (
        save({
          ...state,
          outfits: state.outfits.filter((item) => item.id !== outfit.id),
        })
      )
        announce("Outfit deleted.");
    });
    card.append(remove);
    history.append(card);
  }
  if (!state.outfits.length)
    history.append(
      node("p", "Select a few pieces and save your first outfit."),
    );
}
document.getElementById("filter").addEventListener("change", render);
document.getElementById("outfit").addEventListener("submit", (event) => {
  event.preventDefault();
  const name = document.getElementById("outfit-name").value.trim();
  const pieces = state.items
    .filter((item) => selected.has(item.id))
    .map((item) => item.name);
  if (!name || !pieces.length) {
    announce("Name your outfit and select at least one piece.");
    return;
  }
  if (
    save({
      ...state,
      outfits: [{ id: crypto.randomUUID(), name, pieces }, ...state.outfits],
    })
  ) {
    selected.clear();
    event.target.reset();
    render();
    announce("Outfit saved. Find it in Saved outfits below.");
  }
});
document.getElementById("add").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const name = document.getElementById("name").value.trim();
  const category = document.getElementById("category").value;
  const file = document.getElementById("photo").files[0];
  if (!name || !categories.includes(category)) {
    announce("Enter a clothing name and category.");
    return;
  }
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    let image;
    if (file) {
      if (
        !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
        file.size > 5 * 1024 * 1024
      )
        throw new Error("Choose a JPEG, PNG or WebP image up to 5 MB.");
      image = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(new Error("Photo could not be read."));
        reader.readAsDataURL(file);
      });
      const decoded = new Image();
      decoded.src = image;
      await decoded.decode();
    }
    const item = {
      id: crypto.randomUUID(),
      name,
      category,
      image,
      symbol: "✦",
    };
    if (save({ ...state, items: [...state.items, item] })) {
      form.reset();
      announce(name + " added to your closet.");
    }
  } catch (error) {
    announce(
      error.message || "Photo could not be loaded. Choose another image.",
    );
  } finally {
    button.disabled = false;
  }
});
render();
