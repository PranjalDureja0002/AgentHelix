# Context Helix — Local Setup & Ops Runbook

Everything needed to run, reset, and seed the platform locally.
Commands are **Windows PowerShell** (run each in its own terminal). Repo root is assumed to be:

```
C:\Users\durej\Downloads\SemanticPlatform
```

| Service | Port | URL |
|---|---|---|
| Frontend (main app) | 5173 | http://localhost:5173 |
| Backend API | 8000 | http://localhost:8000 · http://localhost:8000/docs |
| HR Copilot (external agent) | 5174 | http://localhost:5174 |

> The Python virtualenv lives at `.\.venv` (repo root). Sign in to the app with **admin / 12345**.

---

## 1 · Start the services

Open **three** terminals, one per service.

**Terminal 1 — Backend (:8000)**
```powershell
cd C:\Users\durej\Downloads\SemanticPlatform
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8000 --host 127.0.0.1
```

**Terminal 2 — HR Copilot (:5174)**
```powershell
cd C:\Users\durej\Downloads\SemanticPlatform
.\.venv\Scripts\python.exe -m uvicorn server:app --app-dir copilot --port 5174 --host 127.0.0.1
```

**Terminal 3 — Frontend (:5173)**
```powershell
cd C:\Users\durej\Downloads\SemanticPlatform\frontend
npm install    # first time only
npm run dev
```

**Verify everything is up:**
```powershell
curl.exe -s -o NUL -w "backend  %{http_code}`n" http://localhost:8000/health
curl.exe -s -o NUL -w "frontend %{http_code}`n" http://localhost:5173
curl.exe -s -o NUL -w "copilot  %{http_code}`n" http://localhost:5174
```
All three should print `200`.

**Notes**
- The **backend runs without `--reload`** — after editing backend code, stop it (Ctrl+C) and start it again.
- The **frontend hot-reloads** automatically on save.

### Stop the services
`Ctrl+C` in each terminal, or kill by port:
```powershell
foreach ($p in 8000,5173,5174) {
  Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1 -ExpandProperty OwningProcess |
    ForEach-Object { Stop-Process -Id $_ -Force }
}
```

---

## 2 · Reset / delete the lake (fresh start)

Clears **all platform state** — Context Lakes, concepts, products, the Decision Ledger, CDC state, and data-source connections — so you can rebuild everything live.
The **Neon source database is NOT touched.** On restart the app recreates one empty workspace (**Enterprise Finance Operations**) plus the six personas.

> The platform's own data lives in a local SQLite file at `data\platform.db`. Auto-seed is **OFF**, so the wipe sticks — restarting will **not** recreate a demo lake.

**Step 1 — stop the backend** (it holds `platform.db` open):
```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object -First 1 -ExpandProperty OwningProcess |
  ForEach-Object { Stop-Process -Id $_ -Force }
```

**Step 2 — wipe platform state** (keeps `data\sample_docs`, your demo source files):
```powershell
cd C:\Users\durej\Downloads\SemanticPlatform
Remove-Item -Force            .\data\platform.db            -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force   .\data\bundles\*              -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force   .\data\contextops_uploads\*   -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force   .\data\uploads\*              -ErrorAction SilentlyContinue
```

**Step 3 — restart the backend** (recreates the empty workspace + personas):
```powershell
cd C:\Users\durej\Downloads\SemanticPlatform
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8000 --host 127.0.0.1
```

**Verify it's blank:**
```powershell
curl.exe -s -H "X-User-Email: admin@cortex.local" http://localhost:8000/workspaces
# → one workspace: "Enterprise Finance Operations"
curl.exe -s -H "X-User-Email: admin@cortex.local" http://localhost:8000/bundles
# → []
```

---

## 3 · Seed the Neon Postgres source (31 tables + data)

Loads `sample_data\context_db.sql` — **31 tables, ~7,297 rows** — into an **empty** Neon `context_db`. Do this once after creating (or emptying) the database. No `psql` required; it uses the bundled `psycopg`.

**Step 1 — have an empty `context_db`** in Neon and copy its connection string. It looks like:
```
postgresql://<user>:<password>@<host>-pooler.<region>.aws.neon.tech/context_db?sslmode=require&channel_binding=require
```

**Step 2 — run the seed script** (from the repo root):
```powershell
cd C:\Users\durej\Downloads\SemanticPlatform
$env:NEON_DSN = "postgresql://<user>:<password>@<host>/context_db?sslmode=require&channel_binding=require"
.\.venv\Scripts\python.exe scripts\seed_neon.py
```
Expected output:
```
Loading context_db.sql (…bytes) …
Done. Tables created: 31 · total rows: 7,297
```

**Verify (optional):**
```powershell
.\.venv\Scripts\python.exe -c "import os,psycopg; c=psycopg.connect(os.environ['NEON_DSN']); print(c.execute(\"select count(*) from information_schema.tables where table_schema='public'\").fetchone())"
# → (31,)
```

**Then connect it in the app:** Context Connect → PostgreSQL → paste the same connection string → it detects the 31 tables.

**Notes**
- The script **aborts if the database already has tables** (won't clobber). To reseed, drop the tables first — easiest is to **drop & recreate `context_db` in the Neon console**, then rerun the script.
- Keep the connection string out of source control; rotate the Neon role password after demos.

---

## Quick reference

| Task | Command (from repo root) |
|---|---|
| Start backend | `.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8000 --host 127.0.0.1` |
| Start copilot | `.\.venv\Scripts\python.exe -m uvicorn server:app --app-dir copilot --port 5174 --host 127.0.0.1` |
| Start frontend | `cd frontend; npm run dev` |
| Kill a port (e.g. 8000) | `Get-NetTCPConnection -LocalPort 8000 -State Listen \| Select -First 1 -Exp OwningProcess \| % { Stop-Process -Id $_ -Force }` |
| Wipe the lake | stop backend → delete `data\platform.db` (+ `bundles`, `uploads`) → restart backend |
| Seed Neon (31 tables) | `$env:NEON_DSN="…"; .\.venv\Scripts\python.exe scripts\seed_neon.py` |

**Typical fresh-demo sequence:** seed Neon (§3, once) → start services (§1) → sign in → Connect → Composer → publish/share → Copilot. To redo: wipe the lake (§2) and rebuild.
