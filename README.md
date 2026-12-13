# ReadX

ReadX is a tech news reader for developers and computer science students. You can read source-backed news briefs, explore popular GitHub projects and engineering blogs, follow topics, and save articles for later. AI summaries are available for eligible articles when Gemini is configured.

## Features

- Read tech news and source-backed company briefs.
- Search and filter articles by topic, technology, or publisher.
- Explore popular GitHub projects and engineering blogs.
- Follow topics for a personalized feed and bookmark articles.
- See which technologies are getting more news coverage.
- Open AI summaries on eligible articles when Gemini is configured.

## Run locally on Windows

You’ll need Python 3.11+, Node.js 22.12+, and a running PostgreSQL server. Open PowerShell in the project folder.

**1. Set up the backend**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Create a PostgreSQL database named `readx` and set `DATABASE_URL` in `.env` to match your database username, password, and port. Keep the `postgresql+psycopg://` prefix from [the example](.env.example). URL-encode any reserved characters in the password. If you already have a working database and `.env`, reuse them.

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

**2. Start the frontend** in a second PowerShell window, from the project folder.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [ReadX](http://127.0.0.1:5173). If the database is new, follow the [news import guide](docs/news-ingestion.md) to populate the feed.

## How it works

```mermaid
flowchart LR
    Frontend["React frontend"] <-->|API requests and responses| Backend["FastAPI backend"]
    Backend <-->|Reads and writes| Database[("PostgreSQL database")]
    Feeds["Publisher news feeds"] -->|RSS and Atom articles| Jobs["News import job"]
    Jobs -->|Saves articles| Database
```

- **Frontend (`frontend/`)** is the React website. Vite runs it locally on port 5173 and forwards API requests to the backend.
- **Backend (`backend/`)** is the FastAPI server on port 8000. It handles news, search, sign-in, bookmarks, and discovery. It fetches project and blog listings from GitHub and DEV.
- **Database** is PostgreSQL. It stores articles, accounts, preferences, bookmarks, and saved summaries.
- **Background jobs** import publisher feeds and update coverage trends. With Gemini configured, ReadX can generate and save summaries for eligible articles.

[More project docs](docs/README.md) · [WSL, tests, and publishing briefs](docs/local-development.md) · [Gemini setup](docs/intelligence.md) · [Deployment](docs/deployment.md)
