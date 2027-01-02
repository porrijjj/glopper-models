# Make a Blockout

A Blockout puts the right mass in the right place in plain closed clay, with accurate curves between views. Read [3D models](start.md) and [References](references.md) first; `glopper tool clay-from-shapes` builds closed clay from shapes.

Open every technique guide your model needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/hair-clay`):

[Bodies and hands: clay](bodies-clay.md)

[Faces: clay](faces-clay.md)

[Hair and fur: clay](hair-clay.md)

[Cloth: clay](cloth-clay.md)

[Hard surface: clay](hard-surface-clay.md)

[Bending: neutral pose and movement](bending-clay.md)

[Models in parts: clay](parts-clay.md)

[Generated pictures](generated-pictures.md)

[Changing an existing model](changing-a-model.md)

## What belongs

**Be exact where later work builds on clay** (face, body, hands), following the **Reference set** standard. **Anything replaced later needs only its overall shape:** see [Hair and fur: clay](hair-clay.md) for cards; on trees, shape trunk and boughs first, then solid leaf clumps with gaps inspected from above.

Judge thumb-tall: if removing a form leaves outline and volume unchanged and nothing fits against it, leave it out. **Extra detail in Blockout is a fault:** it hides wrong big shapes and has to be redone when they move.

## The basics

All seven hold from round 1 to the last stage. `glopper tool turnaround-sheet --ruler` checks the first five on straight views; `glopper tool file-summary` prints size:

1. **Real size** in meters.
2. **Y up, front facing +Z,** model's own left at +X.
3. **Standing on height 0, centered at origin.** For held, mounted or hanging objects, note where the origin sits and why.
4. **Neutral pose** for skeletal meshes; read [Bending: neutral pose and movement](bending-clay.md).
5. **Symmetric** wherever the design is; asymmetries come from pictures, never camera angle.
6. **Separate parts** for whatever moves or comes off separately; read [Models in parts: clay](parts-clay.md).
7. **Unmistakable at first glance:** right age, build, sex and character, never a mannequin or someone else.

## Before shaping

1. Confirm camera distance, Body, tags and parts in `glopper show`, since tags pick validations (for cards, see [Hair and fur: clay](hair-clay.md)). Revising an existing model? Read [Changing an existing model](changing-a-model.md) first.
2. Register parts via [Models in parts: clay](parts-clay.md) and shape bare volume first, before clothes ([Cloth: clay](cloth-clay.md)), hair, fur or leaves.
3. Start from simple shapes or a base licensed to modify and ship (`--file-info` for source and license). Reshape the whole surface with finished features instead of copying only depth or outline, keeping no unshown traits—for faces, bodies, hands or animals, read [Faces: clay](faces-clay.md) and [Bodies and hands: clay](bodies-clay.md).

## Shaping workflow

1. **Stop after round 1.** Shape only the biggest masses. Under **Unrelated views**, skip `glopper tool fit-to-marks` and shape to `notes.md`. Otherwise fit pose-matching parts using a `reference-overlay` marks file—solid outlines and inner lines, never hair, eyebrows, clothes or color—and `fit-to-marks`; fix marks and refit before sculpting clear misses. Inspect plain clay straight from front, sides and back (never only the picture's camera) for "The basics" and proportions; fix faults or restart first.
2. **Match every Construction picture each round, side view included.** Measure any `notes.md` size read from an approved picture once on it (user sizes win); follow the picture if they differ and note it.
   - **Outline check (whole asset):** `whole-outline-compared` reads `reference-overlay`'s marks file. Mark approved front-or-back and side pictures themselves—never crops or copies—with all visible edges (4+ points with tips; `"angle"` below 8 points; transparent backgrounds need points only). Explain gaps under `"unseen"`. Compare at least one side with no more than a fifth left out. Only one side can rely on a whole-side reason. Attach marks and named files via `--supporting`.
   - **Turnaround, angled and single views:** run `glopper tool reference-overlay --marks` (side view sets depth; for generated pictures, see [Generated pictures](generated-pictures.md)). Open the close-up marks sheet before moving clay: carried marks slide off reshaped features, and wrong clay marks still read "sure", skewing small features most. Fix real misses biggest first so each fix brings the miss closer; never add smaller forms while a big one misses unless `notes.md` says why.
   - **Unrelated views:** trace front and side outlines for `whole-outline-compared`, ignoring millimeter misses; compare via `turnaround-sheet --marks` and `shape-comparison`, failing only what differs from every clear photo.
   - Repeat step 1's bare look each round, because fitted lines hide wrong shapes.
3. **Finish remaining forms, cut real depth and keep gaps clear.** Cut through-openings and hollows instead of surface marks, checking thickness and silhouette after each cut; for rigid clearances and pivots, read [Hard surface: clay](hard-surface-clay.md).
4. **Revise from the best round.** Fix the worst angle first, keeping edits beating the best earlier round (`turnaround-sheet --earlier`). After two failed likeness or volume reviews in a row, change approach—new base, better pictures, another tool or splitting a part—and note why. Reshape big faults; brush local ones with `clay-brush` and `turnaround-sheet --ruler`.

## Before the review

Compare likeness parts at their own size from front, side, turned and above beside the clearest picture, with final step-2 overlays (or side-by-side sheets and spans under **Unrelated views**). Check contacts with `part-contacts` and all parts together with `turnaround-sheet --colors` so no inner color shows through, checking joints and openings close up from three-quarter front and back (high and low) and outlines from straight sides.

Before asking for a review, take every size in `notes.md` that was read from a photo, measure it on the finished clay, fix the ones that are off first, and write both numbers in the review note. **Never ask for a review while a miss is visible.** Name both endpoints for any size in your note:

- **Single part:** attach the part, run `glopper validate NAME --part PART`, record remaining results and ask for review.
- **Whole asset:** join parts via [Models in parts: clay](parts-clay.md), attach without `--part` plus step-2 marks and named files (`--supporting`), run `glopper validate NAME`, record remaining results and ask for review.
