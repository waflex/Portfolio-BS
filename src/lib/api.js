/**
 * Utilidad para cargar datos desde la API con fallback a datos estáticos.
 * Se usa en el frontmatter de componentes Astro (build-time).
 *
 * En producción (servidor), el backend corre en localhost:8000 antes del build.
 * En desarrollo, si no hay backend, se cae al fallback importado.
 */

import { SERVER_API } from "./config";

export async function fetchFromAPI(endpoint, fallback) {
  try {
    const url = SERVER_API + endpoint;
    const res = await fetch(url, { signal: AbortSignal.timeout(3000) });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const rows = await res.json();
    if (!Array.isArray(rows)) throw new Error("Invalid content: " + endpoint);
    return rows;
  } catch (err) {
    if (process.env.REQUIRE_CONTENT_API === "1") throw err;
    console.warn("[api] No se pudo conectar con " + endpoint + " — usando fallback");
    return fallback;
  }
}
