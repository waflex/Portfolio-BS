// Shared HTML renderer for the initial Astro build and the browser refresh.
// All API values are escaped; links are restricted to web URLs.
import { useTranslation } from "../i18n";

const escape = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);

function webUrl(value, image = false) {
  if (typeof value !== "string" || /[\x00-\x20\\]/.test(value)) return "";
  if (image && /^\/(?!\/)/.test(value)) return value;
  try {
    const url = new URL(value);
    return ["http:", "https:"].includes(url.protocol) ? url.href : "";
  } catch { return ""; }
}

const classes = value => String(value ?? "").split(/\s+/)
  .filter(token => /^[a-zA-Z0-9_-]+$/.test(token)).join(" ");

function badges(technologies, project = false) {
  return technologies.map(tech => `<span class="tech-badge">
    <i class="${escape(classes(tech.icon))} ${escape(classes(tech.color))}${project ? "" : " text-sm"}"${project ? ' style="font-size:13px;position:inherit;"' : ""}></i>
    ${escape(tech.name)}
  </span>`).join("");
}

function validateRows(kind, rows) {
  if (!Array.isArray(rows) || !rows.every(row => row && typeof row.title === "string"
    && typeof row.description === "string" && Array.isArray(row.technologies)
    && row.technologies.every(tech => tech && typeof tech.name === "string"
      && typeof tech.icon === "string" && typeof tech.color === "string")
    && (kind === "projects" || (typeof row.company === "string"
      && typeof row.period === "string" && Array.isArray(row[kind === "work" ? "achievements" : "activities"])
      && row[kind === "work" ? "achievements" : "activities"].every(item => typeof item === "string"))))) {
    throw new Error("Invalid portfolio content: " + kind);
  }
}

function projectCards(rows, lang, fallback) {
  const es = lang === "es";
  const t = useTranslation(lang);
  const cases = [
    [/rúbrica|grading rubric/i, es ? "Para evitar cálculos manuales, la aplicación convierte criterios de evaluación en notas de la escala chilena." : "To avoid manual calculations, the app converts rubric scores into grades on the Chilean scale."],
    [/realweb|real, sabor/i, es ? "Real, Sabor y Cocina necesitaba mostrar su oferta en línea. La web reunió carta y servicios para consultarlos desde el móvil." : "Real, Sabor y Cocina needed an online presence. The website brought its menu and services together for mobile visitors."],
    [/server admin/i, es ? "Para detectar sobrecargas en un VPS Linux, el panel reúne CPU, memoria y disco en una sola vista." : "To spot overload on a Linux VPS, the dashboard shows CPU, memory and disk usage together."],
    [/inventor|inventario/i, es ? "Caso histórico · Valle Central" : "Past project · Valle Central"],
    [/ficha.?vet/i, es ? "Prototipo veterinario" : "Veterinary prototype"],
  ];
  const projects = rows.map(row => {
    const i = cases.findIndex(([pattern]) => pattern.test(row.title));
    return { ...row, summary: cases[i]?.[1], server: i === 2,
      github: /github.com\/waflex\/Server_Admin\/?$/i.test(row.github) ? "" : webUrl(row.github),
      demo: [3, 4].includes(i) || /el-tablero-guwcfbqwg|discord.com\/oauth2/i.test(row.demo) ? "" : webUrl(row.demo),
      image: webUrl(row.image, true), order: i < 0 ? cases.length : i };
  });
  if (fallback) projects.sort((a, b) => a.order - b.order);
  return projects.map(project => {
    const image = project.image ? `<div class="h-48 overflow-hidden relative"><img src="${escape(project.image)}" alt="${escape(project.title)}" class="w-full h-full object-cover transition-transform duration-500 hover:scale-110" loading="lazy"></div>` : "";
    const meter = project.server && !image ? `<figure class="p-6 h-48 bg-surface-dark text-sm font-mono">
      <figcaption class="mb-4 text-muted">${es ? "VPS · datos ficticios" : "VPS · sample data"}</figcaption>
      ${["CPU", "RAM", es ? "Disco" : "Disk"].map((label, i) => `<div class="flex items-center gap-3 mb-2"><span class="w-12">${label}</span><meter class="flex-1 min-w-0" aria-label="${label}" max="100" value="${[21,54,37][i]}"></meter><span>${[21,54,37][i]}%</span></div>`).join("")}
    </figure>` : "";
    return `<article class="card-glass flex flex-col overflow-hidden">
      ${image || meter}
      <div class="flex flex-col flex-grow p-6">
        <h3 class="font-body font-bold text-lg text-foreground mb-2">${escape(project.title)}</h3>
        ${project.summary ? `<p class="mb-3 text-sm" style="color:var(--accent)">${escape(project.summary)}</p>` : ""}
        <p class="font-body text-sm leading-relaxed mb-5" style="color:var(--text-muted);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;">${escape(project.description)}</p>
        <div class="flex flex-wrap gap-2 mb-6">${badges(project.technologies, true)}</div>
        <div class="flex gap-3 mt-auto">
          ${project.github ? `<a href="${escape(project.github)}" target="_blank" rel="noopener noreferrer" class="proj-btn-ghost flex-1"><i class="fab fa-github" style="position:inherit;"></i><span>${escape(t("projects.github_btn"))}</span></a>` : ""}
          ${project.demo ? `<a href="${escape(project.demo)}" target="_blank" rel="noopener noreferrer" class="proj-btn-accent flex-1"><i class="fas fa-external-link-alt" style="position:inherit;"></i><span>${escape(t("projects.demo_btn"))}</span></a>` : ""}
        </div>
      </div>
    </article>`;
  }).join("");
}

function historyCards(kind, rows, lang) {
  const t = useTranslation(lang);
  const teaching = kind === "teaching";
  const items = [...rows];
  // Respect admin ordering; when two entries share the same order, show the
  // current IPCHILE role first (the existing portfolio convention).
  if (!teaching) items.sort((a,b) => (Number(a.sort_order ?? 0) - Number(b.sort_order ?? 0))
    || Number(/ipchile|profesional de chile/i.test(b.company)) - Number(/ipchile|profesional de chile/i.test(a.company)));
  return items.map(job => {
    const roleIcon = teaching ? `<div class="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 text-on-accent text-xl" style="background:var(--accent);">
        <i class="${/docente|lecturer|teacher/i.test(job.title) ? "fas fa-chalkboard-teacher" : "fas fa-headset"}"></i></div>` : "";
    const list = teaching ? job.activities : job.achievements;
    return `<article class="card-glass p-7 flex flex-col">
      <div class="flex flex-wrap items-start gap-4 mb-4">
        ${roleIcon}
        <div class="flex-1 min-w-0">
          <h3 class="font-body font-bold text-foreground text-lg leading-tight">${escape(job.title)}</h3>
          <p class="font-body text-sm mt-1" style="color:var(--accent);">${escape(job.company)}</p>
        </div>
        <span class="ml-auto font-body text-xs font-medium px-3 py-1.5 rounded-full flex-shrink-0 mt-1" style="background:color-mix(in srgb, var(--accent) 12%, transparent);color:var(--accent);border:1px solid color-mix(in srgb, var(--accent) 25%, transparent);">${escape(job.period)}</span>
      </div>
      <div class="divider-accent mb-4"></div>
      <p class="font-body text-sm leading-relaxed mb-5" style="color:var(--text-muted);">${escape(job.description)}</p>
      <div class="mb-6 flex-grow">
        <p class="font-body text-xs font-semibold uppercase tracking-wider mb-3 text-foreground">${escape(t(teaching ? "teaching.activities_title" : "work.achievements_title"))}</p>
        <ul class="space-y-2">${list.map(item => `<li class="flex items-start gap-3"><div class="timeline-dot mt-[6px]"></div><span class="font-body text-sm" style="color:var(--text-gray);">${escape(item)}</span></li>`).join("")}</ul>
      </div>
      <div class="flex flex-wrap gap-2">${badges(job.technologies)}</div>
    </article>`;
  }).join("");
}

export function renderContentCards(kind, rows, lang = "es", fallback = false) {
  if (!["projects", "work", "teaching"].includes(kind)) throw new Error("Unknown content section");
  validateRows(kind, rows);
  if (!rows.length) return `<p class="col-span-full text-center text-muted py-8">${lang === "es" ? "No hay contenido publicado en esta sección." : "No published content in this section."}</p>`;
  return kind === "projects" ? projectCards(rows, lang, fallback) : historyCards(kind, rows, lang);
}
