# ReadX

ReadX supports a public technology news feed, search, a topic and technology catalog, personalized results, article highlights, bookmarks, and a coverage dashboard. The frontend uses a responsive layout and a neutral palette.

See the [project documentation](docs/README.md) for the full roadmap, architecture, and technology stack.
See the [news ingestion runbook](docs/news-ingestion.md) to import news or start the scheduler.
See the [intelligence runbook](docs/intelligence.md) for Gemini configuration and trend scoring.
See the [deployment runbook](docs/deployment.md) for HTTPS staging, backups, and public launch.

## Local setup on Windows

Use Python 3.11 or newer, Node.js 22.12 or newer, and PostgreSQL. Run these commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
Copy-Item .env.example .env
```

Skip the copy if `.env` already exists. Create a PostgreSQL database and set `DATABASE_URL` in `.env` to its connection URL. Use the `postgresql+psycopg://` scheme and URL-encode reserved characters in the password. If using HTTPS, set `COOKIE_SECURE=true`.

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Start the frontend in a second terminal.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [ReadX](http://127.0.0.1:5173). The Vite server proxies `/api` to the backend. [FastAPI docs](http://127.0.0.1:8000/docs) are available while Uvicorn is running on its default local address.

## Local WSL setup on this machine

The dedicated WSL PostgreSQL instance listens on port 55432. The local `.env` points to its development database. Restart the instance from Ubuntu if it is stopped.

```bash
dir="$HOME/.local/share/readx-postgres"
/usr/lib/postgresql/18/bin/pg_ctl -D "$dir/data" -l "$dir/server.log" -o "-p 55432 -h 127.0.0.1 -k $dir" -w start
```

Run the backend using the Windows `.venv`. When running Vite inside WSL with NAT networking, bind Uvicorn to the Windows WSL adapter so Vite can reach it.

```powershell
$readxWslIp = (Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object InterfaceAlias -like '*WSL*' |
  Select-Object -First 1).IPAddress
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host $readxWslIp --port 8000 --reload
```

From the repository root in Ubuntu, use Linux Node and set Vite's proxy target to the Windows host. On this machine the Linux Node binary was installed under the ignored `.readx-local` directory.

```bash
export PATH="$PWD/.readx-local/node_modules/node-linux-x64/bin:$PATH"
export READX_API_TARGET="http://$(ip route show default | cut -d ' ' -f 3):8000"
export CHOKIDAR_USEPOLLING=true
cd frontend
node node_modules/vite/bin/vite.js
```

To reinstall dependencies or build with that local Node binary, run the Windows npm CLI using Linux Node in WSL. These commands use this machine’s npm installation path.

```bash
npm_cli='/mnt/d/Node.js V22/node_modules/npm/bin/npm-cli.js'
node "$npm_cli" ci
node "$npm_cli" run build
```

## Verification

Use a separate PostgreSQL database for the tests. The tests create accounts. Set `DATABASE_URL` in the PowerShell process to the test database URL and apply migrations before running the backend tests.

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q
Pop-Location
```

For the browser test, start Uvicorn with the same test database URL, then start Vite. From the frontend directory, run `npx playwright install chromium` followed by `npm run test:e2e`. To use an existing Windows Edge installation with the WSL frontend, run these commands in Windows PowerShell from the frontend directory.

```powershell
$env:PLAYWRIGHT_CHANNEL = 'msedge'
node node_modules/@playwright/test/cli.js test
```
