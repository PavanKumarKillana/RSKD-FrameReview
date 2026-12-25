# Walkthrough script

Target length 6–7 minutes. Record your own screen and voice. Adapt the wording to what you personally understand and verify. The cues below are for the recording and should not be read aloud.

## 0:00–1:00 — Start the application

On screen, open a fresh clone in PowerShell. Run `docker compose up --build`, wait for the services, and open localhost:8080.

“FrameReview is my FS-2 video annotation workspace. The main requirement is that the box a reviewer draws belongs to the exact frame they saw. The project starts a React interface, a FastAPI service and PostgreSQL together. The included traffic clips are generated locally, and the first startup seeds a box on each clip. I’ll start with the constant-rate example and then show why the variable-rate clip matters.”

## 1:00–2:20 — Review and edit

Select the first clip. Step forward and backward, jump to a frame, draw a box, select it, move and resize it. Change its label, delete it, then undo. Open the variable-rate clip and jump to frame 37.

“The counter is a zero-based presentation index. The image and overlay share the same bounds, so the stored normalized coordinates survive a window resize. I can use the keyboard to step through frames and switch tools. The inspector shows the boxes on the current frame. When I save an edit, the server returns the updated version. I can undo the operation while the current session is open.”

## 2:20–3:00 — Show a bad input

Choose a non-video file through the upload control. Show the error, then return to the clip.

“The upload is decoded before it joins the library. A file that cannot be decoded gets a clear error. The API also checks frame bounds and box geometry. If two edits use the same old version, the second receives a conflict response. That protects the first saved edit from being silently overwritten.”

## 3:00–4:15 — Follow a request

Show `frontend/src.jsx`, `frontend/geometry.js`, `backend/main.py` and `database/001_initial.sql`. Export COCO and inspect a box.

“The pointer position becomes a normalized rectangle. The request includes the video ID and frame index. The API validates the values, and PostgreSQL stores the box with a version. The export converts normalized values into pixel coordinates and links each annotation to its frame image. The source code keeps the conversion in the service module so it can be tested independently.”

## 4:15–5:30 — Explain frame accuracy

Show `backend/media.py`, the numbered sample frames and `docs/accuracy.json`. Run the accuracy command from the testing guide if time allows.

“Browser video seeking can land near a requested time, and variable-rate video does not have a constant time interval between frames. I index decoded presentation frames and retain integer timestamps with the stream time base. The browser requests the image for the selected index. The server saves that same index with the box. In my Windows test, twenty requests matched independent FFmpeg frame selection on each clip. The full report lists every requested index and any misses. This approach trades disk space and ingestion time for straightforward random access.”

## 5:30–6:20 — Decisions and verification

Show the test results and AI notes.

“I used Codex to help implement and review the project, tests and documentation. I checked the API against PostgreSQL, ran the browser tests and compared the returned frames with FFmpeg. The test suite covers multiple boxes, edits, deletion, export and invalid input. The sample footage was generated for this project. I would explain any changes I personally made here and show the relevant commit.”

## 6:20–7:00 — Limits and next steps

Show the storage measurements and scaling answers.

“The main limit is eager decoding. Large libraries would need indexed segments and a bounded frame cache. The current playback can be slower than real time, and the tool has no user accounts or viewing history. My next step would be to measure cold seek latency on representative footage. I would also verify Compose startup on the target Windows machine before submission if it has not already been tested.”

