# Mejoras propuestas para jrtdev.cl

Backlog para una futura iteración de Portfolio-BS. El objetivo es que el sitio funcione tanto como portafolio profesional de Jonathan Rojas como punto de entrada a los servicios de JRT Dev, sin reemplazar el panel de administración.

## 1. Corregir primero el contenido público

- [ ] **CV ES/EN:** revisar el texto de disponibilidad y no anunciar incorporación inmediata si no corresponde. Actualizar `backend/cv/es.md`, `backend/cv/en.md` y los PDF de respaldo en `backend/cv/fallback/`. Comprobar las dos descargas desde el sitio una vez publicadas.
- [ ] **Experiencia:** mostrar primero Soporte TI en IPCHILE y mantener docencia como experiencia complementaria. Unificar las fechas de trabajo freelance entre la web y los CV después de contrastarlas.
- [ ] **Testimonios:** ocultar la valoración cuando no haya suficientes reseñas aprobadas; eliminar el 4,5 fijo de la portada y de las estadísticas. Mostrar solo un promedio calculado con reseñas publicadas y, si se muestra, indicar cuántas son.
- [ ] **Enlaces:** usar una sola URL de LinkedIn, revisar las demos sin iniciar sesión y reemplazar los enlaces privados o protegidos por una alternativa pública (captura, caso o demo). Usar un saludo inicial de WhatsApp que no esté limitado a desarrollo web.

## 2. Rediseño: dos caminos desde la portada

- **Perfil profesional:** mantener el nombre y la identidad visual negra y verde. Destacar soporte TI y desarrollo web, con el botón «Ver experiencia y CV».
- **JRT Dev:** añadir el botón «Explorar servicios JRT Dev». Explicar los servicios en voz de marca («Somos JRT Dev»): desarrollo web y automatización, soporte y consultoría TI, y administración de servidores Linux.
- **Imágenes y recorrido:** retrato en la portada, foto personal en «Sobre mí» y una captura por proyecto. Mantener las secciones de experiencia, servicios, casos y contacto legibles tanto en escritorio como en móvil.
- **Casos destacados:** presentar Rúbrica de Notas (automatización para docentes), Realweb / Real, Sabor y Cocina (web para un negocio local) y Server Admin (infraestructura, con una captura que use datos ficticios). Contar el problema, qué se hizo y el resultado. Dejar Inventario como caso histórico de Valle Central y FichaVet identificado como prototipo; no tratarlos como demos listas.

## 3. Reutilizar el admin y aclarar la publicación

- El admin ya permite moderar testimonios y gestionar proyectos, experiencia y docencia por idioma, con orden y estado activo. Usarlo como fuente de esos contenidos; no crear un panel paralelo.
- Astro ya consulta la API. Con `output: 'static'` y `fetchFromAPI` en el frontmatter, proyectos, experiencia y docencia se resuelven **durante el build**. Guardar en el admin actualiza la base, pero el HTML publicado no cambia hasta regenerarlo. Los testimonios se consultan **al visitar la página**, por lo que la moderación no requiere recompilar.
- **Recomendación inicial:** distinguir «Guardar» de «Publicar» y hacer explícito cuándo se regenera el sitio. El flujo de publicación debe construir el frontend con la API disponible y sin volver a cargar datos de ejemplo para cada edición. Si se quiere que un cambio guardado aparezca de inmediato, evaluar carga dinámica para esas secciones sin perder el contenido indexable.
- Hacer opcional el enlace de GitHub en proyectos y permitir limpiar enlaces de demo obsoletos desde el admin. El caso de un repositorio privado debe poder mostrarse con una captura o enlace al caso, sin enlazar al código.
- Los textos de portada, «Sobre mí», servicios y el CV requieren cambios en sus fuentes actuales. Hacerlos administrables más adelante solo si vale la pena editarlos con frecuencia.

## 4. SEO, contacto y revisión antes de publicar

- [ ] Generar un sitemap para `jrtdev.cl` y corregir la directiva `Sitemap` en `public/robots.txt`. Verificar las rutas ES/EN, canonical y hreflang, y usar una imagen de marca en formato adecuado para compartir enlaces.
- [ ] En el formulario, mostrar éxito únicamente cuando el servidor acepte el envío correctamente. Si el correo no está configurado, devolver un error útil y mantener el enlace de contacto como alternativa. Probar la entrega con un mensaje de prueba autorizado.
- [ ] Revisar portada, imágenes, navegación y botones en escritorio y móvil. Abrir los CV y demos como visitante sin sesión. Confirmar que una edición en el admin aparece en el sitio tras publicar y que una reseña aprobada se refleja sin regenerar el frontend.

**Orden sugerido:** CV y experiencia → valoración y enlaces → portada, servicios y casos → publicación desde el admin y revisión final.
