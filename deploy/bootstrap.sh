#!/usr/bin/env bash
# bootstrap.sh — prepara un VPS Ubuntu recién creado para este portafolio.
#
# Uso:
#   sudo bash ~/portfolio/deploy/bootstrap.sh
#
# Es idempotente: se puede ejecutar varias veces sin efectos secundarios.
# Instala Docker Engine + Compose plugin, habilita pnpm con corepack y crea
# el directorio web del portafolio.

set -euo pipefail

TARGET_USER="${SUDO_USER:-waflex}"
WEB_ROOT="/var/www/jrtdev.cl"

if [ "$(id -u)" -ne 0 ]; then
  echo "Este script debe ejecutarse con sudo." >&2
  exit 1
fi

echo "==> Usuario destino: $TARGET_USER"

# ── Docker ───────────────────────────────────────────────────────────────────
if command -v docker >/dev/null 2>&1; then
  echo "==> Docker ya está instalado: $(docker --version)"
else
  echo "==> Instalando Docker Engine + Compose plugin"
  apt-get update
  apt-get install -y ca-certificates curl gnupg
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  chmod a+r /etc/apt/keyrings/docker.gpg

  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list

  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi

systemctl enable --now docker

# ── Grupo docker ─────────────────────────────────────────────────────────────
if id -nG "$TARGET_USER" | grep -qw docker; then
  echo "==> $TARGET_USER ya pertenece al grupo docker"
else
  echo "==> Agregando $TARGET_USER al grupo docker"
  usermod -aG docker "$TARGET_USER"
fi

# ── pnpm vía corepack ────────────────────────────────────────────────────────
if command -v pnpm >/dev/null 2>&1; then
  echo "==> pnpm ya está instalado: $(pnpm --version)"
else
  echo "==> Habilitando pnpm con corepack"
  corepack enable
  corepack prepare pnpm@10 --activate || true
fi

# ── Directorio web ───────────────────────────────────────────────────────────
echo "==> Creando $WEB_ROOT"
mkdir -p "$WEB_ROOT"
chown -R "$TARGET_USER":www-data "$WEB_ROOT"
chmod 755 "$WEB_ROOT"

echo
echo "✅ Bootstrap completado."
echo "   Cierra la sesión SSH y vuelve a entrar para usar docker sin sudo."
