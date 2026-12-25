"""Generate original, openly reusable traffic animations with numbered frames.

Requires ffmpeg with libx264 and drawtext. Set FONT_FILE if needed.
"""
import math
import os
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples"
OUT.mkdir(exist_ok=True)
W, H = 640, 360


def rect(buf, x, y, w, h, color):
    x0, x1 = max(0, int(x)), min(W, int(x+w))
    y0, y1 = max(0, int(y)), min(H, int(y+h))
    if x0 >= x1 or y0 >= y1:
        return
    line = bytes(color) * (x1-x0)
    for row in range(y0, y1):
        start = (row*W+x0)*3
        buf[start:start+len(line)] = line


def circle(buf, x, y, r, color):
    for dy in range(-r, r+1):
        dx = int(math.sqrt(r*r-dy*dy))
        rect(buf, x-dx, y+dy, 2*dx+1, 1, color)


def backdrop():
    b = bytearray(bytes((51, 83, 69)) * (W*H))
    rng = random.Random(23)
    for _ in range(850):
        x, y = rng.randrange(W), rng.randrange(H)
        rect(b, x, y, 2, 1, (64, 96, 78))
    for x in range(25, W, 48):
        circle(b, x+3, 71, 14, (35, 63, 53))
        circle(b, x, 67, 12, (77, 115, 86))
        circle(b, x-3, 64, 6, (93, 132, 100))
        circle(b, x+8, 313, 13, (35, 63, 53))
        circle(b, x+5, 310, 11, (77, 115, 86))
    rect(b, 0, 94, W, 13, (141, 151, 146))
    rect(b, 0, 107, W, 157, (49, 60, 69))
    rect(b, 0, 264, W, 13, (141, 151, 146))
    for y in (110, 259):
        rect(b, 0, y, W, 2, (204, 210, 190))
    for x in range(0, W, 42):
        rect(b, x, 184, 23, 2, (220, 188, 112))
    for y in range(115, 257, 13):
        rect(b, 502, y, 23, 6, (179, 189, 180))
    return b


def car(b, x, y, color, reverse=False):
    rect(b, x+4, y+5, 91, 38, (28, 35, 40))
    for wx in (x+17, x+65):
        rect(b, wx, y-2, 17, 5, (26, 31, 36))
        rect(b, wx, y+34, 17, 5, (26, 31, 36))
    rect(b, x+3, y+3, 86, 32, color)
    rect(b, x, y+8, 92, 22, color)
    rect(b, x+23, y+6, 39, 26, (44, 61, 72))
    rect(b, x+30, y+8, 24, 22, color)
    rect(b, x+31, y+9, 22, 2, (220, 227, 213))
    front = x+87 if not reverse else x
    rect(b, front, y+8, 5, 6, (244, 225, 155))
    rect(b, front, y+24, 5, 6, (244, 225, 155))


def scene(n, demo=False):
    b = backdrop()
    offset = 36 if demo else 0
    car(b, ((100 + n*2 + offset + 100) % 780)-100,
        119, (65, 166, 159))
    car(b, 380 - (n*2 % 510), 199, (207, 139, 77), True)
    car(b, 590 - (n*3 % 750), 119, (121, 150, 202))
    return b


def generate(name, rate, variable=False, demo=False):
    font_list = [os.environ.get("FONT_FILE", ""), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
    font = next((f for f in font_list if f and Path(f).exists()), None)
    if not font:
        raise SystemExit("Set FONT_FILE to a local TrueType font.")
    escaped = font.replace("\\", "/").replace(":", r"\:")
    select = "select='if(lt(t,5),not(mod(n,2)),not(mod(n,3)))'," if variable else ""
    vf = select + f"drawtext=fontfile='{escaped}':text='FRAME %{{n}}':fontsize=20:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=6:x=14:y=12"
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{W}x{H}", "-framerate", rate, "-i", "-", "-vf", vf,
            "-fps_mode", "vfr" if variable else "cfr", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-crf", "23", "-movflags", "+faststart", str(OUT / (name+".mp4"))]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE)
    try:
        for n in range(360):
            proc.stdin.write(scene(n, demo))
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    print(name, "created")


if __name__ == "__main__":
    generate("cfr", "30000/1001")
    generate("vfr", "30", variable=True)
    generate("traffic-demo", "30", demo=True)

