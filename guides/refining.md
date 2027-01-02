# Make a Refinement

Refinement starts once whole-asset Blockout is Done (parts stay Waiting until then). Over approved big masses, sculpt medium and small forms in plain closed clay with more triangles; next come [Game mesh](game-mesh.md) and [Materials](materials.md). Read [3D models](start.md), [References](references.md) and [Make a Blockout](making.md) first, plus every technique guide your part needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/cloth-clay`):

[Bodies and hands: clay](bodies-clay.md)

[Faces: clay](faces-clay.md)

[Hair and fur: clay](hair-clay.md)

[Cloth: clay](cloth-clay.md)

[Hard surface: clay](hard-surface-clay.md)

[Bending: neutral pose and movement](bending-clay.md)

[Models in parts: clay](parts-clay.md)

## What belongs

Sculpt forms catching light or changing an edge at the closest camera distance—see the technique guides above for each part's list (on trees, shape bark ridges and leaf groups while single leaves wait for cards). Leave pores, fine lines, weave, stitching, scratches, wood grain and paint for Materials. Background props may need only rounded edges; say so and skip extra detail.

## Refining workflow

1. **Start from approved files and notes.** Leave approved Blockout untouched (for multi-part extraction, see [Models in parts: clay](parts-clay.md)). Fix Blockout notes heaviest first (`glopper show`, "Previous completed steps"; whole-asset beats part reviews, later beats earlier). Reuse names in `refine-1/`, `refine-2/`.
2. **Gather close references if needed.** A picture showing a new visible side settles a guess and goes through Reference review, marking Done Blockouts Changed so they need review first. Study photos leaving the design unchanged (like leather folds) skip Reference review; keep them with working files and note them.
3. **Plan flow first** beside a close picture—cloth hang, hair growth, skin bends, bark—because turning flow later means redoing it.
4. **Sculpt medium forms all over before small ones,** bringing the whole part up together instead of finishing one spot alone.
5. **Shape both sides before creasing,** or lines look scratched in; smooth first since smoothing wipes creases out (`glopper tool clay-brush` handles local shaping, folds and seams).
6. **Vary natural detail; keep manufactured detail even.** Vary organic size, spacing, depth and direction and fade naturally, because regular detail looks fake; keep manufactured edges uniform.
7. **Do not sculpt shadows or color edges.** Dark marks or color borders may be flat; confirm relief in another picture or light first.
8. **Protect approved volumes and thin walls.** Compare beside Blockout in one frame (`glopper tool turnaround-sheet --earlier`). Hold proportions, outline, gaps, contacts, neutral pose ([Bending: neutral pose and movement](bending-clay.md)) and expression; fixes must land on the picture, never past it. Use `glopper tool fit-to-marks --only` for one feature, since a full fit moves the whole model. Where a fix needs room, pictures win: clear unseen clay or move the fixed part before cutting a visible shape, or change the least edge cleanly. Pressing or smoothing thin clay thins it and moves the back too, so slice corners and ends as well as the middle (see [Cloth: clay](cloth-clay.md)).
9. **Return big faults to Blockout.** Never hide a wrong big form under detail; send them back together (see [Models in parts: clay](parts-clay.md) for what waits or changes).
10. **Inspect small and close:** at usual distance, detail must read as one clear form, not noise.

## Before the review

Confirm closed plain clay fitting neighbors, and check each technique guide's Refinement list against the described use—adding missing forms, including hidden interiors, or saying why they are absent. Put picture, before and now in one frame in both lights at closest distance (`turnaround-sheet --earlier --around --marks`) for key parts and fixes to catch over- or undershooting. Slice visible openings lengthwise (`glopper tool cross-sections`) to confirm real depth, not a shallow slit. Note what waits for Materials.

Attach refined and working files (`--supporting`). On the whole asset, join parts via [Models in parts: clay](parts-clay.md) and attach a `reference-overlay` marks file fitting the refined whole with every sheet and `"model"` file it names (`--supporting`). Run `glopper validate NAME` (add `--part PART` for a part), record remaining results and ask for review.
