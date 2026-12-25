import { renderContentCards } from "./contentCards";
import { API_BASE } from "./config";

const endpoints = { projects: "/api/projects", work: "/api/work-history", teaching: "/api/teaching" };
const grids = [...document.querySelectorAll("[data-live-content]")];
const lastHtml = new WeakMap();
let running = false;
async function refresh() {
  if (running || !grids.length) return;
  running = true;
  try {
    await Promise.all(grids.map(async grid => {
      const kind = grid.dataset.liveContent;
      const lang = grid.dataset.lang === "en" ? "en" : "es";
      try {
        const response = await fetch(`${API_BASE}${endpoints[kind]}?lang=${lang}`, {
          cache: "no-store", signal: AbortSignal.timeout(5000),
          headers: { Accept: "application/json" },
        });
        if (!response.ok) throw new Error("HTTP " + response.status);
        const rows = await response.json();
        const content = renderContentCards(kind, rows, lang);
        // A successful [] is authoritative; failure preserves the existing HTML.
        if (lastHtml.get(grid) !== content) {
          grid.innerHTML = content;
          lastHtml.set(grid, content);
        }
      } catch {
        // Network, timeout, or malformed payload: retain the last usable cards.
      }
    }));
  } finally {
    running = false;
  }
}
refresh();
// Revalidate when coming back from another tab or the browser's back/forward cache.
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
window.addEventListener("pageshow", event => { if (event.persisted) refresh(); });
window.addEventListener("focus", refresh);
