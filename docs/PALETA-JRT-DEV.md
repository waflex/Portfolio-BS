# Paleta JRT Dev

La fuente única de colores de interfaz es `src/styles/theme.css`. Se importa desde `src/styles/global.css`; los componentes Astro, las tarjetas dinámicas, el panel de administración y las utilidades Tailwind referencian los mismos tokens CSS.

| Token | Valor inicial | Uso |
|---|---|---|
| `--bg-main` | `#050D21` | Fondo principal, basado en el color de fondo del logo |
| `--bg-dark` | `#0B182B` | Superficies secundarias |
| `--surface-raised` | `#11243A` | Tarjetas de contenido |
| `--accent` | `#18DDE3` | Botones, enlaces destacados y títulos de acento |
| `--accent-hover` | `#00C0CB` | Interacción |
| `--accent-on` | `#06131D` | Texto sobre el acento |
| `--accent-secondary` | `#43E2B5` | Segundo acento del logo y estado de éxito |
| `--text-white` | `#F0F5FA` | Títulos y texto destacado |
| `--text-gray` | `#CAD5E2` | Texto principal |
| `--text-muted` | `#A0B2C6` | Texto secundario |

Para cambiar la paleta, edita ese archivo y recompila. Las transparencias, sombras y bordes se derivan mediante `color-mix()`, por lo que no hace falta buscar equivalentes RGBA en componentes. Los estilos de éxito, error, información, advertencia y calificación son semánticos: mantenlos legibles.

En Tailwind usa `text-foreground`, `text-copy`, `text-muted`, `text-on-accent`, `bg-accent`, `bg-surface-dark`, `border-accent` o las variables en CSS. No cambies los colores propios de iconos tecnológicos, insignias de certificación ni recursos gráficos del usuario cuando cambies el tema.

La paleta del generador de CV PDF se conserva independiente: este cambio es exclusivamente visual para la interfaz web.

## Referencias y siguiente iteración

A partir de la [colección de portfolios de Hostinger](https://www.hostinger.com/es/tutoriales/portafolio-de-programador/), tomar como referencia la jerarquía clara de Brittany Chiang (trayectoria y tecnologías legibles), la separación de facetas de Matt Farley y la presentación de proyectos mediante casos de Tamal Sen. No reproducir diseños ni contenidos ajenos. La paleta de esta rama es el primer ajuste; conservar la estructura, funcionalidad, fotos y API actuales mientras se evalúa el rediseño UI.

Cuando se decida separar las dos audiencias, `jrtdev.cl/` puede pasar a ser la página corporativa, con servicios, casos y vías de contacto, y `jrtdev.cl/portafolio/` el perfil profesional (experiencia, certificaciones, proyectos y CV). Revisar rutas bilingües, canonicals, enlaces, anclas, SEO y compatibilidad con los enlaces de CV existentes antes de mover rutas; mantener API y administración operativas y utilizar redirecciones cuando corresponda. No realizar esta separación todavía.
