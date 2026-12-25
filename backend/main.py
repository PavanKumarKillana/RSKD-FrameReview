"""HTTP interface for frame-indexed video review."""
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from . import config, database, service
from .models import BoxInput


@asynccontextmanager
async def lifespan(app):
    config.DATA.mkdir(parents=True, exist_ok=True)
    database.migrate()
    service.seed()
    yield


app = FastAPI(title="FrameReview", version="1.0.0", lifespan=lifespan)


def get_video(conn, ident):
    row = conn.execute("SELECT * FROM videos WHERE id=%s", (ident,)).fetchone()
    if row is None:
        raise HTTPException(404, "Video not found.")
    return row


def public(row):
    return {k: row[k] for k in ("id", "name", "width", "height", "timestamps", "pts", "time_base")} | {
        "frame_count": len(row["pts"])}


def validate_frame(conn, ident, box):
    row = get_video(conn, ident)
    if box.frame >= len(row["pts"]):
        raise HTTPException(400, "Frame is outside this video.")


@app.get("/health")
def health():
    with database.connect() as conn:
        conn.execute("SELECT 1")
    return {"status": "ready"}


@app.get("/videos")
def videos():
    with database.connect() as conn:
        return [public(r) for r in conn.execute("SELECT * FROM videos ORDER BY created_at,id")]


@app.post("/videos", status_code=201)
def upload(file: UploadFile = File(...)):
    content = file.file.read(50 * 1024 * 1024 + 1)
    if not content or len(content) > 50 * 1024 * 1024:
        raise HTTPException(400, "Choose a nonempty video under 50 MB.")
    try:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input"
            path.write_bytes(content)
            ident = service.ingest(path, Path(file.filename or "Uploaded video").name[:120])
        with database.connect() as conn:
            return public(get_video(conn, ident))
    except (ValueError, KeyError, IndexError, subprocess.SubprocessError, OSError) as exc:
        raise HTTPException(400, "Could not decode video. Use a supported clip under 50 MB and 3,600 frames.") from exc


@app.get("/videos/{ident}/frames/{frame}")
def frame_image(ident: UUID, frame: int):
    with database.connect() as conn:
        row = get_video(conn, ident)
        if not 0 <= frame < len(row["pts"]):
            raise HTTPException(404, "Frame outside video.")
    return FileResponse(config.DATA / str(ident) / "frames" / f"{frame:06d}.jpg", media_type="image/jpeg",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/videos/{ident}/boxes")
def boxes(ident: UUID, frame: int | None = Query(default=None, ge=0)):
    with database.connect() as conn:
        get_video(conn, ident)
        return conn.execute("""SELECT * FROM boxes WHERE video_id=%s AND (%s::int IS NULL OR frame=%s)
                            ORDER BY frame,id""", (ident, frame, frame)).fetchall()


@app.get("/videos/{ident}/box-frames")
def box_frames(ident: UUID):
    with database.connect() as conn:
        get_video(conn, ident)
        return [r["frame"] for r in conn.execute(
            "SELECT DISTINCT frame FROM boxes WHERE video_id=%s ORDER BY frame", (ident,))]


@app.post("/videos/{ident}/boxes", status_code=201)
def add_box(ident: UUID, box: BoxInput):
    from uuid import uuid4
    with database.connect() as conn:
        validate_frame(conn, ident, box)
        return conn.execute("""INSERT INTO boxes(id,video_id,frame,label,x,y,w,h)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (uuid4(), ident, box.frame, box.label.strip(), box.x, box.y, box.w, box.h)).fetchone()


@app.patch("/videos/{ident}/boxes/{box_id}")
def update_box(ident: UUID, box_id: UUID, box: BoxInput):
    with database.connect() as conn:
        validate_frame(conn, ident, box)
        result = conn.execute("""UPDATE boxes SET frame=%s,label=%s,x=%s,y=%s,w=%s,h=%s,version=version+1
            WHERE id=%s AND video_id=%s AND version=%s RETURNING *""",
            (box.frame, box.label.strip(), box.x, box.y, box.w, box.h, box_id, ident, box.version)).fetchone()
        if result is None:
            raise HTTPException(409, "Box changed or was deleted. Reload before editing.")
        return result


@app.delete("/videos/{ident}/boxes/{box_id}")
def delete_box(ident: UUID, box_id: UUID, version: int = Query(ge=1)):
    with database.connect() as conn:
        result = conn.execute("DELETE FROM boxes WHERE id=%s AND video_id=%s AND version=%s RETURNING id",
                              (box_id, ident, version)).fetchone()
        if result is None:
            raise HTTPException(409, "Box changed or was deleted. Reload before editing.")
    return {"deleted": True}


@app.get("/videos/{ident}/export")
def export(ident: UUID):
    with database.connect() as conn:
        row = get_video(conn, ident)
        records = conn.execute("SELECT * FROM boxes WHERE video_id=%s ORDER BY frame,id", (ident,)).fetchall()
    return service.coco(row, records)

