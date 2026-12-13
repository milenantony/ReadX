# ReadX local development

For standard Windows startup, see the [main README](../README.md). For local HTTPS, set `COOKIE_SECURE=true`.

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

## Publish reviewed briefs

From the repository root in PowerShell:

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m app.news_jobs --publish-briefs editorial/company-briefs.json
Pop-Location
```

Use the provided JSON as a template for original text, a primary source URL, and optional references. Re-running the command updates existing ReadX briefs at the same canonical URL while preserving bookmarks.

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
