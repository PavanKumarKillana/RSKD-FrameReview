import hashlib
import random
import subprocess
from uuid import uuid4

from fastapi.testclient import TestClient
from backend import config, database
from backend.main import app

CFR = "00000000-0000-0000-0000-000000000001"
VFR = "00000000-0000-0000-0000-000000000002"


def source_frame(path, frame):
    return subprocess.run(["ffmpeg","-v","error","-noautorotate","-i",str(path),
        "-vf",f"select=eq(n\\,{frame})","-vsync","0","-frames:v","1","-q:v","3",
        "-f","image2pipe","-c:v","mjpeg","-"], capture_output=True, check=True).stdout


def test_health_and_seed(client):
    assert client.get("/health").json() == {"status":"ready"}
    assert len(client.get("/videos").json()) == 3
    assert client.get(f"/videos/{CFR}/boxes?frame=0").json()[0]["label"] == "Vehicle"


def test_save_multiple_reload_edit_delete_and_export(client):
    root = f"/videos/{VFR}"
    label = "test-" + uuid4().hex
    box = {"frame":37,"label":label,"x":.1,"y":.2,"w":.3,"h":.4}
    first = client.post(root+"/boxes",json=box)
    assert first.status_code == 201
    a = first.json()
    b = client.post(root+"/boxes",json={**box,"x":.5}).json()
    assert len(client.get(root+"/boxes?frame=37").json()) == 2
    changed = client.patch(root+"/boxes/"+a["id"],json={**box,"x":.2,"version":a["version"]})
    assert changed.status_code == 200
    a = changed.json()
    assert client.patch(root+"/boxes/"+a["id"],json={**box,"version":1}).status_code == 409
    rows = client.get(root+"/boxes?frame=37").json()
    assert next(r for r in rows if r["id"] == a["id"])["x"] == .2
    export = client.get(root+"/export").json()
    cat = next(c["id"] for c in export["categories"] if c["name"] == label)
    anns = [x for x in export["annotations"] if x["category_id"] == cat]
    assert len(anns) == 2
    assert all(x["image_id"] == 38 for x in anns)
    assert any(all(abs(i-j)<1e-6 for i,j in zip(x["bbox"],[128,72,192,144])) for x in anns)
    for row in (a,b):
        assert client.delete(root+"/boxes/"+row["id"],params={"version":row["version"]}).status_code == 200
    assert client.get(root+"/boxes?frame=37").json() == []


def test_label_persistence_update_undo_and_coco_export(client):
    root = f"/videos/{VFR}"
    initial_label = "Cyclist-" + uuid4().hex[:8]
    updated_label = "Motorbike-" + uuid4().hex[:8]
    box = {"frame": 42, "label": initial_label, "x": .12, "y": .01, "w": .2, "h": .25}
    created = client.post(root + "/boxes", json=box)
    assert created.status_code == 201
    row = created.json()
    assert row["label"] == initial_label

    # Moving/resizing preserves label
    moved = client.patch(root + "/boxes/" + row["id"], json={**box, "x": .22, "y": .15, "version": row["version"]})
    assert moved.status_code == 200
    row = moved.json()
    assert row["label"] == initial_label

    # Updating label persists across reload (GET)
    relabeled = client.patch(root + "/boxes/" + row["id"], json={**box, "x": .22, "y": .15, "label": updated_label, "version": row["version"]})
    assert relabeled.status_code == 200
    row = relabeled.json()
    reloaded = client.get(root + "/boxes?frame=42").json()
    assert any(r["id"] == row["id"] and r["label"] == updated_label for r in reloaded)

    # Delete and undo (re-create with prior state) restores label and frame
    assert client.delete(root + "/boxes/" + row["id"], params={"version": row["version"]}).status_code == 200
    restored = client.post(root + "/boxes", json={"frame": row["frame"], "label": row["label"], "x": row["x"], "y": row["y"], "w": row["w"], "h": row["h"], "version": row["version"]})
    assert restored.status_code == 201
    restored_row = restored.json()
    assert restored_row["label"] == updated_label
    assert restored_row["frame"] == 42

    # COCO export includes updated category name
    export = client.get(root + "/export").json()
    cat = next(c for c in export["categories"] if c["name"] == updated_label)
    assert any(a["category_id"] == cat["id"] and a["image_id"] == 43 for a in export["annotations"])

    assert client.delete(root + "/boxes/" + restored_row["id"], params={"version": restored_row["version"]}).status_code == 200


def test_validation(client):
    root = f"/videos/{CFR}/boxes"
    box = {"frame":0,"label":"Vehicle","x":.1,"y":.2,"w":.3,"h":.4}
    for change in ({"w":0},{"x":.9},{"label":" "},{"frame":-1}):
        assert client.post(root,json={**box,**change}).status_code in (400,422)
    assert client.post(root,json={**box,"frame":99999}).status_code == 400
    assert client.get(f"/videos/{CFR}/frames/99999").status_code == 404
    assert client.post("/videos",files={"file":("bad.mp4",b"invalid","video/mp4")}).status_code == 400


def test_upload_and_frame_persistence(client, app_environment):
    with (config.SAMPLES / "vfr.mp4").open("rb") as f:
        response = client.post("/videos",files={"file":("upload.mp4",f,"video/mp4")})
    assert response.status_code == 201
    video = response.json()
    assert video["frame_count"] == 145 and video["time_base"]
    root = "/videos/"+video["id"]
    box = {"frame":64,"label":"Persisted","x":.15,"y":.2,"w":.25,"h":.3}
    saved = client.post(root+"/boxes",json=box).json()
    with TestClient(app) as reopened:
        loaded = reopened.get(root+"/boxes?frame=64").json()
        assert loaded[0]["id"] == saved["id"]
        image = reopened.get(root+"/frames/64").content
        assert hashlib.sha256(image).digest() == hashlib.sha256(source_frame(config.SAMPLES/"vfr.mp4",64)).digest()


def test_twenty_random_frame_jumps_each_clip(client):
    for ident, name, count in [(CFR,"cfr",360),(VFR,"vfr",145)]:
        misses = []
        for index in random.Random(20261225).sample(range(count),20):
            response = client.get(f"/videos/{ident}/frames/{index}")
            assert response.status_code == 200
            expected = source_frame(config.SAMPLES / f"{name}.mp4",index)
            if hashlib.sha256(response.content).digest() != hashlib.sha256(expected).digest():
                misses.append(index)
        assert not misses, f"{name} mismatches: {misses}"

