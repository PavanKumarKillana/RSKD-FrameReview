# Scaling answers

## 1. Five thousand videos

Assume 4 Mb/s source video. 5,000 × 3,600 × 4,000,000 ÷ 8 = 9 TB before replicas. Our 360-frame CFR sample is 87,977 bytes and its JPEG cache is 7,153,852 bytes, about 19,872 bytes per frame. At 30 fps, caching 5,000 hours would add 540 million × 19,872 ≈ 10.73 TB. The synthetic sample is unusually compressible, so measure representative footage before purchasing capacity.

I would retain source files and presentation indices, create short indexed segments and cache frequently requested frames. Minute 43 is 2,580 seconds. Find its preceding keyframe, decode forward to the indexed presentation frame and return the image. Thirty simultaneous 4 Mb/s streams imply 120 Mb/s, or 15 MB/s, before overhead. A two-second segment averages 1 MB at that bitrate. At an assumed 100 Mb/s, transfer takes about 80 ms. Measure cold decode and queue latency against the remaining one-second budget. More frequent keyframes improve jumps at a storage cost.

## 2. Two reviewers

Both reviewers initially see version 4. The first save changes the row to version 5. The second save still supplies 4 and receives 409. Their local move remains an unsaved intention until they reload and choose whether to reapply it. PostgreSQL retains the first committed edit.

A whole-video lock makes unrelated boxes wait and needs a way to recover abandoned locks. I choose per-box optimistic checks because most edits can proceed independently. The current PATCH includes the version in the UPDATE predicate, so comparison and write happen together. The cost is a conflict UI and occasional manual reconciliation. For heavily contested work, assign disjoint frame ranges and measure the conflict rate.

## 3. Ten million boxes

The measured sample row is 107 bytes by pg_column_size across three rows. Ten million row values total about 1.07 GB. A provisional 2× allowance gives 2.14 GB including overhead, but page fill and indexes must be measured on a representative load. The tiny sample relation occupies 49,152 bytes and cannot support a reliable per-row extrapolation.

Use a composite index on video ID and frame. Query only the current frame or a bounded visible interval. One hour × 30 fps × 5 boxes = 540,000 boxes, so loading everything is wasteful. Store object tracks as reviewed keyframes and interpolate between them. Review occlusions and scene cuts explicitly, then materialize frame boxes during COCO export. This reduces drawing effort while adding interpolation and review complexity.

## 4. Label quality

Double-label a stratified sample by reviewer, clip and class. Match boxes using intersection over union and compare class agreement, missing objects and extra objects. For ten million boxes, 5% is 500,000 checks. Start with a smaller random sample, then increase review where agreement is poor or uncertainty is high.

Report per-reviewer and per-class results with sample counts. A low-volume class needs separate attention even when aggregate agreement is high. Route disagreements for adjudication and keep unapproved labels out of training exports. The current prototype exports all saved boxes, so approval states and quality reports would need to be added before production training use.

## 5. Offline room

Once built, the app uses local images, PostgreSQL and the media volume. Upload accepts video files and COCO export returns annotation JSON without video bytes. The first Docker build needs package and image downloads, so it would fail without network access. A running installation has no external runtime dependency for the core review flow.

The prototype has no reviewer identity or viewing history. It cannot answer who saw a particular frame. A restricted deployment needs an organization-approved process for media import, label release and software updates, plus a separately designed record of viewing activity. Those processes are outside this build and require review by the room’s operators.

