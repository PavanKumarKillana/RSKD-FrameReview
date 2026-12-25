"""Run against a running instance. Creates and removes a temporary annotation."""
import json
import os
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("REVIEW_API", "http://localhost:8080/api")


def request(path, method="GET", data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=body, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)


def main():
    assert request("/health")["status"] == "ready"
    boundary = "FrameReviewTestBoundary"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"bad.mp4\"\r\n"
            "Content-Type: video/mp4\r\n\r\nnot a video\r\n"
            f"--{boundary}--\r\n").encode()
    req = urllib.request.Request(BASE + "/videos", data=body, method="POST",
                                 headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    try:
        urllib.request.urlopen(req, timeout=30)
        raise AssertionError("Invalid upload was accepted")
    except urllib.error.HTTPError as exc:
        assert exc.code == 400
    video = request("/videos")[0]
    root = "/videos/" + video["id"]
    label = "test-" + uuid.uuid4().hex
    box = {"frame": 7, "label": label, "x": .1, "y": .2, "w": .3, "h": .4}
    saved = request(root + "/boxes", "POST", box)
    try:
        assert any(b["id"] == saved["id"] for b in request(root + "/boxes?frame=7"))
        changed = {**box, "x": .2, "version": saved["version"]}
        saved = request(root + "/boxes/" + saved["id"], "PATCH", changed)
        try:
            request(root + "/boxes/" + saved["id"], "PATCH", changed)
            raise AssertionError("Stale update was accepted")
        except urllib.error.HTTPError as exc:
            assert exc.code == 409
        export = request(root + "/export")
        category = next(c["id"] for c in export["categories"] if c["name"] == label)
        annotation = next(a for a in export["annotations"] if a["category_id"] == category)
        assert annotation["image_id"] == 8
        expected = [.2 * video["width"], .2 * video["height"],
                    .3 * video["width"], .4 * video["height"]]
        assert all(abs(a-b) < 1e-6 for a,b in zip(annotation["bbox"], expected))
        print("Health, create, reload, version conflict and COCO export passed.")
    finally:
        request(root + "/boxes/" + saved["id"] + "?version=" + str(saved["version"]), "DELETE")


if __name__ == "__main__":
    main()



