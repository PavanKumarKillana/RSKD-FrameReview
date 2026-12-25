"""Index decoded presentation frames and cache exactly one image per index."""
import json
import subprocess
from fractions import Fraction
from pathlib import Path


def run(args):
    return subprocess.run(args, capture_output=True, check=True, timeout=180).stdout


def inspect(path):
    raw = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams",
               "-show_frames", "-show_entries",
               "stream=width,height,time_base:frame=best_effort_timestamp,width,height",
               "-of", "json", str(path)])
    data = json.loads(raw)
    if not data.get("streams") or not data.get("frames"):
        raise ValueError("No decodable video stream.")
    stream, frames = data["streams"][0], data["frames"]
    width, height = int(stream["width"]), int(stream["height"])
    if not 1 <= len(frames) <= 3600 or width * height > 1920 * 1080:
        raise ValueError("Use at most 3,600 frames and 2,073,600 pixels per frame.")
    if any(int(f.get("width", width)) != width or int(f.get("height", height)) != height for f in frames):
        raise ValueError("Video dimensions must remain constant.")
    base = Fraction(stream["time_base"])
    pts = [int(f["best_effort_timestamp"]) for f in frames]
    if any(b < a for a, b in zip(pts, pts[1:])):
        raise ValueError("Presentation timestamps are out of order.")
    times = [float((p - pts[0]) * base) for p in pts]
    return {"width": width, "height": height, "pts": pts, "time_base": str(base), "timestamps": times}


def decode(path, folder, count):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    # Disable rotation so cached image dimensions match the indexed stream.
    run(["ffmpeg", "-v", "error", "-y", "-noautorotate", "-i", str(path), "-map", "0:v:0",
         "-vsync", "0", "-q:v", "3", "-start_number", "0", str(folder / "%06d.jpg")])
    if len(list(folder.glob("*.jpg"))) != count:
        raise ValueError("Decoded frame count does not match the presentation index.")

