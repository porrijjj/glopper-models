# Gather, match and review references

Read [3D models](start.md) first. Any source works: photos, drawings, existing models or generated images. Open every technique guide your model needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/faces-clay`):

[Bodies and hands: clay](bodies-clay.md)

[Faces: clay](faces-clay.md)

[Hair and fur: clay](hair-clay.md)

[Cloth: clay](cloth-clay.md)

[Hard surface: clay](hard-surface-clay.md)

[Bending: neutral pose and movement](bending-clay.md)

[Models in parts: clay](parts-clay.md)

[Generated pictures](generated-pictures.md)

[Changing an existing model](changing-a-model.md)

Order: read the request and camera → gather **Construction** pictures and pick the **Reference set** → walk parts for **Study** pictures, shipped games and chosen guesses → check any generated pictures ([Generated pictures](generated-pictures.md)) → write `notes.md`, attach and ask for review.

## 1. The request and the camera

Gather for the user's request in the description, never the reverse. When sources disagree, the first wins:

1. **User's words and pictures,** newest wish first; a user picture beats any picture made from it.
2. **What they evidently mean:** asset use, game or style.
3. **Maker's written choices** in `notes.md`, generated pictures included.
4. **Found references,** shipped games included.

Set aside references pulling away from the request, or note where they help. Ask the user before Blockout when readings lead to clearly different models; decide small points yourself and write them down. Start with sides the player sees most and closest—those need real pictures first.

## 2. Construction pictures and Reference set

Label every image's role:

- **Construction:** governs shape and validation.
- **Study:** real things showing how they work and join; never sets design, proportions or joint limits.
- **Vibe:** style and mood only.
- **Generation:** inputs passed to an image generator.

Save **Construction** and **Study** pictures as files, since links break; use plain web addresses only for **Vibe**, footage and further looking, noting each link's purpose in `notes.md`.

Set one **Reference set** (`glopper set NAME --models/reference-set CHOICE`, required before Blockout can be Done) matching whole-asset **Construction** pictures; one part with better pictures does not change it, though turning loose photos into a turnaround does:

- **Turnaround views (`turnaround-views`):** 2+ straight views setting matching sizes; overlay with `glopper tool reference-overlay`, check planes between by eye, settle conflicts in `notes.md`.
- **Angled views (`angled-views`):** match cameras on firm landmarks, then check outlines; watch depth from nearly equal angles and pose read as shape. Clearest firm-landmark views win.
- **Unrelated views (`unrelated-views`):** group similar age and frame—count unsure matches as one individual and say so—keeping traits holding when any individual is dropped; never aim for an average or one individual's outline. Compare via `shape-comparison` and `turnaround-sheet --marks`, skip `fit-to-marks`, and name leads in `notes.md` ([Bodies and hands: clay](bodies-clay.md)).
- **Single view (`single-view`):** needs the most **Study** pictures. Settle needed unseen sides before Blockout (see [Faces: clay](faces-clay.md) and [Hair and fur: clay](hair-clay.md)); they stay chosen guesses under `single-view` unless the whole asset becomes a turnaround. Main picture wins, then side view for depth, then guesses.

Allow for perspective beside each lead: nearer parts look larger, slight turns add length, and turned-away flat widths look narrower. For designed subjects, commit to one design before Blockout and put others in **Vibe**. Never refuse a user's picture as too small; tell them what it settles and what stays a guess. Solve odd details—even in user pictures—and back invented construction with a real **Study** picture. Crops, mirrors, sheet cuts and shots of one individual each count as one source. See [Changing an existing model](changing-a-model.md) for existing models and [Generated pictures](generated-pictures.md) for generated images.

## 3. Walk parts and write `notes.md`

1. **List shown sides per part**—a crop adds no side—and fill missing sides and close openings with real **Study** pictures (even for stylized or invented designs; skip plain hidden small parts). Study pictures must match the same sort of thing, read clearly in good light, stay sharp at working size, and show plain standing or resting views first. For extreme movement, see [Bending: neutral pose and movement](bending-clay.md).
2. **See how real games build it:** inspect shipped games of the same style and camera distance for clump, fold or panel scale, starts/ends, overlap, air and form vs paint—never changing the request or copying designs.
3. **Write chosen guesses** concrete enough to model from for unseen sides, depths and joins, sized against visible features and backed by Study pictures. Chosen sizes must fit each other, visible outlines and Study proportions for hidden interiors—never thicker than what wraps them or shifted off the picture.

Remove discarded drafts (`glopper detach`), turn pictures upright so flow is not rotated, and confirm camera angles match. Write `notes.md` with picture roles and camera angles first (reviewers read these alone first; label eye guesses), each design picture's pose, conflicts, leads, link purposes, lengths naming both endpoints, any generated-image notes from [Generated pictures](generated-pictures.md), and a short part table so gaps show at a glance:

| Part | Construction pictures | Study pictures | Still a guess |
| --- | --- | --- | --- |
| Boots | `front.png`: front, outside | `boot-back.jpg`, `boot-sole.jpg` | Heel as high as the toe cap |

Attach files, plain links, comparison pairs and `--supporting notes.md`. Record tools and sources with `--file-info`, using `"unknown"` when unknown, and record `generated-pictures-hold-up` (one line if none). Because changing pictures or `notes.md` marks Done Blockouts and Refinements Changed, gather close pictures early; for single-part Reference stages, see [Models in parts: clay](parts-clay.md).

## Review references

Run `glopper show NAME --stage reference`, read the request, and open all pictures before `notes.md` or `--all`. Confirm `references-agree`, `generated-pictures-hold-up` and the Checks in every fitting technique guide:

- Pictures match the request; a self-consistent set missing the request fails.
- **Reference set** matches whole-asset Construction pictures, Construction and Study views are saved files, and **Body** and tags fit with none missing (missing tags hide tools).
- Start with closest, most-seen sides, then walk the part table: fail missing close sides, wrong-kind, dark or blurry Study views, missing parts, unclear joins or inconsistent guesses.
- Confirm `--file-info` (`glopper file PATH`) and `notes.md` match the pictures, roles and angles.

**Set Needs changes** when any fault (including wrong role or angle) would cause a wrong or invented shape, recording picture, place, error, clay effect, `notes.md` coverage, and smallest fix. **Set Done with notes** for harmless slips, writing the correction for the next maker; update `notes.md` whenever Reference next changes.

## Landmarks and matching

1. **Trace landmarks and inner lines.** Name firm points (nose tip, eye corners, paw tip, handle corner) and inner form lines—jaw, brow ridge or shadow, eye socket and slant, cheek, nose bridge, lips, nostril wings and openings, ear, solid-hair edge, rib cage, casing seam. Trace solid form, never hair strands or color, since an eyebrow line pulls the brow into a scowl. Landmarks can fit while forms between them fail.
2. **Match the camera.** Match angled pictures or **Unrelated views** renders with `glopper tool reference-overlay` (`--help` shows format). Mark 15 to 20 points across a face—with only 6, the camera hides misses. Set `"angle": [yaw, elevation]` when you roughly know the side: `reference-overlay` and `fit-to-marks` start there and, with 8+ points, refine the full camera including lens (fewer points or rough clay hold your angle and say so). Give `[yaw, elevation, roll, lens]` only to lock an exact camera.
   - **Add `"directions"` on straight edges:** box, building, furniture or machine edges along two or three directions find the camera before clay exists; left-to-right pairs on a face or animal add little.
   - **Turned parts:** mark only points on a part turning alone, omitting doubtful features.
   - **Traced inner lines:** lay over matched clay to inspect interior forms; if every line shifts together, camera, fit or pose is wrong, not clay. Under **Unrelated views**, use another individual's lines for curves only, comparing spans with `glopper tool shape-comparison`.
   - **What a match shows and misses:** a matched camera proves nothing about forms, and a clay fault pulls a point-only camera toward itself, hiding part of the error. Fix marks first when points and directions disagree, no camera fits, or the tool warns the camera is unreliable; if marks are right, a part is posed, clay differs, or the picture has no single true camera.
   - **One marks file for several tools:** works in `turnaround-sheet`, `picture-on-clay`, and `shape-comparison` (with `"base"` and `--yaw`).
3. **Pose is not shape.** When a photo's pose differs, compare part by part or on a posed copy—never bend the neutral model. Numbers show where to inspect; visual likeness governs.
