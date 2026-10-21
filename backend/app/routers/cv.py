"""Descarga del CV en PDF generado al vuelo desde Markdown."""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response
from starlette.concurrency import run_in_threadpool

from app.services import cv_generator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/cv", tags=["cv"])


@router.get("", response_class=Response)
async def download_cv(
    lang: Literal["es", "en"] = Query("es", description="Idioma del CV"),
):
    """Genera el CV en PDF y lo entrega como descarga.

    Si la fuente Markdown está corrupta o ReportLab falla, se devuelve el PDF
    estático de respaldo con la cabecera ``X-CV-Fallback: 1``.
    """
    filename = f"Jonathan-Rojas-CV-{lang.upper()}.pdf"

    try:
        pdf = await run_in_threadpool(cv_generator.generate_cv_pdf, lang)
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "public, max-age=300",
                "X-CV-Source": "generated",
            },
        )
    except Exception:
        logger.exception("Falló la generación del CV (%s); usando respaldo", lang)
        pdf = cv_generator.fallback_pdf(lang)
        if pdf is None:
            raise HTTPException(
                status_code=500,
                detail="No se pudo generar el CV y no hay respaldo disponible",
            )
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-CV-Source": "fallback",
                "X-CV-Fallback": "1",
            },
        )


@router.head("", include_in_schema=False)
async def download_cv_head(
    lang: Literal["es", "en"] = Query("es", description="Idioma del CV"),
):
    """HEAD para monitoreo: mismas cabeceras, sin cuerpo."""
    response = await download_cv(lang)
    response.body = b""
    return response
