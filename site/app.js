// Theme toggle: the stored choice overrides the system setting.
const root = document.documentElement;
document.querySelector(".theme-toggle")?.addEventListener("click", () => {
  const systemDark = matchMedia("(prefers-color-scheme: dark)").matches;
  const current = root.dataset.theme ?? (systemDark ? "dark" : "light");
  root.dataset.theme = current === "dark" ? "light" : "dark";
  try {
    localStorage.setItem("color-scheme", root.dataset.theme);
  } catch {}
});

// Copy buttons for every code block that a reader would paste somewhere.
for (const pre of document.querySelectorAll("pre:not(.output)")) {
  if (pre.querySelector(".language-text")) continue;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy";
  button.textContent = "Kopyala";
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(pre.querySelector("code").textContent.trim());
      button.textContent = "Kopyalandı";
    } catch {
      button.textContent = "Kopyalanamadı";
    }
    setTimeout(() => (button.textContent = "Kopyala"), 2000);
  });
  const frame = document.createElement("div");
  frame.className = "code";
  pre.replaceWith(frame);
  frame.append(pre, button);
  pre.tabIndex = 0;
}

// Tabs, following the WAI-ARIA keyboard pattern. Without JS every panel shows.
for (const list of document.querySelectorAll("[role=tablist]")) {
  const tabs = [...list.querySelectorAll("[role=tab]")];
  const select = (tab) => {
    for (const other of tabs) {
      const active = other === tab;
      other.setAttribute("aria-selected", active);
      other.tabIndex = active ? 0 : -1;
      document.getElementById(other.getAttribute("aria-controls")).hidden = !active;
    }
  };
  for (const [index, tab] of tabs.entries()) {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!step) return;
      const next = tabs.at((index + step) % tabs.length);
      select(next);
      next.focus();
    });
  }
  select(tabs[0]);
}

// The docs menu starts collapsed on small screens.
const docsNav = document.querySelector(".docs-nav");
if (docsNav && matchMedia("(max-width: 900px)").matches) docsNav.open = false;

// Method filter on the endpoint catalogue.
const catalogue = document.querySelector("#eshot")?.closest(".prose");
if (catalogue) {
  const fold = (text) =>
    text
      .toLocaleLowerCase("tr")
      .replaceAll("ı", "i")
      .normalize("NFD")
      .replace(/\p{M}/gu, "");

  const groups = [...catalogue.querySelectorAll("h2")].map((heading) => {
    const table = heading.nextElementSibling;
    const rows = [...table.querySelectorAll("tbody tr")];
    return { heading, table, title: fold(heading.textContent), rows };
  });

  const form = document.createElement("div");
  form.className = "filter";
  form.innerHTML = `<label for="filter">Metot ara</label>
    <input id="filter" type="search" placeholder="durak, eczane, baraj" autocomplete="off">
    <p role="status"></p>`;
  groups[0].heading.before(form);
  const input = form.querySelector("input");
  const status = form.querySelector("[role=status]");

  const update = () => {
    const query = fold(input.value.trim());
    let count = 0;
    for (const { heading, table, title, rows } of groups) {
      let visible = 0;
      for (const row of rows) {
        row.hidden = !(title.includes(query) || fold(row.textContent).includes(query));
        if (!row.hidden) visible++;
      }
      heading.hidden = table.hidden = visible === 0;
      count += visible;
    }
    status.textContent = count
      ? `${count} metot`
      : "Eşleşen metot yok. Daha kısa bir kelime deneyin.";
  };
  input.addEventListener("input", update);
  update();
}
