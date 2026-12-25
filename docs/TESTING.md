# Testing

## Python and PostgreSQL

Install the development requirements in the project virtual environment. Tests need FFmpeg and ffprobe on PATH. Media-only tests run without PostgreSQL. Integration tests require TEST_DATABASE_URL pointing to a disposable PostgreSQL database. They create and remove a uniquely named test schema and use a temporary media directory.

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
$env:TEST_DATABASE_URL = 'postgresql://USER:PASSWORD@localhost:5432/TESTDB'
.\.venv\Scripts\python.exe -m pytest -q
```

The suite covers presentation gaps, invalid media, migrations, uploads, persistence after application restart, multiple boxes, edits, deletion, version conflicts, validation, COCO coordinates and 20 random frame comparisons per clip.

## Frontend

```powershell
Set-Location frontend
npm ci
npm run build
Set-Location ..
node --test tests/geometry.test.mjs
```

The geometry tests cover drawing direction, clamping, resizing and viewport independence. To run browser tests against the running app, use the following from the frontend directory.

```powershell
$env:REVIEW_WEB_URL = 'http://localhost:8080'
npx playwright install chromium
npx playwright test
```

To use an installed Chrome, set USE_CHROME to 1 before running Playwright. Browser tests create and remove an annotation on the VFR demo. Run them against a test workspace.

## Accuracy report

With the app running and FFmpeg on PATH

```powershell
.\.venv\Scripts\python.exe scripts/measure_accuracy.py --api http://localhost:8080/api
```

The script requests 20 deterministic random frames per clip and compares the returned JPEG with independent FFmpeg selection. Exact hashes require matching FFmpeg builds. A mismatch is reported as unmatched unless it matches an adjacent frame. The script writes every check to docs/accuracy.json and exits unsuccessfully for any miss.

## Recorded verification

The Windows development run used PostgreSQL 16, Chrome and local FFmpeg. Nine pytest cases, four Node geometry tests and two Playwright tests passed. The API frame comparison matched 20 of 20 requests for each clip. The frontend production build passed. Docker Compose was unavailable and remains unverified.

