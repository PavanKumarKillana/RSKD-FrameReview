# API reference

The web service forwards `/api/*` to FastAPI. Direct API requests use the paths below. Interactive OpenAPI documentation is at `/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Check database readiness |
| GET | /videos | List videos and frame timing |
| POST | /videos | Upload multipart field `file` |
| GET | /videos/{id}/frames/{frame} | Read the indexed JPEG |
| GET | /videos/{id}/boxes?frame=12 | Read boxes for one frame |
| POST | /videos/{id}/boxes | Create a box |
| PATCH | /videos/{id}/boxes/{box_id} | Update a box with its version |
| DELETE | /videos/{id}/boxes/{box_id}?version=1 | Delete a box |
| GET | /videos/{id}/box-frames | List annotated frame indices |
| GET | /videos/{id}/export | Download COCO JSON |

A box request uses normalized coordinates and a zero-based frame index.

```json
{"frame":12,"label":"Vehicle","x":0.15,"y":0.32,"w":0.14,"h":0.11}
```

PATCH also requires the current `version`. Successful updates increment it. A stale update or deletion returns 409. Invalid geometry returns 422, an out-of-range frame returns 400, and a missing video returns 404.

COCO uses pixel coordinates in `[x,y,width,height]` order. Each image includes its frame index and relative timestamp. Image references identify the cached frames, and the JSON contains annotations for the selected video.

