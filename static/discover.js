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

(() => {
    const feed = document.getElementById("fashion-feed");
    if (!feed) return;

    const status = document.getElementById("fashion-status");
    const more = document.getElementById("fashion-more");
    const searchForm = document.getElementById("fashion-search");

    let page = 1;
    let style = "all";
    let search = "";
    let loading = false;
    let hasMore = true;
    let generation = 0;
    const seen = new Set();

    function link(text, url) {
        const a = document.createElement("a");
        a.textContent = text;
        a.href = url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        return a;
    }

    function createCard(photo) {
        const card = document.createElement("article");
        card.className = "fashion-card";

        const image = document.createElement("img");
        image.src = photo.image;
        image.alt = photo.description;
        image.loading = "lazy";

        const details = document.createElement("div");
        details.className = "fashion-details";

        const credit = document.createElement("small");
        credit.append(
            "Photo by ",
            link(photo.photographer, photo.profile +
                "?utm_source=digital_closet&utm_medium=referral"),
            " on ",
            link("Unsplash", photo.source +
                "?utm_source=digital_closet&utm_medium=referral")
        );

        const shop = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = "Shop similar pieces";
        shop.append(summary);

        const query = search || (
            style === "all" ? "women fashion" : style + " fashion"
        );

        ["Tops", "Bottoms", "Shoes", "Accessories"].forEach(item => {
            shop.append(link(
                "Find similar " + item.toLowerCase(),
                "https://www.google.com/search?tbm=shop&q=" +
                encodeURIComponent(query + " " + item)
            ));
        });

        image.addEventListener("click", () => {
            shop.open = !shop.open;
        });

        details.append(credit, shop);
        card.append(image, details);
        return card;
    }

    async function loadPhotos() {
        if (loading || !hasMore) return;

        const current = generation;
        loading = true;
        more.disabled = true;
        status.textContent = "Finding more inspiration...";

        try {
            const params = new URLSearchParams({
                style, search, page
            });

            const response = await fetch("/api/discover?" + params);
            if (!response.ok) throw new Error("Unable to load");

            const data = await response.json();
            if (current !== generation) return;

            data.photos.forEach(photo => {
                if (seen.has(photo.id)) return;
                seen.add(photo.id);
                feed.append(createCard(photo));
            });

            page++;
            hasMore = data.has_more;
            status.textContent = hasMore
                ? ""
                : "You've reached the end of these results.";

        } catch (error) {
            if (current === generation) {
                status.textContent = "Couldn't load photos. Please try again.";
            }
        } finally {
            if (current === generation) {
                loading = false;
                more.disabled = false;
                more.hidden = !hasMore;
            }
        }
    }

    function resetFeed() {
        generation++;
        page = 1;
        loading = false;
        hasMore = true;
        seen.clear();
        feed.replaceChildren();
        more.hidden = false;
        loadPhotos();
    }

    document.querySelectorAll("[data-fashion]").forEach(button => {
        button.addEventListener("click", () => {
            style = button.dataset.fashion;
            search = "";
            document.getElementById("fashion-query").value = "";

            document.querySelectorAll("[data-fashion]").forEach(b => {
                b.classList.toggle("active", b === button);
            });

            resetFeed();
        });
    });

    searchForm.addEventListener("submit", event => {
        event.preventDefault();
        search = document.getElementById("fashion-query").value.trim();
        resetFeed();
    });

    more.addEventListener("click", loadPhotos);

    const observer = new IntersectionObserver(entries => {
        if (entries[0].isIntersecting) loadPhotos();
    }, { rootMargin: "200px" });

    observer.observe(document.getElementById("fashion-sentinel"));
    loadPhotos();
})();
