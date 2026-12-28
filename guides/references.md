# Gather, match and review references

Any source works: photos, drawings, existing models or generated images. It takes two steps:

1. **Gather the pictures the model is made from.**
2. **If any of them is generated or AI-edited, compare it with real pictures.** They are the ground truth for how the thing really looks and works. The user's request still decides the design.

## Start from what the user wants

The asset's description opens with the user's request (`start.md`). Gather for that request, never the other way around. When things disagree, the first of these wins:

1. **The user's words and pictures,** the newest wish first. A picture they gave outranks every picture made from it.
2. **What they evidently mean:** what the asset is for, and the game or style they name.
3. **The maker's written choices** in reference `notes.md`, generated pictures included.
4. **Found references,** shipped games included.

A found reference that pulls the design away from the request is set aside, or used only for what it is good for; `notes.md` says which. When the request is unclear and different readings lead to clearly different models, ask the user before Blockout. Choose small things yourself and write them down.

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
- **Single view:** most parts show one side only, so this set needs the most **Study** pictures ("Go through the parts one by one"). Where likeness depends on the unseen side, as with a close face, also settle front and side pictures of the design itself before Blockout (any source works), plus a back view for hair or fur with notes on how it runs. They must match the user's picture, which still wins, and are reviewed like any chosen guess; the tag stays `single-view` unless the whole asset's Construction set becomes a turnaround. If a clay review finds such views missing, return to Reference and add them.
- **Camera perspective:** nearer parts look larger. A slight turn adds body length to the outline so it looks wider, while a flat width turned away looks narrower. Note such limits beside each lead and allow for narrowing when sizing.

## Step 1: Gather the pictures the model is made from

1. **Go through the parts one by one:** hands, boots, clothes, belt, bag, face and hair, or the hinges, handles and wheels of a machine. For each, ask which sides, joins and close detail the **Construction** pictures really show at the closest camera distance. A crop shows no new side.

   What is missing gets **Study** pictures of the closest real thing from those sides: a hand from the back, the palm and the side; a boot from behind, the inside and the sole; the back of such a coat. Stylized and invented subjects need them too. A real boot shows how sole, seam and cuff go together, and the design keeps its own shapes. Small parts that are plain or hidden do not need a photo each.

   Add a bare view without clothes, hair, fur or leaves when available. Prefer plain standing or resting side, front and back views over motion shots (moving or turned shots are fine when noted). Never refuse a supplied picture that is too small for how close the camera gets; tell the user and note what it settles and what is a guess.
2. **See how real games build it.** Look at how a shipped game of the same style and camera distance handled that part. Good sources are talks and breakdowns by its studio or artists, pictures of its bare models, and the game itself. See how large the clumps, folds or panels are, where each one starts and ends, how they overlap, how much air lies between them, and what is form and what is only painted. A game shows how something can be built and how good it can look, while photos from life show how the thing itself works, such as how a haircut gets shorter toward the neck. A game never changes what the user asked for, and its design is never copied.
3. **Label each image's use:**
   - **Vibe:** style and mood only; never sets proportions.
   - **Generation:** inputs passed to an image generator.
   - **Construction:** primary views the model is shaped from and validated against.
   - **Study:** real things to learn from: how they look, how they are built and how they move. Never sets the design, its proportions or how far a joint goes.
   Save **Construction** and **Study** pictures as files. Web links can change unseen, so use them only for **Vibe**, footage and further looking: pass each link to `glopper hand-in` as a plain address (such as `https://...`, never to `glopper live`) and name what it is for in `notes.md`.
4. **Commit to one design, or group comparable individuals.**
   - *Designed subjects* (including invented creatures): commit to one design before Blockout and put different designs in **Vibe**. Leave only small conflicts to `notes.md` while remaining views cover every requested feature (crop or replace bad views).
   - *Natural subjects* (**Unrelated views**): group comparable individuals of similar age and frame (matching time, place or markings suggest one; when unsure, count them as one and say so; estimating age by eye is fine if noted). Name leads for big proportions first (for an animal: head size, body length, limbs or fins, torso depth, widths, tail; the same idea for a plant), then smaller features.
5. **Note odd or impossible details,** also in the user's pictures (like a strap that swaps sides partway across, or a part ending in nothing), and say how to shape them.
6. **Existing 3D models and scans.** Render needed views: exact if this design (to change an existing model, attach a copy; see "Changing an existing asset" in `making.md`), anatomy or structure only if another subject (using a sound licensed model as a starting base to reshape in Blockout is covered in `making.md`).
7. **Track true sources.** Crops, mirrors, views cut from one sheet, and several shots of one individual each count as one source.
8. **Show it moving.** For anything that bends or turns, add a few **Study** pictures of its most extreme movements, such as an animal at full stretch and drawn together, or a machine with every arm out. They give ideas for poses in later stages and show what such a movement looks like. They set no limits, and nobody has to show every joint.
9. **Write chosen guesses.** For unseen sides, depths or joins needed for the asset's volumes and joins (tiny hidden details can wait), write one chosen shape a modeler can follow. Size it against something visible (such as "nose sticks out half an eye width"), note what mirrors the visible side, and name the **Study** picture it leans on. A guess alone is enough only for what is simple or never seen. Chosen sizes must fit each other and the visible outline (never size an inner part thicker than what wraps it, or shift heights off the picture). To revise an approved guess later, update it in the reference `notes.md` first and hand in Reference again for review.

   Easily left open: how deep a face's features sit and the back of its head, a body's chest, belly and seat, and widths in unrelated views without straight front, back or top shots.
10. **Once step 2 is done too, hand in the images and reference `notes.md`.** In one `notes.md` beside the images, start with the role of every picture and the camera angle of every view reviewers compare against (reviewers look those up alone first; an angle estimated by eye is enough, and pictures or links used only for **Vibe**, **Study**, footage or further looking need no angle), then add one short table with a row for each distinct part, so a gap shows at a glance, and give conflicts, leads, web link descriptions and written lengths (naming both endpoints so someone else can measure the same span). The table looks like this:

    | Part | Construction pictures | Study pictures | Still a guess |
    | --- | --- | --- | --- |
    | Boots | `front.png`: front, outside | `boot-back.jpg`, `boot-sole.jpg` | Heel as high as the toe cap |

    Run `glopper hand-in --stage reference`, passing the image files, any plain web addresses, `--attachments notes.md`, and the tools and sources of each image with `--file-info` ("unknown" is fine when nobody knows what made a picture the user gave). Pictures of one part go here too; never give a part its own Reference stage, or its later steps would list only those pictures without the whole asset's proportion views.

    To add or change a picture or `notes.md` later, hand in all Reference files again. Re-approving Reference marks every approved Blockout (and then Refinement) "Changed" for re-approval (`start.md`), so gather close pictures before Blockout where you can.

### Generating images

Use your own image tools if your current plan includes them; otherwise gather photos, drawings or models, or draw views in code, unless the user picks another generator.

- Have the **Study** pictures of the same side ready first, for step 2.
- Request all needed angles in the first prompt so views stay consistent.
- When editing an image, attach it directly and describe only the single change in one or two sentences; for retries, return to the original so errors do not compound.
- **Use the subject's own left and right, never the picture's.** From the front, their left is on our right; from behind, on our left; facing our left shows their left side, and facing our right shows their right side. Use this when prompting and tracing one-sided features across views.

## Step 2: Compare generated pictures with real ones

A generated picture can look convincing and still show something that does not exist or that nobody can build. So this goes for every generated or AI-edited picture the model is shaped from, whatever it shows, and for generated surfaces in Materials too.

1. **Put each one beside real pictures** of the same thing from the same side, at the same size, part by part: hair, hands, boots, face. These are the **Study** pictures from step 1; for something invented, the closest real thing for each of its parts, such as hide, horn or hinge. Save the pairs as pictures without comments on them.
2. **Say in plain words what looks off.** Look for:
   - **Painted detail:** fine strands or lines everywhere, with no form a surface could follow.
   - **Loose ends:** locks, folds or straps begin or end nowhere, merge into each other, or change sides on the way.
   - **A repeating pattern:** the same curl, fold or plate again and again.
   - **Views that disagree:** different numbers, sizes or flow of the same parts from each side.
3. **Hold front and side views against the user's angled picture** when they were made from it, such as for a close-up face. The far eyebrow or eye must not show in the side view; if it does, it is not a true side view. Then see whether both views together give the user's picture:
   - Bring all three to the same size, so that the height from the eyes to the chin is equal.
   - Measure from the middle between the ears. The front view gives how far each eye, the nose tip, the lips and the chin sit to the side, and the side view how far forward. Count both toward the side the face looks to in the user's picture.
   - With the head turned by an angle, each point lands at *sideways × cos(angle) + forward × sin(angle)* from the middle between the ears. An angle estimated by eye is enough to start.
   - Compare that with the user's picture. Where they differ, the user's picture wins: write the corrected width or depth in `notes.md`.
4. **Do something about it.** A picture with such a fault, or one that looks worse or harder to build than the real ones, is no **Construction** view of that part. Fix it, replace it, or use it for the mass only and write the rest down as chosen guesses. A picture the user gave stays, whatever its faults; say how to shape them.
5. **Hand in the comparison.** Attach the pairs and write in `notes.md` for each generated picture what looked off, what you did, and what it may be used for, part by part. One picture can be right for the widths of a face and only good for the mass of its hair. Then record `generated-pictures-hold-up` with the pairs as evidence. Without generated pictures, the result says so in one line.

## Review references

Start with `--fresh` (`start.md`), read the user's request, and open all handed-in pictures before reading reference `notes.md` or running `glopper show` without `--fresh`, then confirm `references-agree` and `generated-pictures-hold-up` (`glopper validation ID`):

- Do the pictures show what the user asked for ("Start from what the user wants")? A set that agrees with itself but misses the request needs changes.
- Does the **Reference set** tag fit the **Construction** pictures governing whole-asset proportions, are they saved files (never links), and do they meet that set's rules?
- Are guesses chosen, believable, concrete enough to model from, and consistent with each other and the visible outline?
- Go down the table of parts and open its pictures. A part the camera comes close to, with sides no picture shows and no **Study** picture for them, needs changes; small parts that are plain or hidden do not. Is a distinct part missing from the table? Can a maker tell at every join, opening and fitting what connects to what, and how?
- Compare every crop, generated or edited view against user originals (crops match, user wins), and trace one-sided features by the subject's own left and right.
- Front and side outlines do not settle the shape between them, so where they were made from a user's angled picture, hair and neck still need a look at that picture.
- Do step 2 yourself for every generated or AI-edited picture, before you read what the maker found. Follow a few locks, folds or straps from start to end, then find the same ones in the next view. No real picture beside it, or a fault nobody dealt with, needs changes, however good the whole looks.
- Does a model that moves have pictures of extreme movement? Ask for some when there are none at all; never fail a set because one joint or pose is not shown.
- Do the tools and sources of each file (`glopper file PATH`) and reference `notes.md` (roles, camera angles, table of parts, conflicts, leads, guesses) match the pictures? A wrong role or description, or a camera angle that is clearly off, is a fault, never a guess; setting a picture aside on purpose is fine unless too little remains.

Require changes when a fault would make a maker model the wrong shape or invent one; put minor slips in review text. For each fault, record picture, place, error, clay impact, whether reference `notes.md` covers it, and smallest fix. After a revision, inspect new pictures first, then read earlier reviews and confirm every named fault is gone.

## Landmarks and matching

1. **Trace landmarks and inner lines.** Name firm points (such as nose tip, eye corners, paw tip, trunk fork or handle corner) and inner lines (jaw, brow, eye socket and slant, cheek, nose bridge, lips, nostril wings, ear, hairline, rib cage, paw pad, bark fork or casing seam). Landmarks can all fit while the forms and lines between them fail.
2. **Match the camera.** For any angled picture (or side-by-side renders under **Unrelated views**), match the camera with `glopper tool reference-overlay` (run `--help` for the marks file format and steps) or any other camera matching.
   - **Add `"directions"` whenever the picture has straight edges:** use the edges of boxes, buildings, furniture or machines along two or three directions. They find the camera angle without relying on the clay, and work even before any clay exists. Left-to-right pairs on a face or animal (such as both eyes) run along one direction only, so they cannot find a camera and add little to points.
   - **Turned parts:** when one part turns on its own (such as a head), mark only points on that part so the match fits that part cleanly, and leave doubtful features out.
   - **Traced inner lines:** pass traced inner lines over the matched clay to inspect interior forms. If every traced line shifts the same way, the camera, fit or pose is wrong, not the clay. Under **Unrelated views**, lines from another individual will not land on correct clay: use them for curves, never placement, and compare widths at the same distance between two firm points (such as the eyes) with `glopper tool shape-comparison`.
   - **What a match does and does not show:** a matched camera says nothing about the forms, and a fault in the clay pulls a point-only camera toward itself, hiding part of the error. When points and direction lines disagree (or no single camera fits), inspect the marks first (under **Unrelated views**, another individual will not fit cleanly); if the marks are right, a part is posed, the clay differs from the picture, or the picture was not drawn from one true camera. When the tool warns that the camera is unreliable, fix the marks before relying on the overlay. The same marks file works directly in `glopper tool turnaround-sheet`, `glopper tool picture-on-clay` and `glopper tool depth-map`, and in `glopper tool shape-comparison` once you add `"base"` to the file and pass `--yaw` (listing a multi-view picture once per view works in turnaround sheet, reference overlay and picture on clay, while depth map, shape comparison, zooming in on one view, or tracing its inner lines need one marks file per view).
3. **Pose is not shape.** When a photo's pose differs from the model's, fit and compare part by part or on a posed copy. Never bend the neutral model to match a photo. Numbers show where to inspect; visual likeness governs.
