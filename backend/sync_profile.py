"""Corrección única de experiencia y docencia (ES/EN, diciembre 2026).

Conserva IDs de las entradas existentes, no borra registros y no vuelve a
escribir futuras modificaciones del panel admin una vez aplicada.
"""
from sqlalchemy import select, text

from app.models import WorkHistory, TeachingHistory
from seed import WORK_DATA, TEACHING_DATA
from seed_en import WORK_EN, TEACHING_EN

MIGRATION = "cv-profile-sync-2026-12-27"


async def sync_profile(session):
    # El registro se reserva en la misma transacción que los cambios.
    await session.execute(text(
        "CREATE TABLE IF NOT EXISTS profile_migrations "
        "(name VARCHAR(100) PRIMARY KEY)"
    ))
    if (await session.execute(
        text("INSERT INTO profile_migrations(name) VALUES (:name) "
             "ON CONFLICT (name) DO NOTHING RETURNING name"),
        {"name": MIGRATION},
    )).scalar_one_or_none() is None:
        return False

    for lang, desired_work, desired_teaching in (
        ("es", WORK_DATA, TEACHING_DATA), ("en", WORK_EN, TEACHING_EN)
    ):
        works = (await session.scalars(select(WorkHistory).where(
            WorkHistory.lang == lang
        ))).all()
        teachings = (await session.scalars(select(TeachingHistory).where(
            TeachingHistory.lang == lang
        ))).all()

        # Solo perfiles conocidos, no otros registros agregados por el usuario.
        for desired in desired_work:
            record = next((r for r in works
                           if r.title == desired["title"] and r.company == desired["company"]), None)
            if record is None:
                # Impulso Educa estaba en docencia; copiar allí sus datos
                # actuales, sin descartar modificaciones ni tecnologías.
                if "Impulso Educa" not in desired["company"]:
                    continue
                old = next((r for r in teachings if r.active and r.company == desired["company"]), None)
                if old is not None:
                    session.add(WorkHistory(
                        lang=lang, title=old.title, company=old.company,
                        period=desired["period"] if old.period == "2025" else old.period,
                        description=old.description, technologies=old.technologies,
                        achievements=old.activities, sort_order=desired["sort_order"],
                        active=True,
                    ))
                    old.active = False
                continue
            if not record.active:
                continue
            if record.sort_order in (0, 1, 2, 3):
                record.sort_order = desired["sort_order"]
            if "Freelance" in record.title and record.period in ("2018 - Presente", "2018 - Present"):
                record.period = desired["period"]
            if "Valle Central" in record.company:
                if record.description in (
                    "Gestión y mantenimiento de infraestructura TI de la sede.",
                    "Management and maintenance of the campus IT infrastructure. Development of web tools to optimize internal processes. Technical support and training for staff and students.",
                ):
                    record.description = desired["description"]
                continuity = desired["achievements"][-1]
                if continuity not in record.achievements:
                    record.achievements = [*record.achievements, continuity]
            if "IPCHILE" in record.company:
                record.achievements = [
                    a.replace("Microsoft 365 y MFA", "Microsoft 365").replace(
                        "Microsoft 365 access and MFA issues", "Microsoft 365 access issues"
                    ) for a in record.achievements
                ]
            if "Impulso Educa" in record.company:
                if record.period == "2025":
                    record.period = desired["period"]
                for old in teachings:
                    if old.company == record.company and record.active:
                        old.active = False

        for desired in desired_teaching:
            record = next((r for r in teachings if r.title == desired["title"]
                          and r.company == desired["company"] and r.active), None)
            if record and record.period in ("2023 - Presente", "2023 - Present"):
                record.period = desired["period"]
                record.description = desired["description"]
                record.activities = desired["activities"]
                record.sort_order = desired["sort_order"]
    return True
