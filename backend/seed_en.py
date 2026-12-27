"""
Seed del contenido en inglés (proyectos, experiencia y docencia).

La API filtra por `lang`, por lo que el contenido en español y en inglés
viven como filas separadas. Este script es idempotente: solo inserta el
bloque inglés si todavía no existe.

Uso (dentro del contenedor):
    python seed_en.py
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from app.database import async_session, engine
from app.models import Base, Project, TeachingHistory, WorkHistory


PROJECTS_EN = [
    {
        "title": "Inventory Management",
        "description": (
            "Web inventory management system built with JavaScript and "
            "Express.js on the backend, MySQL as the database and Handlebars "
            "for dynamic view rendering. The project follows good code "
            "organization and separation-of-concerns practices inspired by "
            "Clean Architecture and CQRS."
        ),
        "image": "/assets/img/Proyectos/inventario.png",
        "github": "https://github.com/waflex/InventoryManagement",
        "demo": None,
        "sort_order": 0,
        "technologies": [
            {"name": "ExpressJS", "icon": "devicon-express-original", "color": "text-gray-400"},
            {"name": "MySQL", "icon": "devicon-mysql-plain", "color": "text-blue-500"},
            {"name": "Handlebars", "icon": "devicon-handlebars-plain", "color": "text-orange-700"},
        ],
    },
    {
        "title": "FichaVet",
        "description": "Veterinary management system for clinical records and patient tracking.",
        "image": "/assets/img/Proyectos/Ficha-Vet.png",
        "github": "https://github.com/waflex/Ficha-Vet",
        "demo": None,
        "sort_order": 1,
        "technologies": [
            {"name": "React", "icon": "devicon-react-original", "color": "text-cyan-400"},
            {"name": "ExpressJS", "icon": "devicon-express-original", "color": "text-gray-400"},
            {"name": "MongoDB", "icon": "devicon-mongodb-plain", "color": "text-green-500"},
            {"name": "Tailwind", "icon": "devicon-tailwindcss-plain", "color": "text-cyan-400"},
        ],
    },
    {
        "title": "Realweb",
        "description": (
            'Website developed for "Real, Sabor y Cocina", a restaurant located '
            "downtown La Serena, Chile."
        ),
        "image": "/assets/img/Proyectos/realweb.png",
        "github": "https://github.com/waflex/Realweb",
        "demo": "https://restaurante-real-dev.netlify.app",
        "sort_order": 2,
        "technologies": [
            {"name": "HTML", "icon": "devicon-html5-plain", "color": "text-orange-600"},
            {"name": "CSS", "icon": "devicon-css3-plain", "color": "text-blue-500"},
            {"name": "JavaScript", "icon": "devicon-javascript-plain", "color": "text-yellow-400"},
        ],
    },
    {
        "title": "Server Admin",
        "description": "System administration tool for Linux VPS servers.",
        "image": None,
        "github": "",
        "demo": None,
        "sort_order": 3,
        "technologies": [
            {"name": "React", "icon": "devicon-react-original", "color": "text-cyan-400"},
            {"name": "NestJS", "icon": "devicon-nestjs-plain", "color": "text-red-500"},
            {"name": "Bash", "icon": "devicon-bash-plain", "color": "text-gray-400"},
            {"name": "Linux", "icon": "devicon-linux-plain", "color": "text-black"},
        ],
    },
    {
        "title": "Grading Rubric",
        "description": "Web application for teachers who use assessment rubrics.",
        "image": "/assets/img/Proyectos/Rubrica-Notas.png",
        "github": "https://github.com/waflex/rubrica-nota",
        "demo": "https://rubrica-nota.vercel.app",
        "sort_order": 4,
        "technologies": [
            {"name": "React", "icon": "devicon-react-original", "color": "text-cyan-400"},
            {"name": "Firebase", "icon": "devicon-firebase-plain", "color": "text-yellow-500"},
            {"name": "Tailwind", "icon": "devicon-tailwindcss-plain", "color": "text-cyan-400"},
            {"name": "Vite", "icon": "devicon-vitejs-plain", "color": "text-purple-500"},
        ],
    },
    {
        "title": "El Tablero",
        "description": "AI-powered D&D 5e encounter generator.",
        "image": None,
        "github": "https://github.com/waflex/el-tablero",
        "demo": "",
        "sort_order": 5,
        "technologies": [
            {"name": "React", "icon": "devicon-react-original", "color": "text-cyan-400"},
            {"name": "Vite", "icon": "devicon-vitejs-plain", "color": "text-purple-500"},
            {"name": "Tailwind", "icon": "devicon-tailwindcss-plain", "color": "text-cyan-400"},
            {"name": "Gemini AI", "icon": "devicon-google-plain", "color": "text-blue-400"},
            {"name": "OpenRouter", "icon": "fas fa-robot", "color": "text-green-400"},
        ],
    },
    {
        "title": "Discord Bot",
        "description": (
            "Discord bot built for user management and server features, fully "
            "inspired by a Dungeons & Dragons theme."
        ),
        "image": "/assets/img/Proyectos/Bot_Discord.png",
        "github": "https://github.com/waflex/BardoPromedio_Bot",
        "demo": "https://discord.com/oauth2/authorize?client_id=857348571246624798",
        "sort_order": 6,
        "technologies": [
            {"name": "JavaScript", "icon": "devicon-javascript-plain", "color": "text-yellow-400"},
        ],
    },
]

WORK_EN = [{'title': 'IT Support Technician',
  'company': 'Instituto Profesional de Chile (IPCHILE) — La Serena Campus',
  'period': 'August 2026 - Present',
  'description': 'Technical support for students, teaching and administrative staff, equipment maintenance '
                 'and continuity of campus IT services.',
  'technologies': [{'name': 'Windows', 'icon': 'fab fa-windows', 'color': 'text-blue-400'},
                   {'name': 'Microsoft 365', 'icon': 'fab fa-microsoft', 'color': 'text-orange-400'},
                   {'name': 'AD DS', 'icon': 'fas fa-sitemap', 'color': 'text-green-400'},
                   {'name': 'Networking', 'icon': 'fas fa-network-wired', 'color': 'text-cyan-400'}],
  'achievements': ['Diagnose and resolve hardware, software, printer and peripheral issues.',
                   'Prepare computer labs for academic activities.',
                   'Manage and track support tickets; assist with Microsoft 365 access issues, escalating '
                   'when appropriate.',
                   'Provide technical support for institutional event audio systems.'],
  'sort_order': 0,
  'active': True},
 {'title': 'Freelance Full Stack Developer',
  'company': 'Independent Projects',
  'period': '2019 - Present',
  'description': 'Web application and management system development for various clients.',
  'technologies': [{'name': 'React', 'icon': 'devicon-react-original', 'color': 'text-cyan-400'},
                   {'name': 'MongoDB', 'icon': 'devicon-mongodb-plain', 'color': 'text-green-500'},
                   {'name': 'Node.js', 'icon': 'devicon-nodejs-plain', 'color': 'text-green-500'},
                   {'name': 'Express.js', 'icon': 'devicon-express-original', 'color': 'text-gray-400'},
                   {'name': 'handlebars', 'icon': 'devicon-handlebars-plain', 'color': 'text-orange-700'}],
  'achievements': ['Developed web applications for government and education sectors',
                   'Implemented tailored solutions for small businesses',
                   'Optimized processes through automation'],
  'sort_order': 1,
  'active': True},
 {'title': 'Web Administrator / Moodle Specialist',
  'company': 'Preuniversitario Impulso Educa',
  'period': 'March - July 2025',
  'description': 'Set up and configured the Moodle educational platform from scratch.',
  'technologies': [{'name': 'Moodle', 'icon': 'fab fa-leanpub', 'color': 'text-orange-500'},
                   {'name': 'PHP', 'icon': 'devicon-php-plain', 'color': 'text-purple-400'},
                   {'name': 'MySQL', 'icon': 'devicon-mysql-plain', 'color': 'text-blue-500'}],
  'sort_order': 2,
  'active': True,
  'achievements': ["Developed custom PHP modules that extended Moodle's native features",
                   'Trained staff on the platform, achieving full adoption without external support',
                   'Advised the leadership team on technology strategy and digital process improvements']},
 {'title': 'IT Manager',
  'company': 'Instituto Profesional Valle Central, La Serena Campus',
  'period': '2019 - November 2024',
  'description': 'Responsible for campus IT infrastructure, networking, inventory and operational continuity '
                 'at the La Serena campus.',
  'technologies': [{'name': 'JavaScript', 'icon': 'devicon-javascript-plain', 'color': 'text-yellow-400'},
                   {'name': 'PHP', 'icon': 'devicon-php-plain', 'color': 'text-purple-400'},
                   {'name': 'MySQL', 'icon': 'devicon-mysql-plain', 'color': 'text-blue-500'},
                   {'name': 'azure', 'icon': 'devicon-azure-plain', 'color': 'text-blue-500'},
                   {'name': 'linux', 'icon': 'devicon-linux-plain', 'color': 'text-black'},
                   {'name': 'moodle', 'icon': 'fab fa-leanpub', 'color': 'text-orange-500'},
                   {'name': 'git', 'icon': 'devicon-git-plain', 'color': 'text-red-500'},
                   {'name': 'cisco', 'icon': 'devicon-cisco-plain', 'color': 'text-black'}],
  'achievements': ['Implemented an inventory system that improved resource management by 30%',
                   'Developed web applications to streamline administrative processes',
                   'Managed network infrastructure and servers',
                   'Coordinated structured cabling renewal and maintained continuity during internet outages '
                   'with backup connectivity and VPN assistance.'],
  'sort_order': 3,
  'active': True}]

TEACHING_EN = [{'title': 'Lecturer',
  'company': 'Professional Institutes',
  'period': '2023 - July 2026',
  'description': 'Higher education teaching in computing, programming and information and communication '
                 'technologies (ICT).',
  'technologies': [{'name': 'React', 'icon': 'devicon-react-original', 'color': 'text-cyan-400'},
                   {'name': 'Node.js', 'icon': 'devicon-nodejs-plain', 'color': 'text-green-500'},
                   {'name': 'php', 'icon': 'devicon-php-plain', 'color': 'text-purple-400'},
                   {'name': 'MySQL', 'icon': 'devicon-mysql-plain', 'color': 'text-blue-500'}],
  'activities': ['IPCHILE (March 2025 – July 2026): computing and ICT teaching.',
                 'AIEP (March 2025 – May 2026): Internet Applications, Systems Analysis and Online Tools '
                 'workshops.',
                 'IP Valle Central (2023–2025): ICT for Veterinary and Nursing programs.',
                 'Designed teaching materials, guides and assessments; supported student projects.'],
  'sort_order': 0,
  'active': True}]


async def exists(session, model) -> bool:
    row = (
        await session.execute(select(model.id).where(model.lang == "en").limit(1))
    ).first()
    return row is not None


async def seed_en(session) -> None:
    now = datetime.now(timezone.utc)

    if await exists(session, Project):
        print("  EN: proyectos ya existen, saltando")
    else:
        for data in PROJECTS_EN:
            session.add(
                Project(
                    id=uuid4(),
                    lang="en",
                    title=data["title"],
                    description=data["description"],
                    image=data["image"],
                    github=data["github"],
                    demo=data["demo"],
                    technologies=data["technologies"],
                    sort_order=data["sort_order"],
                    active=True,
                    created_at=now,
                    updated_at=now,
                )
            )
        await session.commit()
        print(f"  EN: {len(PROJECTS_EN)} proyectos insertados")

    if await exists(session, WorkHistory):
        print("  EN: experiencia ya existe, saltando")
    else:
        for data in WORK_EN:
            session.add(
                WorkHistory(
                    id=uuid4(),
                    lang="en",
                    title=data["title"],
                    company=data["company"],
                    period=data["period"],
                    description=data["description"],
                    technologies=data["technologies"],
                    achievements=data["achievements"],
                    sort_order=data["sort_order"],
                    active=True,
                    created_at=now,
                    updated_at=now,
                )
            )
        await session.commit()
        print(f"  EN: {len(WORK_EN)} experiencias insertadas")

    if await exists(session, TeachingHistory):
        print("  EN: docencia ya existe, saltando")
    else:
        for data in TEACHING_EN:
            session.add(
                TeachingHistory(
                    id=uuid4(),
                    lang="en",
                    title=data["title"],
                    company=data["company"],
                    period=data["period"],
                    description=data["description"],
                    technologies=data["technologies"],
                    activities=data["activities"],
                    sort_order=data["sort_order"],
                    active=True,
                    created_at=now,
                    updated_at=now,
                )
            )
        await session.commit()
        print(f"  EN: {len(TEACHING_EN)} docencias insertadas")


async def run() -> None:
    async with engine.begin() as conn:
        from app.models import Testimonial  # noqa: F401

        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        await seed_en(session)


if __name__ == "__main__":
    import asyncio

    asyncio.run(run())
    print("Seed EN completado")
