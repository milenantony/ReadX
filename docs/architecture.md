# ReadX architecture

See the [architecture diagrams](diagrams.md) for the system overview, data relationships, and deployment topology.

## Current application

The React frontend sends requests to FastAPI over a REST API. In development, Vite proxies requests under `/api` to the backend. FastAPI validates requests with Pydantic and uses SQLAlchemy with psycopg to access PostgreSQL. Alembic owns schema migrations.

On the current machine, the Windows Python `.venv` runs FastAPI. Ubuntu WSL runs Vite and PostgreSQL. PostgreSQL is reachable from Windows at `127.0.0.1:55432`. The ignored root `.env` provides `DATABASE_URL`. See the [setup guide](../README.md) for startup commands.

### Authentication

Registration stores an Argon2 password hash in `users`. Sign-in issues an HTTP-only, SameSite Strict session cookie and stores a hash of its token with an expiry in `login_sessions`. The protected account endpoint checks that session. Sign-out revokes the database session and clears the cookie.

## News aggregation

A separate APScheduler process runs the same importer as the manual command. It stores publication metadata from RSS and Atom feeds in PostgreSQL. The browser reads articles over the public news API and shows the publisher and original article link.

## MVP architecture

ReadX will continue with one modular FastAPI application. Backend modules will cover accounts, news, technologies, bookmarks, AI, and trends as those features are implemented.

1. **Ingestion.** A manual import command and scheduled jobs fetch configured RSS feeds, validate and normalize entries, and write article metadata to PostgreSQL. Article records link back to the publisher.
2. **Deduplication.** Store a unique canonical URL and design imports to be safe to rerun. Index publisher and publication time for feed queries.
3. **Personalization.** Classify articles by topic and technology using title aliases and feed context. Match them against tags the reader follows, then rank results by matching tag count and publication time.
4. **AI processing.** Process new articles through a Gemini integration and store results for reuse. Record failures so individual articles can be retried.
5. **Trends.** Store daily coverage snapshots and use article counts, source diversity, and changes over time to calculate news attention metrics.

| Database tables | Purpose | Status |
| --- | --- | --- |
| `users`, `login_sessions` | Accounts and revocable sessions | Implemented |
| `news_sources`, `articles` | Feed configuration, article metadata, and links | Implemented |
| `tags`, `article_tags`, `user_tags` | Topic and technology catalog, per-article tags, and account preferences | Implemented |
| `article_enrichments` | Cached publisher highlights and optional Gemini enrichment | Implemented |
| `trend_snapshots` | Historical topic and technology coverage | Implemented |
| `bookmarks` | Articles saved by users | Implemented |

For public deployment, configure a PostgreSQL database reachable by the deployed backend and apply the same Alembic migrations. Keep runtime credentials in the deployment environment and enable secure cookies over HTTPS.
