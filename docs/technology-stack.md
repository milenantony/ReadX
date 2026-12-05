# ReadX technology stack

## In use

| Area | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python in a project-local `.venv`, FastAPI, Uvicorn, and Pydantic |
| Database | PostgreSQL, SQLAlchemy, psycopg, and Alembic |
| Authentication | Argon2 password hashing via pwdlib, PostgreSQL-backed sessions, and HTTP-only cookies |
| Testing | pytest for the API and Playwright for the browser flow |
| News aggregation | feedparser for RSS and Atom, HTTPX for requests, and APScheduler for periodic imports |
| Discovery | Rule-based topic and technology tagging, with PostgreSQL-backed feed ranking |
| Intelligence | Optional Gemini REST integration, local publisher highlights, PostgreSQL daily coverage snapshots, and React coverage charts |
| Source control | Local Git repository |
| Local runtime | Windows PowerShell and Ubuntu WSL |

## Planned

| Area | Technology or approach | Timing |
| --- | --- | --- |
| Frontend unit tests | Vitest as frontend behavior grows | Candidate |
| Public hosting | Vercel for the frontend, Render for the API, and managed PostgreSQL such as Supabase | Candidates for Phase 7 |

The project follows a free-first development strategy. Hosting providers and operating costs will be decided when public deployment is in scope.
