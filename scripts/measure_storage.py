"""Measure sample media and PostgreSQL row sizes for capacity estimates."""
import json
import os
import platform
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend import config, database

with database.connect() as conn:
    rows=conn.execute("SELECT count(*) AS count, avg(pg_column_size(b)) AS avg_bytes FROM boxes b").fetchone()
    relation=conn.execute("SELECT pg_total_relation_size('boxes') AS bytes").fetchone()["bytes"]
ident="00000000-0000-0000-0000-000000000001"
frames=list((config.DATA/ident/"frames").glob("*.jpg"))
report={"computer":platform.platform(),"processor":platform.processor(),
        "cfr_source_bytes":(config.SAMPLES/"cfr.mp4").stat().st_size,
        "cfr_frames":len(frames),"cfr_cache_bytes":sum(p.stat().st_size for p in frames),
        "box_rows":rows["count"],"mean_pg_column_size_bytes":float(rows["avg_bytes"] or 0),
        "boxes_total_relation_bytes":relation,
        "note":"Small sample. Relation size includes page and index allocation."}
print(json.dumps(report,indent=2))

