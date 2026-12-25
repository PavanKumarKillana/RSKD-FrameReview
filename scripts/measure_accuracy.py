"""Compare 20 deterministic frame requests per clip with independent FFmpeg selection."""
import argparse
import hashlib
import json
import platform
import random
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend import media


def reference(path, frame):
    return subprocess.run(["ffmpeg","-v","error","-noautorotate","-i",str(path),
        "-vf",f"select=eq(n\\,{frame})","-vsync","0","-frames:v","1","-q:v","3",
        "-f","image2pipe","-c:v","mjpeg","-"], check=True,capture_output=True,timeout=60).stdout


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", help="Running API base URL, such as http://localhost:8080/api")
    parser.add_argument("--output", type=Path, default=ROOT/"docs/accuracy.json")
    args = parser.parse_args()
    if not args.api:
        parser.error("--api is required to measure the actual application endpoint")
    results = []
    for name, suffix in [("cfr",1),("vfr",2)]:
        path = ROOT/"samples"/(name+".mp4")
        info = media.inspect(path)
        ident = f"00000000-0000-0000-0000-{suffix:012d}"
        checks = []
        for n in random.Random(20261225).sample(range(len(info["pts"])),20):
            with urllib.request.urlopen(f"{args.api}/videos/{ident}/frames/{n}",timeout=30) as response:
                actual = digest(response.read())
            match = actual == digest(reference(path,n))
            distance = 0 if match else None
            if not match:
                for neighbor in (n-1,n+1):
                    if 0 <= neighbor < len(info["pts"]) and actual == digest(reference(path,neighbor)):
                        distance = 1
                        break
            checks.append({"frame":n,"timestamp":info["timestamps"][n],"match":match,"distance":distance})
        results.append({"clip":name,"frames":len(info["pts"]),"checks":checks,
            "correct":sum(c["match"] for c in checks),
            "off_by_one":sum(c["distance"] == 1 for c in checks),
            "off_by_more_or_unmatched":sum(c["distance"] is None for c in checks),
            "distinct_gaps":sorted({round(b-a,5) for a,b in zip(info["timestamps"],info["timestamps"][1:])})})
    report={"computer":platform.platform(),"processor":platform.processor(),
        "method":"API JPEG SHA-256 compared with independently selected FFmpeg source frames",
        "note":"Exact hashes require matching FFmpeg builds.", "results":results}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    for r in results:
        print(r["clip"],r["correct"],"/20 correct")
    return int(any(r["correct"] != 20 for r in results))


if __name__ == "__main__":
    raise SystemExit(main())

