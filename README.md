# FrameReview

FrameReview is a local video annotation studio for the RSKD Labs FS-2 task. It pairs a React review desk with FastAPI, PostgreSQL and FFmpeg. The source clips are original procedural traffic animations.

## Start on Windows

Install Docker Desktop with Compose, start it, and open PowerShell in this folder.

```powershell
Set-Location 'C:\Users\killa\Documents\Codex\2026-12-20\i-am-in\RSKD-FrameReview'
docker compose up --build
```

Open http://localhost:8080. The first start builds the images, applies migrations and decodes the three included clips. Later starts reuse the database and media volumes. Stop with Ctrl+C, then run `docker compose down` to remove containers while retaining data.

## Review a clip

Select a clip in the library or upload a video under 50 MB. The limit is 3,600 frames and 2,073,600 pixels per frame. Step with Left and Right, jump by frame number, or scrub the timeline. Draw by dragging on the image. Select a box to move it or resize its lower-right handle. Edit the label in the inspector and apply it to the selection. Delete and undo are available there. Space toggles playback, D selects Draw, V selects Select and Ctrl/Cmd+Z undoes an edit. Export COCO downloads pixel-coordinate annotations for the selected clip.

## Why frame identity holds

FFmpeg decodes in presentation order. The index stores the integer presentation timestamps and rational time base, plus seconds relative to the first frame. The browser displays the JPEG for the selected integer index and enables drawing after the image and annotations have loaded. The API persists that same index and normalized box coordinates. This avoids imprecise browser video seeks, including on VFR clips. The tradeoff is initial decoding time and disk space.

| Clip | Jumps tested | Correct frame | Off by one | Off by more |
|---|---:|---:|---:|---:|
| 30000/1001 fps | 20 | 20 | 0 | 0 |
| Variable frame rate | 20 | 20 | 0 | 0 |

The API frame comparisons ran on Windows 11, Intel64 Family 6 Model 154. They compare JPEG hashes against independent FFmpeg frame selection. Matching hashes require the same FFmpeg build. See [the per-jump report](docs/accuracy.json).

## API example

```powershell
Invoke-RestMethod http://localhost:8080/api/videos
```

The direct FastAPI routes omit the `/api` prefix. OpenAPI is available through the web proxy at http://localhost:8080/api/docs.

## Project guide

- [Architecture](docs/ARCHITECTURE.md)
- [Windows setup](docs/WINDOWS_SETUP.md)
- [API reference](docs/API.md)
- [Database and migrations](docs/DATABASE.md)
- [Testing](docs/TESTING.md)
- [Scaling answers](docs/SCALING_ANSWERS.md)
- [Walkthrough script](docs/WALKTHROUGH.md)
- [AI assistance and attribution](docs/AI_NOTES.md)
- [Sample provenance](samples/PROVENANCE.md)

## Limits

Ingestion is synchronous and eagerly caches every frame. Playback advances through indexed images and can run slower than real time. The tool has no user accounts or viewing audit log. Rotated video is displayed in its encoded orientation. COCO export contains annotations and image references, and the image files are not bundled. The Windows API, browser and unit tests passed. Docker was unavailable during verification, so Compose startup still needs a Windows Docker Desktop check.

