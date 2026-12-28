# Gather, match and review references

Any source works: photos, drawings, existing models or generated images. It takes two steps:

1. **Gather the pictures the model is made from.**
2. **Compare every generated or AI-edited one with real pictures.** These show how the thing really looks and works; the user's request still decides the design.

## Start from what the user wants

The asset's description opens with the user's request (`start.md`). Gather for that request, never the other way around. When things disagree, the first of these wins:

1. **The user's words and pictures,** the newest wish first. A picture they gave outranks every picture made from it.
2. **What they evidently mean:** what the asset is for, and the game or style they name.
3. **The maker's written choices** in reference `notes.md`, generated pictures included.
4. **Found references,** shipped games included.

A found reference that pulls the design away from the request is set aside, or used only for what it is good for; `notes.md` says which. When different readings of the request lead to clearly different models, ask the user before Blockout. Choose small things yourself and write them down.

## Choose the reference set

Choose one **Reference set** tag with `glopper set NAME --reference-set TAG` (required before Blockout approval) for the final **Construction** pictures that set the whole asset's proportions. One part with better pictures does not change it. If the set changes (such as loose photos turned into a turnaround), update the tag.

| Reference set | Line up | Measure | Watch out for | Conflict winner |
| --- | --- | --- | --- | --- |
| **Turnaround views** (`turnaround-views`) | Direct overlay (`glopper tool reference-overlay`) | 2+ straight views; planes between by eye | Exact pixel fit on generated sheets | Reference `notes.md` per size |
| **Angled views** (`angled-views`) | Match camera on firm landmarks | Outlines, once the camera fits | Depth from two nearly equal angles; pose read as shape | Clearest firm-landmark views |
| **Unrelated views** (`unrelated-views`) | Group by individual (similar age, frame) | Relative spans and curves (`glopper tool shape-comparison`) | Never aim for an average, a majority vote or one individual's outline; watch camera limits | Reference `notes.md` leads |
| **Single view** (`single-view`) | Overlay (match camera first if angled) | Visible outline, landmarks, inner lines and curves | Unseen sides and guessed depth | That picture; chosen guesses |

- **Turnaround views:** two or more straight views (front and side, front and back, or side and top) set matching sizes. On a generated sheet, trust a fault only when nearby angles agree.
- **Unrelated views:** keep only traits that still hold when any one individual is left out; this catches shared traits and gross faults, never exact likeness. `glopper tool turnaround-sheet --marks` (or `glopper tool reference-overlay`, ignoring where the outline lands) still gives side-by-side renders from matched cameras.
- **Single view:** most parts show one side only, so this set needs the most **Study** pictures. Where likeness depends on the unseen side, as with a close face, also settle front and side pictures of the design itself before Blockout, plus a back view for hair or fur with notes on how it runs. They are chosen guesses too; the tag stays `single-view` unless the whole asset's Construction set becomes a turnaround. If a clay review finds such views missing, return to Reference and add them.
- **Camera perspective:** nearer parts look larger. A slight turn adds body length to the outline, while a flat width turned away looks narrower. Note this beside each lead and allow for it when sizing.

## Step 1: Gather the pictures the model is made from

1. **Begin with the camera.** Write down which sides the player sees most and closest, such as the top of the head when the camera follows from above. Those need a real picture first.
2. **Then go through the parts one by one:** hands, boots, clothes, belt, bag, face and hair, or the hinges, handles and wheels of a machine. Which sides, joins and close detail do the **Construction** pictures really show? A crop shows no new side.

   What is missing gets **Study** pictures of real things from there: a hand from the back, the palm and the side; a boot from behind, the inside and the sole. Go inside what opens or moves up close, such as the upper teeth of a speaking mouth or the rim of an eye. Stylized and invented subjects need them too: a real boot shows how sole, seam and cuff go together, and the design keeps its own shapes. Small parts that are plain or hidden do not need a photo each.

   - **The same kind of thing:** hair of the same length and curl, a coat of the same cut, lit well enough to read.
   - **Sharp at the size you use it:** cut the detail out, enlarge it and look. If it breaks into blocks, find a better one.
   - **Plain views first:** standing or resting from the side, front and back, and one without clothes, hair, fur or leaves when there is one. Note moving or turned shots.

   Never refuse a user's picture for being too small. Tell them, and note what it settles and what is a guess.
3. **See how real games build it.** Look at how a shipped game of the same style and camera distance handled that part: talks and breakdowns by its studio or artists, pictures of its bare models, the game itself. See how large the clumps, folds or panels are, where each starts and ends, how they overlap, how much air is between them, and what is form or only painted. Photos from life show how the thing itself works, such as how a haircut gets shorter toward the neck. A game never changes what the user asked for, and its design is never copied.
4. **Label each image's use:**
   - **Vibe:** style and mood only; never sets proportions.
   - **Generation:** inputs passed to an image generator.
   - **Construction:** primary views the model is shaped from and validated against.
   - **Study:** real things, for how they look, are built and move. Never sets the design, its proportions or how far a joint goes.

   Save **Construction** and **Study** pictures as files, since web links can change unseen. Links are only for **Vibe**, footage and further looking: pass each to `glopper hand-in` as a plain address (such as `https://...`, never to `glopper live`) and name what it is for in `notes.md`.
5. **Commit to one design, or group comparable individuals.**
   - *Designed subjects* (including invented creatures): commit to one design before Blockout and put different designs in **Vibe**. Leave only small conflicts to `notes.md` while remaining views cover every requested feature (crop or replace bad views).
   - *Natural subjects* (**Unrelated views**): group comparable individuals of similar age and frame (estimated by eye is fine if noted). Matching time, place or markings suggest one individual; when unsure, count them as one and say so. Name leads for big proportions first (for an animal: head size, body length, limbs or fins, torso depth, widths, tail), then smaller features.
6. **Solve odd or impossible details,** also in the user's pictures (like a strap that swaps sides partway across), and say how to shape them. A construction you invent for this, such as a hidden seam, needs a real picture too.
7. **Existing 3D models and scans.** Render needed views: exact if this design, anatomy or structure only if another subject. `making.md` covers changing an existing model ("Changing an existing asset") and reshaping a licensed one in Blockout.
8. **Track true sources.** Crops, mirrors, views cut from one sheet, and several shots of one individual each count as one source.
9. **Show it moving.** For anything that bends or turns, add a few **Study** pictures of its most extreme movements, such as an animal at full stretch and drawn together. They give ideas for poses in later stages, set no limits, and need not show every joint.
10. **Write chosen guesses.** For unseen sides, depths or joins needed for the asset's volumes and joins (tiny hidden details can wait), write one chosen shape a modeler can follow. Size it against something visible (such as "nose sticks out half an eye width"), note what mirrors the visible side, and name the **Study** picture it leans on. A guess alone is enough only for what is simple or never seen. Chosen sizes must fit each other and the visible outline (never size an inner part thicker than what wraps it, or shift heights off the picture).

    Easily left open: how deep a face's features sit and the back of its head, a body's chest, belly and seat, and widths in unrelated views.
11. **Once step 2 is done too, hand in the images and reference `notes.md`.** Rejected drafts stay out. In one `notes.md` beside the images, write:
    - first, the role of every picture, and the camera angle of every view reviewers compare against (estimated by eye is enough). Reviewers look these up alone first;
    - a short table with a row for each distinct part, so a gap shows at a glance;
    - conflicts, leads, what each web link is for, and lengths, naming both endpoints so someone else can measure the same span.

    | Part | Construction pictures | Study pictures | Still a guess |
    | --- | --- | --- | --- |
    | Boots | `front.png`: front, outside | `boot-back.jpg`, `boot-sole.jpg` | Heel as high as the toe cap |

    Run `glopper hand-in --stage reference`, passing the image files, any plain web addresses, `--attachments notes.md`, and the tools and sources of each image with `--file-info` ("unknown" is fine when nobody knows what made a picture the user gave). Pictures of one part go here too; never give a part its own Reference stage, or its later steps would list only those pictures without the whole asset's proportion views.

    To add or change a picture or an approved guess later, update `notes.md` first and hand in all Reference files again. Re-approving Reference marks every approved Blockout (and then Refinement) "Changed" for re-approval (`start.md`), so gather close pictures before Blockout where you can.

### Generating images

Use your own image tools if your current plan includes them; otherwise gather photos, drawings or models, or draw views in code, unless the user picks another generator.

- Request all needed angles in the first prompt so views stay consistent.
- When editing an image, attach it and describe only the single change in one or two sentences; for retries, return to the original so errors do not add up.
- **Use the subject's own left and right, never the picture's.** From the front, their left is on our right; from behind, on our left; facing our left shows their left side, and facing our right their right side. This goes for prompting and for tracing one-sided features.

## Step 2: Compare generated pictures with real ones

A generated picture can look convincing and still show something nobody can build. This goes for every generated or AI-edited picture the model is shaped from, and for generated surfaces in Materials.

1. **Put each one beside real pictures** of the same kind of thing, from the same side and at the same size, part by part. For something invented, take the closest real thing for each of its parts, such as hide, horn or hinge. Save the pairs as pictures without comments on them.
2. **Say in plain words what looks off.** Look for:
   - **Painted detail:** fine strands or lines everywhere, with no form a surface could follow.
   - **Loose ends:** locks, folds or straps begin or end nowhere, merge into each other, or change sides on the way.
   - **A repeating pattern:** the same curl, fold or plate again and again.
   - **Views that disagree:** different numbers, sizes or flow of the same parts from each side.
3. **Compare sizes as well as looks.** Measure the outline against the lengths in `notes.md`, such as how wide the hair is. Where they differ, write down which one counts.

   Front and side views made from the user's angled picture, as for a close face, must together give that picture again:
   - The far eyebrow or eye must not show in the side view, or it is not a true side view.
   - Bring all three to the same height from the eyes to the chin.
   - Measure eyes, nose tip, lips and chin from the middle between the ears: how far sideways in the front view (toward the side the face looks to in the user's picture), and how far forward in the side view.
   - With the head turned by an angle (estimated by eye is enough to start), each point lands at *sideways × cos(angle) + forward × sin(angle)*. Where the user's picture differs, it wins: correct the width or depth in `notes.md`.
4. **Do something about it.** A picture with such a fault, or one that looks worse or harder to build than the real ones, is no **Construction** view of that part. Fix it, replace it, or use it for the mass only and write the rest down as chosen guesses. A picture the user gave stays, whatever its faults.
5. **Hand in the comparison.** Attach the pairs and write in `notes.md` for each generated picture what looked off, what you did, and what it may be used for, part by part, such as the widths of the face but only the mass of the hair. Then record `generated-pictures-hold-up` with the pairs as evidence. Without generated pictures, the result says so in one line.

## Review references

Start with `--fresh` (`start.md`), read the user's request, and open all handed-in pictures before reading reference `notes.md` or running `glopper show` without `--fresh`, then confirm `references-agree` and `generated-pictures-hold-up` (`glopper validation ID`):

- Do the pictures show what the user asked for ("Start from what the user wants")? A set that agrees with itself but misses the request needs changes.
- Does the **Reference set** tag fit the **Construction** pictures governing whole-asset proportions, are they saved files (never links), and do they meet that set's rules?
- Begin with the sides the player sees most and closest, then go down the table of parts and open its pictures. A side seen close needs changes when no picture shows it, or only one of another kind of thing, too dark or too blurred at that size. Is a distinct part missing? Can a maker tell at every join, opening and fitting what connects to what, and how, invented ones included?
- Are guesses chosen, believable, concrete enough to model from, and consistent with each other and the visible outline?
- Compare every crop, generated or edited view against user originals (crops match, user wins), and trace one-sided features by the subject's own left and right. Look at hair and neck in an angled original too, since front and side outlines do not settle the shape between them.
- Do step 2 yourself, sizes included, before you read what the maker found. Follow a few locks, folds or straps from start to end, then find them in the next view. No real picture beside it, or a fault nobody dealt with, needs changes, however good the whole looks.
- Does a model that moves have any pictures of extreme movement? Never fail a set because one joint or pose is not shown.
- Do the tools and sources of each file (`glopper file PATH`) and reference `notes.md` match the pictures? A wrong role or description, or a camera angle that is clearly off, is a fault, never a guess; setting a picture aside on purpose is fine unless too little remains.

Require changes when a fault would make a maker model the wrong shape or invent one; minor slips go in the review text. For each fault, record picture, place, error, effect on the clay, whether `notes.md` covers it, and smallest fix. After a revision, inspect new pictures first, then confirm that every fault named in earlier reviews is gone.

## Landmarks and matching

1. **Trace landmarks and inner lines.** Name firm points (such as nose tip, eye corners, paw tip or handle corner) and inner lines (jaw, brow, eye socket and slant, cheek, nose bridge, lips, nostril wings, ear, hairline, rib cage or casing seam). Landmarks can all fit while the forms between them fail.
2. **Match the camera.** For any angled picture (or side-by-side renders under **Unrelated views**), match the camera with `glopper tool reference-overlay` (run `--help` for the marks file format and steps) or any other camera matching.
   - **Add `"directions"` whenever the picture has straight edges:** use the edges of boxes, buildings, furniture or machines along two or three directions. They find the camera angle without the clay, even before any exists. Left-to-right pairs on a face or animal (such as both eyes) run along one direction only, so they add little to points.
   - **Turned parts:** when one part turns on its own (such as a head), mark only points on that part, and leave doubtful features out.
   - **Traced inner lines:** lay them over the matched clay to inspect interior forms. If every line shifts the same way, the camera, fit or pose is wrong, not the clay. Under **Unrelated views**, use another individual's lines for curves, never placement, and compare widths at the same distance between two firm points (such as the eyes) with `glopper tool shape-comparison`.
   - **What a match does and does not show:** a matched camera says nothing about the forms, and a fault in the clay pulls a point-only camera toward itself, hiding part of the error. When points and direction lines disagree, no single camera fits, or the tool warns that the camera is unreliable, fix the marks first (under **Unrelated views**, another individual will not fit cleanly). If they are right, a part is posed, the clay differs from the picture, or the picture was not drawn from one true camera.
   - **One marks file for several tools:** it also works in `glopper tool turnaround-sheet`, `glopper tool picture-on-clay` and `glopper tool depth-map`, and in `glopper tool shape-comparison` once you add `"base"` and pass `--yaw`. The tools say when one view of a picture needs a marks file of its own.
3. **Pose is not shape.** When a photo's pose differs from the model's, fit and compare part by part or on a posed copy. Never bend the neutral model to match a photo. Numbers show where to inspect; visual likeness governs.
