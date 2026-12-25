import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("MEDIA_DIR", "/data"))
SAMPLES = Path(os.environ.get("SAMPLES_DIR", str(ROOT / "samples")))
MIGRATIONS = Path(os.environ.get("MIGRATIONS_DIR", str(ROOT / "database")))
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://review:review@db:5432/review")

