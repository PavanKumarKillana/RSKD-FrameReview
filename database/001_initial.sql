CREATE TABLE videos (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    width INTEGER NOT NULL CHECK (width > 0),
    height INTEGER NOT NULL CHECK (height > 0),
    timestamps DOUBLE PRECISION[] NOT NULL,
    pts BIGINT[] NOT NULL,
    time_base TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (cardinality(timestamps) > 0 AND cardinality(timestamps) = cardinality(pts))
);
CREATE TABLE boxes (
    id UUID PRIMARY KEY,
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    frame INTEGER NOT NULL CHECK (frame >= 0),
    label TEXT NOT NULL CHECK (length(trim(label)) BETWEEN 1 AND 80),
    x DOUBLE PRECISION NOT NULL CHECK (x BETWEEN 0 AND 1),
    y DOUBLE PRECISION NOT NULL CHECK (y BETWEEN 0 AND 1),
    w DOUBLE PRECISION NOT NULL CHECK (w > 0 AND x + w <= 1.000001),
    h DOUBLE PRECISION NOT NULL CHECK (h > 0 AND y + h <= 1.000001),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0)
);
CREATE INDEX boxes_video_frame ON boxes(video_id, frame);

