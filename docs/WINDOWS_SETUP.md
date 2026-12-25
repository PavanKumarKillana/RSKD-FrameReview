# Windows setup

## Docker Desktop

Install Docker Desktop and ensure its Linux container engine is running. In PowerShell, open the independent project folder.

```powershell
Set-Location 'C:\Users\killa\Documents\Codex\2026-12-20\i-am-in\RSKD-FrameReview'
docker version
docker compose version
docker compose up --build
```

Open http://localhost:8080. The first run takes longer while images build and sample frames decode. Check service status with `docker compose ps` and logs with `docker compose logs api`.

Stop with Ctrl+C. Run `docker compose down` to remove containers while keeping the database and media volumes. Removing volumes erases stored annotations and uploads.

## Local development

Install Python 3.12, Node.js 22, FFmpeg with ffprobe, and PostgreSQL. Create a disposable database and set DATABASE_URL to its connection URL. Set MEDIA_DIR to an absolute writable directory. The sample and migration paths default to this repository.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
$env:DATABASE_URL = 'postgresql://USER:PASSWORD@localhost:5432/DBNAME'
$env:MEDIA_DIR = Join-Path (Get-Location) '.local-test/media'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8000
```

In a second PowerShell window, from the repository root

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open the URL printed by Vite. Its development proxy forwards API requests to port 8000. Set VITE_API_TARGET before starting Vite if the API uses another address.

