# Despliegue en el VPS — jrtdev.cl

Arquitectura final:

```
Internet → Cloudflare (proxy + TLS) → VPS :443 (Origin Certificate)
                                        └─ nginx
                                           ├─ jrtdev.cl          → /var/www/jrtdev.cl  (Astro estático)
                                           ├─ jrtdev.cl/api/     → 127.0.0.1:8000      (FastAPI)
                                           └─ foundry.jrtdev.cl  → 127.0.0.1:30000     (Foundry VTT, sin cambios)
```

- El backend (FastAPI + PostgreSQL 16) corre en Docker.
- `jrtdev.cl` ya apunta por Cloudflare a este VPS, no se toca DNS.
- El certificado del origen (`*.jrtdev.cl`) ya existe en `/etc/nginx/ssl/`.
- No se usa Certbot: Cloudflare entrega el TLS público y el origen usa el Origin Certificate.

## Requisitos en el VPS

- Ubuntu 22.04 (verificado).
- Docker + plugin `docker compose`.
- `pnpm` (vía `corepack`, Node 24 ya instalado).
- `backend/.env` con secretos (no está en git).
- `/var/www/jrtdev.cl` escribible por `waflex`.

## 1. Preparar el sistema (una sola vez, requiere sudo)

En PuTTY, conectado como `waflex`:

```bash
# Docker Engine + Compose plugin
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker waflex

# pnpm mediante corepack
sudo corepack enable
corepack prepare pnpm@9 --activate

# Directorio del sitio
sudo mkdir -p /var/www/jrtdev.cl
sudo chown -R waflex:www-data /var/www/jrtdev.cl
sudo chmod 755 /var/www/jrtdev.cl
```

> Cierra la sesión SSH y vuelve a entrar para que el grupo `docker` tome efecto:
> ```bash
> docker run --rm hello-world
> ```

## 2. Secretos del backend

El archivo `backend/.env` no está versionado. Desde tu PC:

```powershell
pscp -P 44022 -i "C:\Users\madar\OneDrive\Escritorio\KEys\Casa.ppk" `
  "C:\Users\madar\OneDrive\Documentos\Proyectos\Portfolio-BS\backend\.env" `
  waflex@94.249.185.238:/home/waflex/portfolio/backend/.env
```

Debe contener al menos:

```dotenv
ADMIN_PASSWORD=...
JWT_SECRET=...
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=...
SMTP_PASS=...
CONTACT_EMAIL=contacto@jrtdev.cl
```

## 3. Nginx para el portafolio (una sola vez, requiere sudo)

Después de actualizar el repo (paso 4), crea el sitio:

```bash
sudo cp ~/portfolio/deploy/nginx-jrtdev.cl.conf /etc/nginx/sites-available/jrtdev.cl
sudo ln -sf /etc/nginx/sites-available/jrtdev.cl /etc/nginx/sites-enabled/jrtdev.cl
sudo nginx -t
sudo systemctl reload nginx
```

Foundry sigue servido por su propio archivo `sites-enabled/foundry.jrtdev.cl`.

## 4. Deploy

```bash
cd ~/portfolio
git pull
./deploy.sh
```

El script hace, en orden:

1. Backup de PostgreSQL en `~/backups/`.
2. `git pull` de `main`.
3. `docker compose build api && docker compose up -d`.
4. Espera `GET /api/health`.
5. `migrate.py` y `seed.py` (idempotentes).
6. `pnpm install --frozen-lockfile && pnpm build` (con la API arriba, para que el contenido venga de la BD).
7. Publica `dist/` en `/var/www/jrtdev.cl`.

## 5. Verificación

```bash
curl -s http://127.0.0.1:8000/api/health
curl -sk --resolve jrtdev.cl:443:127.0.0.1 https://jrtdev.cl/ | head
curl -sI https://jrtdev.cl/
curl -sI https://foundry.jrtdev.cl/
```

Y desde el navegador:

- https://jrtdev.cl
- https://jrtdev.cl/en/
- https://jrtdev.cl/testimonials
- https://jrtdev.cl/admin
- https://foundry.jrtdev.cl (debe seguir funcionando)

## Notas

- `docker-compose.yml` publica la API solo en `127.0.0.1:8000` y no expone PostgreSQL. Nginx es el único punto de entrada.
- Foundry escucha en `0.0.0.0:30000`, por lo que sigue accesible directo por IP:30000. Si quieres cerrarlo, hay que cambiar su configuración para que escuche en `127.0.0.1` y dejarlo solo detrás de nginx.
- Los archivos subidos desde el admin viven dentro del contenedor (`/app/uploads`). Si quieres que sobrevivan a reconstrucciones, conviene añadir un volumen en `docker-compose.yml`.
