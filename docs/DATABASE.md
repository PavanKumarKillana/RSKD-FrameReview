# Database

PostgreSQL stores video metadata and annotations. Files live in the media volume under the video UUID. Each video directory contains the source and a numbered JPEG sequence.

## Tables

- `videos` stores the UUID, name, dimensions, integer PTS array, rational time base and relative timestamps in seconds.
- `boxes` stores the video UUID, frame index, label, normalized geometry and version. Multiple rows may share a frame.
- `schema_migrations` records each applied migration name and SHA-256 checksum.

The `boxes_video_frame` index supports frame-specific reads. Foreign keys associate boxes with videos. Database checks enforce positive dimensions and valid normalized geometry. The API also validates that a frame exists.

## Migrations

Startup applies numbered SQL files in lexical order within a transaction. An advisory lock serializes concurrent migration attempts. Applied files must remain unchanged. Add a new numbered file for future schema changes. A checksum mismatch stops startup so the operator can investigate.

## Persistence

Compose uses separate named volumes for PostgreSQL and media. Preserve both when moving or restoring the workspace. A database-only restore cannot recreate the cached images without the source media.

