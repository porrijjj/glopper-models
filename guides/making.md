# Make a Blockout

A Blockout puts the right mass in the right place in plain clay, with accurate curves between views. It holds only the big shapes; Refinement (`refining.md`) adds smaller ones.

Read `references.md` for **Reference set** rules. Any 3D tool works if exports meet them and the validations `glopper show` lists; `glopper tool clay-from-shapes` turns a short list of shapes into closed clay.

## What belongs in a Blockout

| | Blockout | Refinement | Later |
| --- | --- | --- | --- |
| **Shoes, boots** | Shaft, foot, heel, plain sole and arch | Treads, welt, laces, wrinkles | Leather grain, scuffs |
| **Clothes** | Main volume, shape-making seams (sleeve-shoulder ridge), only two or three large uneven bulges shaping outline (cloth gathered above a boot) | Smaller folds, wrinkles, hems, piping, buttons | Weave, stitching, flat seams, patterns |
| **Hair, fur** | Outer mass, only its large clumps | Single locks, smaller clumps, loose tips | Individual strands |
| **Belts, bags** | Strap or body, plain buckle or clasp, load-bearing loops and tabs | Belt holes, rivets, edge thickness | Stitching, scratches |
| **Close face** | Lids around the eyeballs, lips, nostril wings, ears, brow ridge | Lid folds, lip edges, nostril rims, ear folds, frown lines, teeth, tongue | Pores, fine lines, lip color |
| **Hands, paws** | Palm or paw, fingers or toes, pads | Knuckles, nails, claws, tendons | Fine skin lines |
| **Machines, props** | Body, moving parts, mounts and pivots | Rounded edges, surface seams, screws, grooves | Wood grain, scratches |

**How to decide:** view the whole model thumb-tall. If removing a form leaves outline and volume unchanged and nothing fits against it, leave it out. Only the table's exceptions stay: close-face features, large hair clumps, toes and pads, plain buckle or clasp. Never decide zoomed in.

**Extra detail in a Blockout is a fault:** it hides wrong big shapes and must be redone when they move; treads, wrinkles and single locks fail Blockout.

## The basics

Every model must have all seven right from the first rough round to the last stage. `glopper tool turnaround-sheet --ruler` confirms the first five on straight views; `glopper tool file-summary` prints the size.

1. **Real size** in meters.
2. **Y up, front facing +Z,** model's own left at +X.
3. **Standing on the ground at height 0, centered at the origin.** For a held, mounted or hanging object, note where its origin sits and why.
4. **Neutral pose** for every skeletal mesh, with every held object standing free beside it (below).
5. **Symmetric left and right wherever the design is.** Every asymmetry comes from the pictures (scar, streak, bag), never a photo's angle.
6. **Everything that moves or comes off separately is its own part.**
7. **Unmistakable at first glance:** the right person, animal or object in age, build, sex and character, never a mannequin or someone else.

### Neutral pose

Every skeletal mesh stands in this pose from the first Blockout round through the finished rig, whatever pose the pictures show. Every bend starts from rest; a closed fist or an arm pressed against the body cannot be rigged or reused.

- **People and humanoids:** body straight facing front, weight even, neck and head upright, arms out in an A, elbows and knees slightly bent, hands open and relaxed with fingers apart, feet flat pointing forward, calm face with resting mouth from the pictures.
- **Animals and machines:** animals stand evenly on all legs with head and tail relaxed; machines sit with joints centered or at rest.
- **Another rest pose** counts only when the user or project names it, or the design's own picture shows a clean rest pose made for modeling.
- **Matching pictures:** if a picture already shows this pose, match it directly; for any other pose, compare on a posed copy or part by part ("Pose is not shape" in `references.md`).
- **Held objects stand free beside the body:** anything held, carried or put down (staff, sword, cup, lantern) is its own part touching no hand. Worn parts that stay on (belt, bag on its strap, hat) sit where worn.

## Before shaping

1. **Confirm camera distance, tags and parts** in `glopper show` (`start.md`). Register multi-part assets with `glopper add-part NAME PART blockout refine` (`--inside OTHER` for an inner part, approved first and reopening the outer part if revised). Split high-round likeness parts (head) so approved parts stay untouched. Keep each part in its own source and export file, reusing file names across round folders (`blockout-1/`, `blockout-2/`) for comparisons and `glopper tool join-parts`.
2. **Shape bare volume first** before clothes, hair, fur or leaves. Keep independent rigid accessories separate; put riding details (like a cuff) in their moving part. One part owns each visible surface (such as the whole neck). Hide every cut end under another part.
3. **Start from simple shapes or a sound base model.** For a realistic human head, starting from a sound base head is recommended (optional, also for a realistic hand or animal). Use your own work or a model licensed to modify and ship, recording source and license with `--file-info` at hand-in. Reshape the entire surface with finished features (lids, lips, nose, ears). Never copy only depth or outline onto an earlier form. Keep no traits the pictures do not show.

## Techniques

Tag every fitting technique (`start.md`):
- **Organic:** shape volume, continuous curves and forms between landmarks.

  On realistic human heads, grow features from underlying masses: cheeks turning from high point into hollow, jaw with a back edge (never an oval with a nose), neck flaring into skull and shoulders, ~24 mm adult eyeballs wrapped by lids, mouth on the tooth curve, nostril wings meeting the cheek in a crease, ears with rim and bowl. On realistic human hands, shape a palm with thumb pad and fanning fingers (never parallel tubes). Watch brow and eye slant, which can make a calm face scowl while landmarks fit.

  On solid hair with visible clumps, work in this order:
  1. Draw the hairline, then grow one closed mass from the scalp, its thickness set for each direction.
  2. Fit it to every picture's outline before any clump, without loose curls. Below the skull (nape, long hair), stack rings instead of following the skin: depth from the side view, width from behind.
  3. Cut about 10 to 17 wide, unequal clumps into it (on an adult 3 to 6 cm, valleys at most three quarters of the hair's thickness), following the pictures' flow from whorl, parting or hairline. Put each crest near one edge, so it seems to lie over the next. Straight hair needs no wave. Never lay ridges or tubes on top.
  4. Add only what hangs free (hook, ponytail), its broad root buried.
  5. Inspect straight behind, high behind and both sides: no even valleys, no gap at the nape.

  On solid fur, shape a few large masses along real flow (growth, around ears), inspecting high behind and straight behind before adding more.
- **Hard surface:** hold exact sizes, flat planes, crisp edges, and clean fit and movement between parts.
- **Cloth:** shape thin closed sheets over the same body pose with and without cloth, inspecting diagonals where cloth flares. On straps, ribbons and twisted bands, follow one face end to end and confirm which side the picture shows at each turn, diagonals included.
- **Cards:** shape the solid outer volume flat cards will fill later; for trees, shape trunk and boughs first, then solid leaf clumps with gaps, inspected from above too.

## Shaping workflow

1. **Stop after the first rough round.** Shape only the biggest Blockout masses. With a base model, mark points on every picture step 2 matches (15 to 20 on the main one). Trace outlines and inner lines (within 2 mm on a head); never trace hair or clothes as the body's edge. Name the base under `"model"` in the marks file and run `glopper tool fit-to-marks`. Then inspect the plain figure straight from front, both sides and back (never from the picture's camera). Walk through "The basics" and big proportions (head to body, shoulders, limbs, hands, feet). Inspect a character's head bare from front, side and below beside the pictures before hair or clothes: do age, sex and expression read right? Fix faults or restart, then run step 2. Show it with `glopper live`.
2. **Match every Construction picture each round, side view included.** Run `glopper tool reference-overlay` with `--marks` on every turnaround, angled or single view and any front or side view made for it (**Unrelated views** follow `references.md`). Use each picture for what `notes.md` trusts it with. The side view decides depth. The tool finds the camera, overlays traced outline and inner lines, and prints how far and which way each point must move ("Landmarks and matching" in `references.md`). Fix misses, biggest first, then overlay again: every miss must be closer this round. Never move to smaller forms while a line or point clearly misses, unless `notes.md` says why the picture is wrong there. Repeat step 1's bare look too: fitted lines can hide a wrong face.
3. **Shape the rest of the Blockout column.** Keep organic transitions smooth without unintended ledges, and watch curved forms for horizontal bands from stacked sections. Inspect turned and raised views.
4. **Cut real depth.** Cut through-openings (armholes, handles) cleanly through and carve hollows (eye or joint sockets), never surface marks; inspect wall thickness and silhouette after every cut.
5. **Keep gaps and pivots clear.** Inspect every gap so closed clay never fuses (merged fingers, curled tip touching the body). Give loose objects real support, and leave moving parts room around pivots (`glopper tool turned-part` shows where a part cuts in). Take ranges from the request and construction; if unspecified, pick what it plainly must do (claw closes, lid opens to see inside) and note it at hand-in so reviewers match it.
6. **Revise from the best round.** Fix the worst angle first, then its neighbors. On likeness parts (face, hand), continue from the best earlier round and keep a change only if it beats that round in matching views (`glopper tool turnaround-sheet --earlier`). After two consecutive failed reviews on likeness or volume, change approach (new base model, better or missing pictures, another tool or splitting out a part) and note why.
7. **Reshape big faults, brush local ones.** Use `glopper tool clay-brush` with `glopper tool turnaround-sheet --ruler` for local dents or flats.

## Changing an existing asset

Blockout is plain closed clay: for a model with textures, a game mesh or a skeleton, tell the user this extension does not cover changing it yet and stop or agree on a plain clay copy (never strip the original). Close every open surface and export a plain GLB without materials, textures, painted color, skeleton or animation (`glopper tool file-summary` confirms closure and plain clay, yet misses a leftover skeleton). Save an untouched copy in the asset folder and attach it to Reference (`--attachments ORIGINAL.glb`); render straight **Construction** views with `turnaround-views` and record the wanted change in `notes.md` so it wins (plus change pictures). Walk through "The basics" first; fix anything off after telling the user unless their project expects it as is. Detail the original already has may stay. Make the smallest change, compare beside the original in one frame (`glopper tool turnaround-sheet --earlier ORIGINAL.glb`) so untouched areas stay put, and compare likeness against the reference.

## Before handoff

Compare likeness parts (head or face, hands, paws, fins, joints, canopy) at their own size from front, side, turned and above beside the clearest picture—whole-asset views hide faults. Include the final step-2 overlay of every Construction picture.

Confirm closure and plain clay (`glopper tool file-summary`) and inspect contacts (`glopper tool part-contacts`: page one flags open ends stopping short and parts touching nothing; `--only` compares shapes inside one part). Shape glass and clear shells hollow in opaque clay with real thickness, inspecting inside with `--only` and `glopper tool cross-sections`. Then inspect all parts together from every side with `glopper tool turnaround-sheet --colors`. Inspect again without each outer layer, and close up where layers meet. Inner-part color showing through an outer part is a fault, as is daylight under a belt.

**Never hand in while a miss is visible.** Fix anything that clearly misses in step 2 first; never record it as `open`. When every view holds, hand in with `glopper hand-in --stage blockout` and `--note` (name both endpoints for any reported size). Add `--part PART` for a part (including an approved part revised after a whole-asset review). Once every part is approved, join them with `glopper tool join-parts` in `glopper show` order and hand in without `--part`. Repeat after any later approved part change; Glopper misses an old joined file.
