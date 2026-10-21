"""Tests del generador de CV y del endpoint de descarga."""

import pytest

from app.services import cv_generator


def test_generate_spanish_pdf():
    pdf = cv_generator.generate_cv_pdf("es")
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 5_000


def test_generate_english_pdf():
    pdf = cv_generator.generate_cv_pdf("en")
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 5_000


def test_parse_cv_exposes_sections():
    text = cv_generator.source_path("es").read_text(encoding="utf-8")
    data = cv_generator.parse_cv(text)
    assert data.name == "Jonathan Rojas Troncoso"
    titles = [section.title for section in data.sections]
    assert "Experiencia Profesional" in titles
    assert "Habilidades Técnicas" in titles


def test_parse_cv_rejects_malformed_source():
    with pytest.raises(cv_generator.CVParseError):
        cv_generator.parse_cv("texto sin nombre ni secciones")


def test_fallback_pdfs_exist():
    assert cv_generator.fallback_pdf("es") is not None
    assert cv_generator.fallback_pdf("en") is not None


@pytest.mark.asyncio
async def test_cv_endpoint_returns_pdf(client):
    response = await client.get("/api/cv?lang=es")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.headers["x-cv-source"] == "generated"
    assert response.content.startswith(b"%PDF")


@pytest.mark.asyncio
async def test_cv_endpoint_head(client):
    response = await client.head("/api/cv?lang=en")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.headers["x-cv-source"] == "generated"


@pytest.mark.asyncio
async def test_cv_endpoint_rejects_unknown_lang(client):
    response = await client.get("/api/cv?lang=fr")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_cv_endpoint_uses_fallback_on_error(client, monkeypatch):
    def boom(lang):  # noqa: ARG001
        raise RuntimeError("generación rota")

    monkeypatch.setattr(cv_generator, "generate_cv_pdf", boom)

    response = await client.get("/api/cv?lang=en")
    assert response.status_code == 200
    assert response.headers["x-cv-fallback"] == "1"
    assert response.headers["x-cv-source"] == "fallback"
    assert response.content.startswith(b"%PDF")
