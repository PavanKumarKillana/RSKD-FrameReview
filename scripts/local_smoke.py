"""Run API checks against an existing PostgreSQL database and local FFmpeg."""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if not os.environ.get("DATABASE_URL"):
    raise SystemExit("Set DATABASE_URL to a disposable PostgreSQL database first.")
env = {**os.environ, "REVIEW_API":"http://127.0.0.1:18000",
       "MEDIA_DIR":str(root/".local-test"/"media")}
server = subprocess.Popen([sys.executable,"-m","uvicorn","backend.main:app",
    "--host","127.0.0.1","--port","18000"],cwd=root,env=env)
try:
    for _ in range(120):
        if server.poll() is not None:
            raise RuntimeError("API exited during startup")
        try:
            urllib.request.urlopen(env["REVIEW_API"]+"/health",timeout=1).close()
            break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("API did not become ready")
    subprocess.run([sys.executable,str(root/"scripts/check_api.py")],env=env,check=True)
    subprocess.run([sys.executable,str(root/"scripts/measure_accuracy.py"),"--api",env["REVIEW_API"]],env=env,check=True)
finally:
    server.terminate()
    server.wait(timeout=15)

