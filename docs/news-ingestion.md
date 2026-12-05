# ReadX news ingestion

The catalog uses 20 publisher feeds. ReadX stores article titles, publisher attribution, original links, canonical URLs for deduplication, and publication timestamps when provided. The news page is available without signing in. Signed-in readers can follow topics and technologies in **For you**.

See the [source catalog](../backend/app/news_ingest.py) for the exact RSS and Atom endpoints and source slugs.

## Install and run

From the project root in PowerShell, using the existing `.env` and PostgreSQL instance:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
cd backend
..\.venv\Scripts\python.exe -m app.news_jobs --source github
```

Omit `--source github` for a one-time import from every enabled publisher. Start the scheduler in its own terminal from `backend`.

```powershell
..\.venv\Scripts\python.exe -m app.news_jobs --schedule
```

The scheduler imports once at startup and every 60 minutes after that. Use `--interval-minutes` to change the cadence. PostgreSQL prevents overlapping imports from the manual command and scheduler. Sources that time out or return a server error get one immediate retry. Other failed requests are retried on the next scheduled run.

## Use and verify

Open [ReadX](http://127.0.0.1:5173/) after starting the backend and frontend. The **Technology news** section supports topic, technology, and publisher filters, newest or oldest ordering, and pagination. Headlines open a dedicated article page with a publisher reference at the bottom. The page displays text included in the feed for supported publishers, currently TechCrunch and Kubernetes. Running the importer again fills in text for matching existing articles still available in those feeds.

- `GET /api/sources` lists enabled publishers.
- `GET /api/articles?source=github&q=release&sort=newest&page=1&page_size=20` returns matching items, the current page, and `has_next`. Search matches each word against the title, publisher, or tags. Omit `source` to browse all publishers.
- Running the same import again reports zero new articles when the feed is unchanged. The database enforces uniqueness on canonical URLs.
- A failed source is logged by slug. Check its URL and rerun that source with `--source`. The latest successful import time is stored on each news source.
- Use a separate PostgreSQL test database for pytest. To run the live browser news test, point the API at a database populated by the scheduler, set `READX_TEST_LIVE_NEWS=1`, and run the Playwright test in `frontend/tests/news.spec.ts`.

## Tag existing articles and add LinkedIn links

Run these commands from `backend` after applying migrations.

```powershell
..\.venv\Scripts\python.exe -m app.news_jobs --backfill-tags
..\.venv\Scripts\python.exe -m app.news_jobs --add-linkedin <public-post-url> --author 'Author name' --title 'Title or short description'
```

New feed articles are tagged when imported. Run the backfill again after changing rules to refresh tags for existing articles. LinkedIn links are added manually with attribution and displayed under **Professional community**. Automatic imports poll RSS/Atom sources only.
