#!/usr/bin/env bash
# deploy.sh — Deploy del portafolio: backend FastAPI + PostgreSQL + frontend Astro
#
# Uso (en el VPS, como usuario waflex):
#   cd ~/portfolio && ./deploy.sh
#
# Requisitos:
#   - Docker + plugin docker compose
#   - pnpm (o corepack) para el build de Astro
#   - backend/.env con ADMIN_PASSWORD, JWT_SECRET y credenciales SMTP
#   - /var/www/jrtdev.cl escribible por el usuario que ejecuta el script
#   - nginx configurado con deploy/nginx-jrtdev.cl.conf

set -euo pipefail

REPO_DIR="${REPO_DIR:-$HOME/portfolio}"
WWW_DIR="${WWW_DIR:-/var/www/jrtdev.cl}"
BACKUP_DIR="${BACKUP_DIR:-$HOME/backups}"
BRANCH="${BRANCH:-main}"
TS="$(date +%Y%m%d_%H%M%S)"

log() { printf '\n\033[1;36m▶ %s\033[0m\n' "$*"; }
ok()  { printf '\033[1;32m  ✅ %s\033[0m\n' "$*"; }
warn(){ printf '\033[1;33m  ⚠️  %s\033[0m\n' "$*"; }

cd "$REPO_DIR"

# ── 1. Backup de la base de datos ────────────────────────────────────────────
log "Respaldo de base de datos"
mkdir -p "$BACKUP_DIR"
if docker ps --format '{{.Names}}' | grep -qx 'jrtdev-testimonials-db'; then
  docker exec jrtdev-testimonials-db pg_dump -U testimonials testimonials_db \
    > "$BACKUP_DIR/testimonials_$TS.sql"
  ok "Backup en $BACKUP_DIR/testimonials_$TS.sql"
else
  warn "La BD no está corriendo todavía; se omite el backup"
fi

# ── 2. Código fuente ─────────────────────────────────────────────────────────
log "Actualizando código ($BRANCH)"
git fetch origin
git checkout "$BRANCH"
git pull --ff-only origin "$BRANCH"

# ── 3. Backend (FastAPI + PostgreSQL) ────────────────────────────────────────
log "Levantando backend"
if [ ! -f "$REPO_DIR/backend/.env" ]; then
  echo "ERROR: falta $REPO_DIR/backend/.env (ver backend/.env.example)" >&2
  exit 1
fi

cd "$REPO_DIR/backend"
docker compose build api
docker compose up -d

log "Esperando a que la API responda"
for _ in $(seq 1 45); do
  if curl -sf http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    ok "API lista"
    break
  fi
  sleep 1
done
curl -sf http://127.0.0.1:8000/api/health >/dev/null 2>&1 || {
  echo "ERROR: la API no respondió. Logs:" >&2
  docker compose logs --tail=60 api >&2
  exit 1
}

log "Migraciones"
docker exec jrtdev-testimonials-api python migrate.py \
  && ok "Migraciones aplicadas" \
  || warn "migrate.py falló (puede que ya estuvieran aplicadas)"

log "Seed de contenido (español)"
docker exec jrtdev-testimonials-api python seed.py \
  && ok "Seed ES aplicado" \
  || warn "seed.py falló (puede que ya hubiera datos)"

log "Seed de contenido (inglés)"
docker exec jrtdev-testimonials-api python seed_en.py \
  && ok "Seed EN aplicado" \
  || warn "seed_en.py falló (puede que ya hubiera datos)"

# ── 4. Frontend (build estático con la API disponible) ───────────────────────
cd "$REPO_DIR"
if command -v corepack >/dev/null 2>&1; then
  # pnpm 9 no soporta el pnpm-workspace.yaml actual (allowBuilds)
  PNPM=(corepack pnpm@10)
elif command -v pnpm >/dev/null 2>&1; then
  PNPM=(pnpm)
else
  echo "ERROR: no hay pnpm ni corepack instalados" >&2
  exit 1
fi

log "Instalando dependencias del frontend"
"${PNPM[@]}" install --frozen-lockfile

log "Compilando frontend"
"${PNPM[@]}" build

# ── 5. Publicar sitio estático ───────────────────────────────────────────────
log "Publicando en $WWW_DIR"
mkdir -p "$WWW_DIR"
find "$WWW_DIR" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$REPO_DIR/dist/." "$WWW_DIR"/
ok "Sitio publicado"

printf '\n\033[1;32m✅ Deploy completado\033[0m — https://jrtdev.cl\n'
