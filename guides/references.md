# Gather, match and review references

Any source works: photos, drawings, existing models or generated images.

## Choose the reference set

Choose one **Reference set** tag with `glopper set NAME --reference-set TAG` (required before Blockout approval) for the final **Construction** pictures that set the whole asset's proportions. One part with better pictures does not change it. If the set changes (such as loose photos turned into a turnaround, or a design picture for an invented creature), update the tag.

| Reference set | Line up | Measure | Watch out for | Conflict winner |
| --- | --- | --- | --- | --- |
| **Turnaround views** (`turnaround-views`) | Direct overlay (`glopper tool reference-overlay`) | 2+ straight views; planes between by eye | Exact pixel fit on generated sheets | Reference `notes.md` per size |
| **Angled views** (`angled-views`) | Match camera on firm landmarks | Outlines, once the camera fits | Depth from two nearly equal angles; pose read as shape | Clearest firm-landmark views |
| **Unrelated views** (`unrelated-views`) | Group by individual (similar age, frame) | Relative spans and curves (`glopper tool shape-comparison`) | Never aim for an average, a majority vote or one individual's outline; watch camera limits | Reference `notes.md` leads |
| **Single view** (`single-view`) | Overlay (match camera first if angled) | Visible outline, landmarks, inner lines and curves | Unseen sides and guessed depth | That picture; chosen guesses |

- **Turnaround views:** two or more straight views (front and side, front and back, or side and top) set matching sizes. On a generated sheet, trust a fault only when nearby angles agree.
- **Unrelated views:** keep only traits that still hold when any one individual is left out; this catches shared traits and gross faults, never exact likeness. You can still use `glopper tool turnaround-sheet --marks` (or `glopper tool reference-overlay`, ignoring where the outline overlay lands) for side-by-side renders from matched cameras.
- **Single view:** when the camera comes close to a part from unseen sides (such as a close face), written guesses are not enough. Settle front and side pictures before Blockout (any source works), plus a back view for hair or fur with notes on how locks or fur run (such as from crown to nape, around ears, or from a parting or growth line). They must match the user's picture, which still wins, and are reviewed like any chosen guess; the tag stays `single-view` unless the whole asset's Construction set becomes a turnaround. If a clay review finds such views missing, return to Reference and add them.
- **Camera perspective:** nearer parts look larger. A slight turn adds body length to the outline so it looks wider, while a flat width turned away looks narrower. Note such limits beside each lead and allow for narrowing when sizing.

## Gather images

1. **Cover parts and joins.** Collect sharp views for each distinct part, showing joins, openings and fittings, plus a bare view without clothes, hair, fur or leaves when available. Prefer plain standing or resting side, front and back views over motion shots (moving or turned shots are fine when noted). Never refuse a supplied picture that is too small for how close the camera gets; tell the user and note what it settles and what is a guess.
2. **Label each image's use:**
   - **Vibe:** style and mood only; never sets proportions.
   - **Generation:** inputs passed to an image generator.
   - **Construction:** primary views the model is shaped from and validated against.
   Save **Construction** pictures as files. Web links can change unseen, so use them only for **Vibe**, footage and further looking: pass each link to `glopper hand-in` as a plain address (such as `https://...`, never to `glopper live`) and name what it is for in `notes.md`.
3. **Commit to one design, or group comparable individuals.**
   - *Designed subjects* (including invented creatures): commit to one design before Blockout and put different designs in **Vibe**. Leave only small conflicts to `notes.md` while remaining views cover every requested feature (crop or replace bad views).
   - *Natural subjects* (**Unrelated views**): group comparable individuals of similar age and frame (matching time, place or markings suggest one; when unsure, count them as one and say so; estimating age by eye is fine if noted). Name leads for big proportions first (for an animal: head size, body length, limbs or fins, torso depth, widths, tail; the same idea for a plant), then smaller features.
4. **User originals win.** A user-supplied picture outranks every picture made from it. Note any odd or impossible detail (like a strap that swaps sides partway across, or a part ending in nothing) and say how to shape it.
5. **Existing 3D models and scans.** Render needed views: exact if this design (to change an existing model, attach a copy; see "Changing an existing asset" in `making.md`), anatomy or structure only if another subject (using a sound licensed model as a starting base to reshape in Blockout is covered in `making.md`).
6. **Track true sources.** Crops, mirrors, views cut from one sheet, and several shots of one individual each count as one source.
7. **Write chosen guesses.** For unseen sides, depths or joins needed for the asset's volumes and joins (tiny hidden details can wait), write one chosen shape a modeler can follow, sized against something visible (such as "nose sticks out half an eye width") and noting what mirrors the visible side. Chosen sizes must fit each other and the visible outline (never size an inner part thicker than what wraps it, or shift heights off the picture). To revise an approved guess later, update it in the reference `notes.md` first and hand in Reference again for review.

   Examples of what is easily left open: in a single view, a face's brow, nose, lips, chin and back of the head with hair; a body's chest, back, belly, seat and backs of clothes; or the back of a machine or animal. In unrelated views without straight front, back or top shots, widths are easily left open.
8. **Hand in the images and reference `notes.md`.** In one `notes.md` beside the images, start with the role of every picture and the camera angle of every view reviewers compare against (reviewers look those up alone first; an angle estimated by eye is enough, and pictures or links used only for **Vibe**, footage or further looking need no angle), then give conflicts, leads, guesses, web link descriptions and written lengths (naming both endpoints so someone else can measure the same span). Run `glopper hand-in --stage reference`, passing the image files, any plain web addresses, `--attachments notes.md`, and the tools and sources of each image with `--file-info`. Extra pictures of one part (such as a hand) go here too, naming the part in `notes.md`; never give a part its own Reference stage, or its later steps would list only those pictures without the whole asset's proportion views.

   To add or change a picture or `notes.md` later, hand in all Reference files again. Re-approving Reference marks every approved Blockout (and then Refinement) "Changed" for re-approval (`start.md`), so gather close pictures before Blockout where you can.

## See how real games build it

For hair, fur, cloth, faces and how much detail a style carries, look at how a shipped game of the same style and camera distance made it, before you choose or generate a picture of that part. Good sources are talks and breakdowns by its studio or artists, pictures of its bare models, and the game itself. Link them as **Vibe** or further looking and never copy the design. See how large the clumps or folds are, where each one starts and ends, how they overlap, how much air lies between them, and what is form and what is only painted.

Then hold any generated picture of that part against it. A picture can look rich and still show something nobody can build:

- **Painted strands:** fine lines everywhere, with no clumps a surface could follow.
- **Loose locks:** they begin or end nowhere, merge into each other, or change sides on the way.
- **A repeating pattern:** the same curl, fold or tuft again and again.
- **Views that disagree:** another number, size or flow of clumps from each side.

Such a picture is no **Construction** view of that part. Make or find another, or use it for the mass only and write the flow and the clumps down as chosen guesses.

## Generating images

Use your own image tools if your current plan includes them; otherwise gather photos, drawings or models, or draw views in code, unless the user picks another generator.

- Request all needed angles in the first prompt so views stay consistent.
- When editing an image, attach it directly and describe only the single change in one or two sentences; for retries, return to the original so errors do not compound.
- **Use the subject's own left and right, never the picture's.** From the front, their left is on our right; from behind, on our left; facing our left shows their left side, and facing our right shows their right side. Use this when prompting and tracing one-sided features across views.

## Review references

Start with `--fresh` (`start.md`) and open all handed-in pictures before reading reference `notes.md` or running `glopper show` without `--fresh`, then confirm `references-agree` (`glopper validation references-agree`):

- Does the **Reference set** tag fit the **Construction** pictures governing whole-asset proportions, are they saved files (never links), and do they meet that set's rules?
- Are guesses chosen, believable, concrete enough to model from, and consistent with each other and the visible outline?
- Inspect joins, openings and fittings up close: can a maker tell what connects to what, and how?
- Compare every crop, generated or edited view against user originals (crops match, user wins), trace one-sided features by the subject's own left and right, and compare generated real subjects with real photos.
- When front and side views were made from a user's angled picture (such as for a close-up face), confirm them together against that picture: take widths from the front view and depths from the side view, turn them to the angle of the user's picture, and compare. If the far eyebrow or eye shows in the side view, it is not a true side view. Front and side outlines also do not settle the shape between them, so hair and neck still need a look at the user's picture.
- Look at hair, fur, cloth and faces up close in every view, and hold them against a shipped game of the same style ("See how real games build it"). Follow a few locks or folds from start to end, then find the same ones in the next view. Painted strands, loose locks, a repeating pattern or views that disagree need changes, however good the whole looks.
- Do the tools and sources of each file (`glopper file PATH`) and reference `notes.md` (roles, camera angles, conflicts, leads, guesses) match the pictures? A wrong role or description, or a camera angle that is clearly off, is a fault, never a guess; setting a picture aside on purpose is fine unless too little remains.

Require changes when a fault would make a maker model the wrong shape or invent one; put minor slips in review text. For each fault, record picture, place, error, clay impact, whether reference `notes.md` covers it, and smallest fix. After a revision, inspect new pictures first, then read earlier reviews and confirm every named fault is gone.

## Landmarks and matching

1. **Trace landmarks and inner lines.** Name firm points (such as nose tip, eye corners, paw tip, trunk fork or handle corner) and inner lines (jaw, brow, eye socket and slant, cheek, nose bridge, lips, nostril wings, ear, hairline, rib cage, paw pad, bark fork or casing seam). Landmarks can all fit while the forms and lines between them fail.
2. **Match the camera.** For any angled picture (or side-by-side renders under **Unrelated views**), match the camera with `glopper tool reference-overlay` (run `--help` for the marks file format and steps) or any other camera matching.
   - **Add `"directions"` whenever the picture has straight edges:** use the edges of boxes, buildings, furniture or machines along two or three directions. They find the camera angle without relying on the clay, and work even before any clay exists. Left-to-right pairs on a face or animal (such as both eyes) run along one direction only, so they cannot find a camera and add little to points.
   - **Turned parts:** when one part turns on its own (such as a head), mark only points on that part so the match fits that part cleanly, and leave doubtful features out.
   - **Traced inner lines:** pass traced inner lines over the matched clay to inspect interior forms. If every traced line shifts the same way, the camera, fit or pose is wrong, not the clay. Under **Unrelated views**, lines from another individual will not land on correct clay: use them for curves, never placement, and compare widths at the same distance between two firm points (such as the eyes) with `glopper tool shape-comparison`.
   - **What a match does and does not show:** a matched camera says nothing about the forms, and a fault in the clay pulls a point-only camera toward itself, hiding part of the error. When points and direction lines disagree (or no single camera fits), inspect the marks first (under **Unrelated views**, another individual will not fit cleanly); if the marks are right, a part is posed, the clay differs from the picture, or the picture was not drawn from one true camera. When the tool warns that the camera is unreliable, fix the marks before relying on the overlay. The same marks file works directly in `glopper tool turnaround-sheet`, `glopper tool picture-on-clay` and `glopper tool depth-map`, and in `glopper tool shape-comparison` once you add `"base"` to the file and pass `--yaw` (listing a multi-view picture once per view works in turnaround sheet, reference overlay and picture on clay, while depth map, shape comparison, zooming in on one view, or tracing its inner lines need one marks file per view).
3. **Pose is not shape.** When a photo's pose differs from the model's, fit and compare part by part or on a posed copy. Never bend the neutral model to match a photo. Numbers show where to inspect; visual likeness governs.
