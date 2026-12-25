"""Media ingestion and COCO conversion, shared by API routes and tests."""
import shutil
import uuid

from . import config, database, media


def ingest(path, name, ident=None):
    ident = ident or uuid.uuid4()
    folder = config.DATA / str(ident)
    folder.mkdir(parents=True, exist_ok=False)
    source = folder / "source.video"
    try:
        shutil.copyfile(path, source)
        info = media.inspect(source)
        media.decode(source, folder / "frames", len(info["pts"]))
        with database.connect() as conn:
            conn.execute("""INSERT INTO videos(id,name,width,height,timestamps,pts,time_base)
                VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (ident, name, info["width"], info["height"], info["timestamps"], info["pts"], info["time_base"]))
        return ident
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def coco(video, boxes):
    labels = sorted({b["label"] for b in boxes})
    cats = {label: i + 1 for i, label in enumerate(labels)}
    frames = sorted({b["frame"] for b in boxes})
    images = [{"id": f+1, "file_name": f"frame_{f:06d}.jpg", "width": video["width"],
               "height": video["height"], "frame_index": f, "timestamp": video["timestamps"][f]}
              for f in frames]
    annotations = []
    for i, box in enumerate(boxes, 1):
        x, y = box["x"] * video["width"], box["y"] * video["height"]
        w, h = box["w"] * video["width"], box["h"] * video["height"]
        annotations.append({"id": i, "image_id": box["frame"]+1, "category_id": cats[box["label"]],
                            "bbox": [x,y,w,h], "area": w*h, "iscrowd": 0})
    return {"images": images, "annotations": annotations,
            "categories": [{"id": v, "name": k} for k,v in cats.items()]}


def seed():
    for filename, title, suffix, x in [
        ("cfr.mp4", "Motion study · 29.97 fps", 1, .15625),
        ("vfr.mp4", "Motion study · Variable fps", 2, .15625),
        ("traffic-demo.mp4", "Traffic demo · 30 fps", 3, .2125)]:
        ident = uuid.UUID(f"00000000-0000-0000-0000-{suffix:012d}")
        with database.connect() as conn:
            exists = conn.execute("SELECT id FROM videos WHERE id=%s", (ident,)).fetchone()
        if exists:
            continue
        ingest(config.SAMPLES / filename, title, ident)
        with database.connect() as conn:
            conn.execute("""INSERT INTO boxes(id,video_id,frame,label,x,y,w,h)
                VALUES (%s,%s,0,'Vehicle',%s,.3264,.1438,.1056)""", (uuid.uuid4(), ident, x))

