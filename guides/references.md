# Gather, match and review references

Read `start.md` (`glopper guide models/start`) first. Any source works: photos, drawings, existing models or generated images. Follow this order:

1. **Read the user's request and the camera.**
2. **Gather the Construction pictures the model is made from** and choose the **Reference set**.
3. **Go through the parts one by one** for real **Study** pictures, shipped games, extreme movement and chosen guesses.
4. **If any picture is generated or AI-edited, compare it with real pictures** and fix or narrow what fails.
5. **Write `notes.md`, attach everything and ask for a review.**

## 1. The user's request and the camera

The asset's description opens with the user's request (`start.md`). Gather for that request, never the reverse. When sources disagree, the first wins:

1. **The user's words and pictures,** newest wish first; a user picture outranks any picture made from it.
2. **What they evidently mean:** what the asset is for, and the game or style named.
3. **The maker's written choices** in reference `notes.md`, generated pictures included.
4. **Found references,** shipped games included.

Set aside any found reference that pulls away from the request, or use it only where it helps (`notes.md` says which). Ask the user before Blockout when different readings lead to clearly different models; decide small things yourself and write them down.

**Start with the camera.** Note which sides the player sees most and closest (such as the top of the head when the camera follows from above). Those sides need a real picture first.

## 2. The pictures the model is made from

### Picture uses

Label every image's role:

- **Construction:** primary views the model is shaped from and validated against.
- **Study:** real things, for how they look, are built and move. Never sets the design, its proportions or how far a joint goes.
- **Vibe:** style and mood only; never sets proportions.
- **Generation:** inputs passed to an image generator.

Save **Construction** and **Study** pictures as files, since web links can change without notice. Use links only for **Vibe**, footage and further looking: attach each link as a plain address (such as `https://...`) and note its purpose in `notes.md`.

### Choose the Reference set

Pick one **Reference set** with `glopper set NAME --models/reference-set CHOICE` (required before Blockout can be Done) to match the final **Construction** pictures governing whole-asset proportions. One part with better pictures does not change it; update the choice if the whole set changes (such as loose photos turned into a turnaround).

| Reference set | Line up | Measure | Watch out for | Conflict winner |
| --- | --- | --- | --- | --- |
| **Turnaround views** (`turnaround-views`) | Direct overlay (`glopper tool reference-overlay`) | 2+ straight views; planes between by eye | Exact pixel fit on generated sheets | Reference `notes.md` per size |
| **Angled views** (`angled-views`) | Match camera on firm landmarks | Outlines, once the camera fits | Depth from two nearly equal angles; pose read as shape | Clearest firm-landmark views |
| **Unrelated views** (`unrelated-views`) | Group by individual (similar age, frame) | Relative spans and curves (`glopper tool shape-comparison`) | Never aim for an average, a majority vote or one individual's outline; watch camera limits | Reference `notes.md` leads |
| **Single view** (`single-view`) | Overlay on that picture and every front or side view made for it | Visible outline, landmarks, inner lines and curves; depth from the side view | Fitting only the main picture; unseen sides | That picture; then the side view for depth; chosen guesses |

- **Turnaround views:** two or more straight views (front and side, front and back, or side and top) set matching sizes. On a generated sheet, trust a fault only when nearby angles agree.
- **Unrelated views:** keep only traits holding when any one individual is left out; this catches shared traits and gross faults, never exact likeness. `glopper tool turnaround-sheet --marks` (or `glopper tool reference-overlay`, ignoring outline fit) gives side-by-side renders from matched cameras. Skip `glopper tool fit-to-marks` (it copies one individual's outline); shape to the leads in `notes.md`.
- **Single view:** most parts show one side only, so this set needs the most **Study** pictures. Where likeness depends on an unseen side (such as a close face), settle front and side views of the design before Blockout, plus a back view for hair or fur with flow notes. They stay chosen guesses and the Reference set stays `single-view` unless the whole asset's Construction set becomes a turnaround. If a clay review finds such views missing, return to Reference and add them.
- **Camera perspective:** nearer parts look larger; a slight turn adds body length to the outline, while a flat width turned away looks narrower. Note this beside each lead and allow for it when sizing.

### Gather Construction views

- **Commit to one design, or group comparable individuals:**
  - *Designed subjects* (invented creatures included): commit to one design before Blockout and put other designs in **Vibe**. Leave only small conflicts to `notes.md` while remaining views cover every requested feature (crop or replace bad views).
  - *Natural subjects* (**Unrelated views**): group comparable individuals of similar age and frame (estimated by eye if noted). Matching time, place or markings suggest one individual; when unsure, count them as one and say so. Name leads for big proportions first (for an animal: head size, body length, limbs or fins, torso depth, widths, tail), then smaller features.
- **Existing 3D models and scans:** render needed views (exact if this design, anatomy or structure only if another subject). `making.md` covers changing an existing model ("Changing an existing asset") and reshaping a licensed one in Blockout.
- **User pictures and odd details:** never refuse a user's picture as too small; tell them, and note what it settles and what is a guess. Solve odd or impossible details, including in user pictures (such as a strap swapping sides partway across), and say how to shape them; any invented construction (such as a hidden seam) needs a real **Study** picture too.
- **Track true sources:** crops, mirrors, views cut from one sheet, and multiple shots of one individual each count as one source.

### Generating or editing images

Use your own image tools when your plan includes them; otherwise gather photos, drawings or models, or draw views in code, unless the user picks another generator.

- Request all needed angles in the first prompt so views stay consistent.
- When editing an image, attach it and describe only the single change in one or two sentences; on retries, return to the original so errors do not compound.
- **Use the subject's own left and right, never the picture's.** From the front, their left is on our right; from behind, on our left; facing our left shows their left side, and facing our right their right side. Use this for prompting and for tracing one-sided features.

## 3. Go through the parts one by one

1. **Walk every distinct part:** hands, boots, clothes, belt, bag, face and hair, or a machine's hinges, handles and wheels. List which sides, joins and close detail the **Construction** pictures actually show; a crop adds no new side.
2. **Fill missing sides with Study pictures** of real things from there (hand back, palm and side; boot back, inside and sole). Include the inside of what opens or moves up close (upper teeth of a speaking mouth, rim of an eye). Stylized and invented subjects need them too: a real boot shows how sole, seam and cuff join while the design keeps its own shapes. Plain or hidden small parts do not need a photo each. Every **Study** picture must be:
   - **The same sort of thing:** hair of the same length and curl, a coat of the same cut, well lit enough to read.
   - **Sharp at the size you use it:** cut the detail out, enlarge it and inspect; if it breaks into blurry squares, find a better one.
   - **Plain views first:** standing or resting from side, front and back, plus one without clothes, hair, fur or leaves when available; note moving or turned shots.
3. **See how real games build it.** Inspect how a shipped game of the same style and camera distance handled that part: studio or artist talks and breakdowns, bare models, the game itself. Note clump, fold or panel scale, where each starts and ends, how they overlap, the air between them, and what is form or only painted. Real photos show how the thing works (such as how a haircut tapers toward the neck). A game never changes the user's request, and its design is never copied.
4. **Show extreme movement.** For anything that bends or turns, gather real **Study** pictures (video frames count) that together cover the hardest things its body can do—not just a few. The body type or design may differ; these pictures show how the movement looks and never set joint limits, which come from the user's request.
   - **Moving face:** a wide yawn or roar, eyes shut tight, and strong expressions (laughing, anger, fear), close enough to read cheeks, lids and neck.
   - **Whole body, longest and most folded:** stretching, running at full reach and gathered, crouching, twisting. Look at yoga, dance and gymnastics for a person; sprinting, leaping, stretching after sleep and yawning for an animal.
   - **Every big joint near its end** somewhere in the set, from a side where the shape reads clearly: shoulders with raised arms, hips, spine, neck, hands or paws.
   - **Worn or hanging parts:** the same movements in similar clothes or coat, where pictures exist.
   - **Machines:** moving parts at both ends of their travel.

   Good places to look: Wikimedia Commons category pages named after the movement (such as *Women crouching*, *Yawning people* or yoga pose names), iNaturalist for wild animals, and Openverse (a few searches a day without an account).
5. **Write chosen guesses.** For unseen sides, depths or joins needed for volumes and joins (tiny hidden details can wait), write one chosen shape a modeler can follow. Size it against something visible (such as "nose sticks out half an eye width"), note what mirrors the visible side, and name the supporting **Study** picture. A guess alone suffices only for what is simple or never seen. Chosen sizes must fit each other, the visible outline and, for hidden parts such as a row of teeth, the proportions in their **Study** picture (never size an inner part thicker than what wraps it, or shift heights off the picture).

   Easily left open: depth of facial features and back of the head, chest, belly and seat of a body, and widths in unrelated views.

## 4. When any picture is generated: compare with real ones

A generated picture can look convincing and still be unbuildable. Do this for every generated or AI-edited picture the model is shaped from, and for generated surfaces in Materials.

1. **Put each beside real pictures** of the same sort of thing, same side and same size, part by part (for invented subjects, pick the closest real thing per part, such as hide, horn or hinge). Save the pairs as clean pictures with no comments on them.
2. **Say in plain words what looks off:**
   - **Painted detail:** fine strands or lines everywhere, with no form a surface could follow.
   - **Loose ends:** locks, folds or straps starting or ending nowhere, merging into each other, or swapping sides partway.
   - **A repeating pattern:** the same curl, fold or plate repeated again and again.
   - **Views that disagree:** different counts, sizes or flow of the same parts across views.
3. **Measure sizes as well as looks.** Measure the outline against `notes.md` lengths (such as hair width) and record which wins where they differ.

   Front and side views made from a user's angled picture (such as a close face) must reproduce that picture:
   - The far eyebrow or eye must not show in the side view, or it is not a true side view.
   - Match all three to the same eye-to-chin height.
   - Measure eyes, nose tip, lips and chin from the midpoint between the ears: sideways in the front view (toward the side the face turns in the user's picture), and forward in the side view.
   - At head turn *angle* (a guess by eye, only to start), each point lands at *sideways × cos(angle) + forward × sin(angle)*. Where the user's picture differs, it wins: correct width or depth in `notes.md`.
4. **Fix, replace or narrow what fails.** A picture with such a fault, or looking worse or harder to build than real ones, is no **Construction** view for that part: fix it, replace it, or use it for mass only and write the rest as chosen guesses. A user-given picture stays regardless of faults.

## 5. Write `notes.md` and ask for a review

Remove discarded drafts with `glopper detach`. Turn every picture upright (a photo on its side can pass for a top view, sending locks the wrong way), and confirm each camera angle you write down matches the picture. Write one `notes.md` beside the images with:

- First, each picture's role and camera angle for every view reviewers compare against (reviewers read these alone first). A guess by eye is fine if labeled as one; marks find the true angle later.
- The pose each design picture shows. Every skeletal mesh is built in the "Neutral pose" of `making.md`: match a picture directly when it already shows that pose, and match only shape for any other pose.
- A short part table so gaps show at a glance:

  | Part | Construction pictures | Study pictures | Still a guess |
  | --- | --- | --- | --- |
  | Boots | `front.png`: front, outside | `boot-back.jpg`, `boot-sole.jpg` | Heel as high as the toe cap |

- For each extreme-movement picture: what it shows (joint or part and direction), so Game mesh and Rigging can match it to a pose, plus any movement you could not find a picture for.
- Conflicts, leads, each web link's purpose, and lengths naming both endpoints so anyone can measure the same span.
- For each generated or AI-edited picture: what looked off, what you did, and what it may be used for, part by part (such as face widths, and hair mass only).

Attach image files, plain web addresses, comparison pairs (if any) and `--supporting notes.md`. Record each image's tools and sources with `--file-info` when attaching it ("unknown" is fine when nobody knows what made a user's picture). Record `generated-pictures-hold-up` with the pairs as evidence; without generated pictures, state that in one line.

Any later change to a picture or to `notes.md` marks every Done Blockout (and then Refinement) as Changed (`start.md`), so gather close pictures before Blockout when you can. Keep only whole-asset notes in `notes.md`; put single-part notes in that part's own Reference stage and passing remarks in a comment. To add pictures for one part later while leaving other parts Done (except parts inside it), give that part its own Reference stage (`glopper guide making`) with its own notes file, then run `glopper plan NAME blockout --part PART --after reference` so the part's Blockout still lists the whole asset's pictures.

## Review references

Run `glopper show NAME --stage reference` (`start.md`), read the user's request, and open all attached pictures before reading `notes.md` or running `--all`. Confirm `references-agree` and `generated-pictures-hold-up` (`glopper validation ID`):

- Do the pictures show what the user asked for (section 1)? A self-consistent set missing the request needs changes.
- Does the chosen **Reference set** fit the **Construction** pictures governing whole-asset proportions, are they saved files (never links), and do they meet that set's rules?
- Do **Body** and the tags fit the pictures with none missing? A missing choice or tag hides fitting tools.
- Start with the sides seen most and closest, then walk the part table and open its pictures. A close side needs changes if unshown, or shown only by another sort of thing, too dark or too blurred at size. Is any distinct part missing? Can a maker tell at every join, opening and fitting what connects to what and how, invented ones included?
- Are guesses chosen, believable, concrete enough to model from, and consistent with each other, the visible outline and, for hidden parts, their **Study** pictures?
- Compare every crop, generated or edited view against user originals (crops match, user wins), tracing one-sided features by the subject's own left and right. Inspect hair and neck in an angled original too, since front and side outlines leave the shape between them open.
- Run section 4 yourself, sizes included, before reading maker findings. Follow several locks, folds or straps from start to end, then locate them in the next view. A missing real comparison or unhandled fault needs changes, however good the whole looks.
- Do a moving model's real extreme-movement pictures cover its main movements, with `notes.md` naming what each shows and what was not found? Send clear gaps back (no face movement on a talking character, no raised arms on a person); one missing small joint is no reason to fail.
- Do each file's tools and sources (`glopper file PATH`) and `notes.md` match the pictures, roles and camera angles included? Setting a picture aside on purpose is fine unless too little remains.

**Set Needs changes** when any fault (including a wrong role or camera angle) would lead a maker to model the wrong shape or invent one. For each fault, record picture, place, error, effect on the clay, whether `notes.md` covers it, and smallest fix.

**Set Done with notes** when a slip would not cause a wrong shape. Write its correction in your note: the next maker reads it under "Previous completed steps" and follows it. Correct `notes.md` whenever Reference next changes, with no new round for the slip alone.

## Landmarks and matching

1. **Trace landmarks and inner lines.** Name firm points (nose tip, eye corners, paw tip, handle corner) and inner form lines (jaw, brow ridge or its shadow, eye socket and slant, cheek, nose bridge, lips, nostril wings and openings, ear, solid-hair edge, rib cage, casing seam). Trace solid form, never hair strands or color—an eyebrow line pulls the brow into a scowl. Landmarks can all fit while the forms between them fail.
2. **Match the camera.** Match any angled picture (or side-by-side renders under **Unrelated views**) with `glopper tool reference-overlay` (`--help` shows marks format and steps) or another camera match. Mark 15 to 20 points across a face—with only 6, the camera hides misses. Set `"angle": [yaw, elevation]` whenever you roughly know the side: both this tool and `glopper tool fit-to-marks` start there and, with 8+ points, refine the full camera including lens. With fewer points or clay still far off, Reference overlay holds your angle and says so. Give all four numbers `[yaw, elevation, roll, lens]` only to lock an exact camera (such as a printed one).
   - **Add `"directions"` whenever the picture has straight edges:** box, building, furniture or machine edges along two or three directions find the camera angle before clay exists. Left-to-right pairs on a face or animal (such as both eyes) run along one direction only and add little to points.
   - **Turned parts:** when one part turns alone (such as a head), mark only points on that part and omit doubtful features.
   - **Traced inner lines:** lay them over matched clay to inspect interior forms. If every line shifts together, the camera, fit or pose is wrong, not the clay. Under **Unrelated views**, use another individual's lines for curves, never placement, and compare widths at the same span between two firm points (such as the eyes) with `glopper tool shape-comparison`.
   - **What a match shows and misses:** a matched camera proves nothing about forms, and a clay fault pulls a point-only camera toward itself, hiding part of the error. When points and direction lines disagree, no single camera fits, or the tool warns the camera is unreliable, fix the marks first (under **Unrelated views**, another individual will not fit cleanly). If marks are right, a part is posed, the clay differs from the picture, or the picture was not drawn from one true camera.
   - **One marks file for several tools:** it also works in `glopper tool turnaround-sheet` and `glopper tool picture-on-clay`, and in `glopper tool shape-comparison` once you add `"base"` and pass `--yaw`. Tools say when one view needs its own marks file.
3. **Pose is not shape.** When a photo's pose differs from the model's, fit and compare part by part or on a posed copy. Never bend the neutral model to match a photo. Numbers show where to inspect; visual likeness governs.
