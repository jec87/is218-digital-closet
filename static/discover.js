document.querySelectorAll("[data-style]").forEach((button) => {
  button.addEventListener("click", () => {
    document
      .querySelectorAll("[data-style]")
      .forEach((filter) =>
        filter.setAttribute("aria-pressed", String(filter === button)),
      );
    document.querySelectorAll("[data-look]").forEach((card) => {
      card.hidden =
        button.dataset.style !== "all" &&
        card.dataset.look !== button.dataset.style;
    });
  });
});
