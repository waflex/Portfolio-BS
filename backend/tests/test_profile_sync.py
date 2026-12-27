"""La corrección de contenido es idempotente y no borra datos."""
import pytest
from sqlalchemy import select
from app.models import WorkHistory, TeachingHistory
from sync_profile import sync_profile


@pytest.mark.asyncio
async def test_profile_sync_once(db_session):
    work = WorkHistory(lang="es", title="Desarrollador Full Stack Freelance",
        company="Proyectos Independientes", period="2018 - Presente",
        description="Trabajo independiente", technologies=[], achievements=[],
        sort_order=1, active=True)
    lecturer = TeachingHistory(lang="es", title="Docente",
        company="Institutos Profesionales", period="2023 - Presente",
        description="Docencia", technologies=[], activities=[],
        sort_order=0, active=True)
    impulso = TeachingHistory(lang="es", title="Administrador Web / Especialista Moodle",
        company="Preuniversitario Impulso Educa", period="2025",
        description="Texto del admin", technologies=[], activities=["Capacitación"],
        sort_order=1, active=True)
    db_session.add_all([work, lecturer, impulso])
    await db_session.flush()
    assert await sync_profile(db_session)
    await db_session.flush()
    assert work.period == "2019 - Presente"
    assert lecturer.period == "2023 - Julio 2026"
    assert not impulso.active
    moved = (await db_session.scalars(select(WorkHistory).where(
        WorkHistory.company == impulso.company))).one()
    assert moved.description == "Texto del admin"
    assert moved.achievements == ["Capacitación"]
    assert moved.period == "Marzo - Julio 2025"
    lecturer.period = "Actualizado en admin"
    await db_session.flush()
    assert not await sync_profile(db_session)
    assert lecturer.period == "Actualizado en admin"
