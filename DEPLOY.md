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
sudo bash ~/portfolio/deploy/bootstrap.sh
```

El script instala Docker Engine + Compose plugin, agrega `waflex` al grupo
`docker`, habilita `pnpm` con `corepack` y crea `/var/www/jrtdev.cl`.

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
5. `migrate.py`. La publicación no inserta ejemplos. En instalaciones nuevas, carga el contenido desde el admin antes de publicar.
6. `pnpm install --frozen-lockfile && REQUIRE_CONTENT_API=1 pnpm build` (con la API arriba, para que el contenido venga de la BD).
7. Publica `dist/` en `/var/www/jrtdev.cl`.

Antes de la primera publicación con estos cambios, comprueba desde el admin que la experiencia actual en IPCHILE esté registrada en español e inglés, junto al resto de contenido existente. El build de producción lee la base de datos real; no añade entradas de ejemplo si faltan. No es necesario resembrar ni borrar los datos. Después del primer despliegue con contenido dinámico, guardar en el admin se reflejará al cargar o volver a la pestaña del sitio, sin repetir el deploy. Proyectos, experiencia y docencia consultan su API pública sin caché; si falla la consulta se conserva el HTML inicial o el último resultado válido. Un build posterior actualiza el respaldo HTML y su contenido indexable.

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
- https://jrtdev.cl/api/cv?lang=es (descarga PDF)
- https://jrtdev.cl/api/cv?lang=en (descarga PDF)
- https://foundry.jrtdev.cl (debe seguir funcionando)

## 6. CV en PDF dinámico

El CV se genera al vuelo con ReportLab:

- Endpoint: `GET /api/cv?lang=es|en` (responde `application/pdf` con `Content-Disposition: attachment`).
- Fuente editable: `backend/cv/es.md` y `backend/cv/en.md`.
- Respaldo: `backend/cv/fallback/es.pdf` y `backend/cv/fallback/en.pdf`.
- Si el Markdown no parsea o falla el render, la API devuelve el PDF de respaldo con las cabeceras `X-CV-Source: fallback` y `X-CV-Fallback: 1`.
- Si la API está caída, nginx sirve el PDF estático (`/assets/files/CVJRES.pdf` o `CVJREN.pdf`) mediante `error_page` para `/api/cv`.
- La imagen del backend instala `fonts-liberation` para el diseño del PDF.

Para cambiar el CV: edita los Markdown canónicos en `backend/cv/`, regenera los PDFs en `backend/cv/fallback/` y sincroniza ambos idiomas con sus copias públicas (`public/assets/files/CVJRES.pdf`, `CVJREN.pdf` y los Markdown correspondientes). Así nginx no servirá un CV antiguo si la API está fuera de servicio. Ejecuta `./deploy.sh` y verifica:

```bash
docker exec jrtdev-testimonials-api python -m pytest tests/test_cv.py -q
curl -sI 'https://jrtdev.cl/api/cv?lang=es'
curl -sI 'https://jrtdev.cl/api/cv?lang=en'
```

## Notas

- `docker-compose.yml` publica la API solo en `127.0.0.1:8000` y no expone PostgreSQL. Nginx es el único punto de entrada.
- Foundry escucha en `*:30000`, pero ese puerto no es accesible desde internet (ufw/firewall del proveedor); solo se llega por `foundry.jrtdev.cl` a través de nginx. Verificado con un escaneo externo.
- Las imágenes subidas desde el panel admin se guardan en el volumen Docker `backend_uploads` (`/app/uploads`), por lo que persisten entre rebuilds y redeploys.
