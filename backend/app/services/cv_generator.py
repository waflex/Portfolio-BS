"""
Generador de CV en PDF a partir de Markdown.

El Markdown se escribe con una estructura simple y estable:

    # Nombre
    **Cargo**
    - dato de contacto
    ## Sección
    ### Puesto / Proyecto
    **Empresa** — Ubicación | Periodo
    - logro
    | Columna | Columna |

Cualquier fallo de parseo o de renderizado se propaga como CVError para que
el router pueda servir el PDF de respaldo.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
SOURCE_DIR = BASE_DIR / "cv"
FALLBACK_DIR = SOURCE_DIR / "fallback"

SUPPORTED_LANGS = ("es", "en")

# ── Paleta ───────────────────────────────────────────────────────────────────
INK = colors.HexColor("#15211C")
MUTED = colors.HexColor("#5D6D66")
ACCENT = colors.HexColor("#0E9F6E")
ACCENT_DARK = colors.HexColor("#0A6B4A")
RULE = colors.HexColor("#DCE6E1")
SOFT = colors.HexColor("#F3F8F5")
WHITE = colors.white

ACCENT_HEX = "#0A6B4A"

_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u20E3]"
)


class CVError(Exception):
    """Error base de generación del CV."""


class CVParseError(CVError):
    """El Markdown no tiene la estructura esperada."""


# ── Modelo ───────────────────────────────────────────────────────────────────


@dataclass
class Item:
    title: str
    meta: str | None = None
    stack: str | None = None
    bullets: list[str] = field(default_factory=list)
    paragraphs: list[str] = field(default_factory=list)


@dataclass
class Section:
    title: str
    paragraphs: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    items: list[Item] = field(default_factory=list)


@dataclass
class CVData:
    name: str
    role: str
    contact: list[str]
    sections: list[Section]


# ── Parseo Markdown ──────────────────────────────────────────────────────────


def _clean(line: str) -> str:
    return _EMOJI_RE.sub("", line).strip()


def _is_table_separator(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c) and any(cells)


def _table_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_cv(text: str) -> CVData:
    name = ""
    role = ""
    contact: list[str] = []
    sections: list[Section] = []
    section: Section | None = None
    item: Item | None = None

    for raw in text.splitlines():
        line = _clean(raw)
        if not line or line in {"---", "***", "___"}:
            continue

        if line.startswith("# "):
            name = line[2:].strip()
            continue

        if line.startswith("## "):
            section = Section(title=line[3:].strip())
            sections.append(section)
            item = None
            continue

        if line.startswith("### "):
            if section is None:
                raise CVParseError("Se encontró un ítem antes de una sección")
            item = Item(title=line[4:].strip())
            section.items.append(item)
            continue

        if line.startswith("|"):
            if section is None:
                raise CVParseError("Tabla fuera de una sección")
            cells = _table_cells(line)
            if _is_table_separator(cells):
                continue
            section.rows.append(cells)
            continue

        if line.startswith("- "):
            value = line[2:].strip()
            if section is None:
                contact.append(value)
            elif item is not None:
                item.bullets.append(value)
            else:
                section.bullets.append(value)
            continue

        # "**Stack:** React, Node.js…"
        stack_match = re.match(r"(?i)^\*\*stack\s*:?\*\*\s*(.+)$", line)
        if stack_match:
            if item is None:
                raise CVParseError("Stack fuera de un ítem")
            item.stack = "Stack: " + stack_match.group(1).strip()
            continue

        # Línea completamente en negrita: cargo del encabezado
        bold = re.fullmatch(r"\*\*(.+?)\*\*", line)
        if bold and section is None and not role and not contact:
            role = bold.group(1).strip()
            continue

        # Línea que empieza en negrita: "**Empresa** — Ciudad | Periodo"
        bold_prefix = re.match(r"^\*\*(.+?)\*\*(.*)$", line)
        if bold_prefix and section is not None:
            if item is not None and item.meta is None:
                item.meta = line
            else:
                (item.paragraphs if item else section.paragraphs).append(line)
            continue

        if section is None:
            # Texto suelto antes de la primera sección: se ignora.
            continue

        (item.paragraphs if item else section.paragraphs).append(line)

    if not name:
        raise CVParseError("Falta el nombre (# Nombre)")
    if not sections:
        raise CVParseError("No se encontró ninguna sección (## Sección)")
    if not any(
        s.paragraphs or s.bullets or s.rows or s.items for s in sections
    ):
        raise CVParseError("El CV no tiene contenido")

    return CVData(name=name, role=role, contact=contact, sections=sections)


# ── Tipografía ───────────────────────────────────────────────────────────────

_FONT_FILES = {
    "CVSans": "LiberationSans-Regular.ttf",
    "CVSans-Bold": "LiberationSans-Bold.ttf",
    "CVSans-Italic": "LiberationSans-Italic.ttf",
    "CVSans-BoldItalic": "LiberationSans-BoldItalic.ttf",
}

_FONT_DIRS = (
    Path("/usr/share/fonts/truetype/liberation"),
    Path("/usr/share/fonts/truetype/liberation2"),
    Path("/usr/share/fonts/truetype/dejavu"),
)


def _register_fonts() -> tuple[str, str, str, str]:
    """Registra Liberation Sans si está disponible; si no, usa Helvetica."""
    registered = True
    for font_name, filename in _FONT_FILES.items():
        path = next((d / filename for d in _FONT_DIRS if (d / filename).exists()), None)
        if path is None:
            registered = False
            break
        try:
            pdfmetrics.registerFont(TTFont(font_name, str(path)))
        except Exception:  # pragma: no cover - fuente corrupta
            registered = False
            break

    if not registered:
        return (
            "Helvetica",
            "Helvetica-Bold",
            "Helvetica-Oblique",
            "Helvetica-BoldOblique",
        )

    pdfmetrics.registerFontFamily(
        "CVSans",
        normal="CVSans",
        bold="CVSans-Bold",
        italic="CVSans-Italic",
        boldItalic="CVSans-BoldItalic",
    )
    return "CVSans", "CVSans-Bold", "CVSans-Italic", "CVSans-BoldItalic"


FONT_REG, FONT_BOLD, FONT_ITALIC, FONT_BOLD_ITALIC = _register_fonts()


def _styles() -> dict[str, ParagraphStyle]:
    return {
        "name": ParagraphStyle(
            "cv-name", fontName=FONT_BOLD, fontSize=24, leading=27,
            textColor=INK, spaceAfter=2,
        ),
        "role": ParagraphStyle(
            "cv-role", fontName=FONT_BOLD, fontSize=10.2, leading=13,
            textColor=ACCENT_DARK, spaceAfter=6,
        ),
        "contact": ParagraphStyle(
            "cv-contact", fontName=FONT_REG, fontSize=8.2, leading=12,
            textColor=MUTED, alignment=TA_LEFT,
        ),
        "section": ParagraphStyle(
            "cv-section", fontName=FONT_BOLD, fontSize=9.4, leading=11,
            textColor=ACCENT_DARK, spaceBefore=2, spaceAfter=1,
            keepWithNext=1,
        ),
        "body": ParagraphStyle(
            "cv-body", fontName=FONT_REG, fontSize=8.9, leading=12.0,
            textColor=INK, spaceAfter=3.5,
        ),
        "item_title": ParagraphStyle(
            "cv-item-title", fontName=FONT_BOLD, fontSize=10, leading=12,
            textColor=INK,
        ),
        "item_period": ParagraphStyle(
            "cv-item-period", fontName=FONT_REG, fontSize=8.4, leading=12,
            textColor=MUTED, alignment=TA_RIGHT,
        ),
        "item_meta": ParagraphStyle(
            "cv-item-meta", fontName=FONT_REG, fontSize=8.7, leading=11.5,
            textColor=MUTED, spaceBefore=1, spaceAfter=3,
        ),
        "stack": ParagraphStyle(
            "cv-stack", fontName=FONT_ITALIC, fontSize=8.4, leading=11,
            textColor=ACCENT_DARK, spaceAfter=3,
        ),
        "bullet": ParagraphStyle(
            "cv-bullet", fontName=FONT_REG, fontSize=8.8, leading=11.6,
            textColor=INK, leftIndent=11, bulletIndent=0,
            bulletFontName=FONT_REG, bulletFontSize=8.8, spaceAfter=0.2,
        ),
        "table_head": ParagraphStyle(
            "cv-table-head", fontName=FONT_BOLD, fontSize=7.6, leading=9.5,
            textColor=MUTED,
        ),
        "table_label": ParagraphStyle(
            "cv-table-label", fontName=FONT_BOLD, fontSize=8.5, leading=11,
            textColor=ACCENT_DARK,
        ),
        "table_cell": ParagraphStyle(
            "cv-table-cell", fontName=FONT_REG, fontSize=8.5, leading=11,
            textColor=INK,
        ),
    }


def _inline(text: str) -> str:
    """Escapa XML y convierte **negrita**, *cursiva* y URLs en enlaces."""
    value = escape(text)
    value = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", value)
    value = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", value)
    value = re.sub(
        r"(https?://[^\s<]+)",
        rf'<link href="\1" color="{ACCENT_HEX}">\1</link>',
        value,
    )
    value = re.sub(
        r"([\w.+-]+@[\w.-]+\.\w+)",
        rf'<link href="mailto:\1" color="{ACCENT_HEX}">\1</link>',
        value,
    )
    return value


def _contact_paragraphs(
    contact: list[str], style: ParagraphStyle
) -> list[Paragraph]:
    parts: list[str] = []
    for entry in contact:
        entry = entry.strip()
        if not entry:
            continue
        match = re.fullmatch(r"([^:]{2,20}):\s*(https?://\S+)", entry)
        if match:
            label, url = match.groups()
            parts.append(
                f'{escape(label)}: <link href="{escape(url)}" '
                f'color="{ACCENT_HEX}">{escape(url)}</link>'
            )
        elif entry.startswith("http"):
            parts.append(
                f'<link href="{escape(entry)}" color="{ACCENT_HEX}">'
                f"{escape(entry)}</link>"
            )
        elif "@" in entry and " " not in entry:
            parts.append(
                f'<link href="mailto:{escape(entry)}" color="{ACCENT_HEX}">'
                f"{escape(entry)}</link>"
            )
        else:
            parts.append(_inline(entry))

    if not parts:
        return []

    separator = ' <font color="#A9B7B1">·</font> '
    # Primera línea: datos directos. Segunda: perfiles y enlaces.
    split_at = 4 if len(parts) > 4 else len(parts)
    lines = [parts[:split_at], parts[split_at:]]
    return [
        Paragraph(separator.join(line), style) for line in lines if line
    ]


# ── Render ───────────────────────────────────────────────────────────────────


def _table_flowable(section: Section, styles: dict[str, ParagraphStyle], width: float) -> Table:
    if not section.rows:
        raise CVParseError(f"La sección '{section.title}' no tiene filas")

    columns = max(len(r) for r in section.rows)
    rows = [r + [""] * (columns - len(r)) for r in section.rows]

    if columns == 2:
        widths = [width * 0.20, width * 0.80]
        # Las tablas de dos columnas (habilidades, idiomas) no necesitan
        # cabecera: la primera columna ya actúa como etiqueta.
        if len(rows) > 1:
            rows = rows[1:]
    elif columns == 3:
        widths = [width * 0.13, width * 0.40, width * 0.47]
    else:
        widths = [width / columns] * columns

    data = []
    for row_index, row in enumerate(rows):
        cells = []
        for col_index, cell in enumerate(row):
            if columns == 3 and row_index == 0:
                style = styles["table_head"]
            elif col_index == 0:
                style = styles["table_label"]
            else:
                style = styles["table_cell"]
            cells.append(Paragraph(_inline(cell), style))
        data.append(cells)

    table = Table(
        data, colWidths=widths, repeatRows=1 if columns == 3 else 0,
        hAlign="LEFT",
    )
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, RULE),
    ]
    if columns == 3:
        commands += [
            ("BACKGROUND", (0, 0), (-1, 0), SOFT),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ]
    table.setStyle(TableStyle(commands))
    return table


def _item_flowables(
    item: Item, styles: dict[str, ParagraphStyle], width: float
) -> list:
    flowables: list = []

    meta_left = item.meta
    period = ""
    if item.meta and "|" in item.meta:
        meta_left, period = item.meta.rsplit("|", 1)
        meta_left = meta_left.strip()

    header = Table(
        [
            [
                Paragraph(_inline(item.title), styles["item_title"]),
                Paragraph(_inline(period.strip()), styles["item_period"]),
            ]
        ],
        colWidths=[width * 0.72, width * 0.28],
        hAlign="LEFT",
    )
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    # El encabezado nunca debe quedar solo al final de una página.
    head_block: list = [header]
    if meta_left:
        head_block.append(Paragraph(_inline(meta_left), styles["item_meta"]))
    if item.stack:
        head_block.append(Paragraph(_inline(item.stack), styles["stack"]))

    paragraphs = list(item.paragraphs)
    bullets = list(item.bullets)
    if paragraphs:
        head_block.append(Paragraph(_inline(paragraphs.pop(0)), styles["body"]))
    elif bullets:
        head_block.append(
            Paragraph(_inline(bullets.pop(0)), styles["bullet"], bulletText="•")
        )
    flowables.append(KeepTogether(head_block))

    for paragraph in paragraphs:
        flowables.append(Paragraph(_inline(paragraph), styles["body"]))
    for bullet in bullets:
        flowables.append(Paragraph(_inline(bullet), styles["bullet"], bulletText="•"))

    flowables.append(Spacer(1, 5))
    return flowables


def _section_flowables(
    section: Section, styles: dict[str, ParagraphStyle], width: float
) -> list:
    flowables: list = [
        Paragraph(escape(section.title.upper()), styles["section"]),
        HRFlowable(
            width="100%", thickness=0.7, color=RULE,
            spaceBefore=1, spaceAfter=5,
        ),
    ]

    for paragraph in section.paragraphs:
        flowables.append(Paragraph(_inline(paragraph), styles["body"]))

    if section.rows:
        flowables.append(_table_flowable(section, styles, width))
        flowables.append(Spacer(1, 6))

    for item in section.items:
        flowables.extend(_item_flowables(item, styles, width))

    for bullet in section.bullets:
        flowables.append(Paragraph(_inline(bullet), styles["bullet"], bulletText="•"))
    if section.bullets:
        flowables.append(Spacer(1, 6))

    return flowables


class _NumberedCanvas(pdfcanvas.Canvas):
    """Canvas que añade «Página X de Y» al pie."""

    def __init__(
        self,
        *args,
        footer_left: str = "",
        page_format: str = "Página {page} de {total}",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._footer_left = footer_left
        self._page_format = page_format
        self._saved_pages: list[dict] = []

    def showPage(self):  # noqa: N802 (API de ReportLab)
        self._saved_pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_pages)
        for state in self._saved_pages:
            self.__dict__.update(state)
            self._draw_footer(total)
            super().showPage()
        super().save()

    def _draw_footer(self, total: int) -> None:
        width, _ = self._pagesize
        self.saveState()
        self.setStrokeColor(RULE)
        self.setLineWidth(0.5)
        self.line(40, 30, width - 40, 30)
        self.setFont(FONT_REG, 7.4)
        self.setFillColor(MUTED)
        self.drawString(40, 19, self._footer_left)
        self.drawRightString(
            width - 40,
            19,
            self._page_format.format(page=self._pageNumber, total=total),
        )
        self.restoreState()


def render_cv(data: CVData, lang: str) -> bytes:
    buffer = BytesIO()
    width = A4[0] - 80  # márgenes de 40 pt

    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=38,
        bottomMargin=40,
        title=f"{data.name} — Curriculum Vitae",
        author=data.name,
        subject=data.role or "Curriculum Vitae",
        creator="jrtdev.cl",
        keywords=", ".join(
            ["Curriculum Vitae", data.role, "Full Stack", "React", "Node.js"]
        ),
    )
    frame = Frame(
        doc.leftMargin, doc.bottomMargin, doc.width, doc.height,
        id="cv-frame", leftPadding=0, rightPadding=0,
        topPadding=0, bottomPadding=0,
    )
    doc.addPageTemplates(
        [PageTemplate(id="cv", frames=[frame], onPage=_decorate_page)]
    )

    styles = _styles()
    story: list = [
        Paragraph(escape(data.name), styles["name"]),
    ]
    if data.role:
        story.append(Paragraph(escape(data.role.upper()), styles["role"]))
    if data.contact:
        story.extend(_contact_paragraphs(data.contact, styles["contact"]))
    story.append(Spacer(1, 7))
    story.append(
        HRFlowable(width="100%", thickness=1.4, color=ACCENT, spaceAfter=2)
    )

    for section in data.sections:
        story.append(Spacer(1, 7))
        story.extend(_section_flowables(section, styles, width))

    # Un spacer final que no cabe crea una página en blanco.
    while story and isinstance(story[-1], Spacer):
        story.pop()

    footer_left = f"{data.name}  ·  jrtdev.cl"
    page_format = (
        "Página {page} de {total}" if lang == "es" else "Page {page} of {total}"
    )
    doc.build(
        story,
        canvasmaker=lambda *a, **kw: _NumberedCanvas(
            *a,
            footer_left=footer_left,
            page_format=page_format,
            **kw,
        ),
    )
    return buffer.getvalue()


def _decorate_page(canv: pdfcanvas.Canvas, doc) -> None:  # noqa: ARG001
    canv.saveState()
    canv.setFillColor(ACCENT)
    canv.rect(0, A4[1] - 5, A4[0], 5, stroke=0, fill=1)
    canv.restoreState()


# ── API pública ──────────────────────────────────────────────────────────────


def source_path(lang: str) -> Path:
    return SOURCE_DIR / f"{lang}.md"


@lru_cache(maxsize=8)
def _build_cached(lang: str, mtime_ns: int) -> bytes:
    path = source_path(lang)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CVError(f"No se pudo leer {path}") from exc
    data = parse_cv(text)
    return render_cv(data, lang)


def generate_cv_pdf(lang: str) -> bytes:
    if lang not in SUPPORTED_LANGS:
        raise CVError(f"Idioma no soportado: {lang}")
    path = source_path(lang)
    if not path.exists():
        raise CVError(f"No existe la fuente del CV: {path}")
    return _build_cached(lang, path.stat().st_mtime_ns)


def fallback_pdf(lang: str) -> bytes | None:
    path = FALLBACK_DIR / f"{lang}.pdf"
    try:
        return path.read_bytes()
    except OSError:
        return None
