# Make a Blockout

A Blockout puts the right mass in the right place in plain clay, with accurate curves between views. It holds only the big shapes; Refinement (`refining.md`) adds the smaller ones.

Read `references.md` for **Reference set** rules. Any 3D tool works if exports meet them and the validations `glopper show` lists; `glopper tool clay-from-shapes` turns a short list of shapes into closed clay.

## What belongs in a Blockout

| | Blockout | Refinement | Later |
| --- | --- | --- | --- |
| **Shoes, boots** | Shaft, foot, heel, plain sole and arch | Treads, welt, laces, wrinkles | Leather grain, scuffs |
| **Clothes** | Main volume, shape-making seams (such as a sleeve-shoulder ridge), only the biggest folds visible small | Smaller folds, wrinkles, hems, piping, buttons | Weave, stitching, flat seams, patterns |
| **Hair, fur** | Outer mass, only the large clumps shaping its outline | Single locks, smaller clumps, loose tips | Individual strands |
| **Belts, bags** | Strap or body, plain buckle or clasp, load-bearing loops and tabs | Belt holes, rivets, edge thickness | Stitching, scratches |
| **Close face** | Lids around the eyeballs, lips, nostril wings, ears, brow ridge | Lid folds, lip edges, nostril rims, ear folds, frown lines, teeth, tongue | Pores, fine lines, lip color |
| **Hands, paws** | Palm or paw, fingers or toes, pads | Knuckles, nails, claws, tendons | Fine skin lines |
| **Machines, props** | Body, moving parts, mounts and pivots | Rounded edges, surface seams, screws, grooves | Wood grain, scratches |

**How to decide:** view the whole model about as tall as a thumb. If removing a form leaves outline and volume unchanged and nothing fits against it, leave it out of Blockout. Only the table's exceptions stay: close-face features, toes and pads, and a plain buckle or clasp. Never decide zoomed in, where even a tread changes the outline.

**Extra detail in a Blockout is a fault:** it hides wrong big shapes and has to be redone when they move; treads, wrinkles and single locks fail Blockout. Game mesh decides later which Refinement forms stay mesh and which are baked.

## The basics

Every model must have all seven right from the first rough round to the last stage. `glopper tool turnaround-sheet --ruler` confirms the first five on straight views; `glopper tool file-summary` prints the size.

1. **Real size** in meters.
2. **Y up, front facing +Z,** model's own left at +X.
3. **Standing on the ground at height 0, centered at the origin.** For a held, mounted or hanging object, note where its origin sits and why.
4. **Neutral pose** for every skeletal mesh, with every held object standing free beside it (below).
5. **Symmetric left and right wherever the design is.** Every asymmetry comes from the pictures (a scar, streak or bag), never from a photo's angle.
6. **Everything that moves or comes off separately is its own part.**
7. **Unmistakable at first glance:** the right person, animal or object in age, build, sex and character, never a mannequin or someone else.

### Neutral pose

Every skeletal mesh stands in this pose from the first Blockout round through the finished rig, whatever pose the pictures show. Every later bend starts from rest; a closed fist or an arm pressed against the body cannot be rigged or reused.

- **People and humanoids:** body straight facing front, weight even, neck and head upright, arms out in an A, elbows and knees slightly bent, hands open and relaxed with fingers apart, feet flat pointing forward, calm face with the mouth as it rests in the pictures.
- **Animals and machines:** animals stand evenly on all legs with head and tail relaxed; machines sit with joints centered or at rest.
- **Another rest pose** (such as a T) counts only when the user or project names it, or the design's own picture shows a clean rest pose made for modeling (keep that one).
- **Matching pictures:** if a picture already shows this pose (such as an A-pose sheet), match it directly; for any other pose, compare on a posed copy or part by part ("Pose is not shape" in `references.md`).
- **Held objects stand free beside the body:** anything held, carried or put down (staff, sword, cup, lantern) is its own part touching no hand. What is worn and stays on (belt, bag on its strap, hat) sits where worn. Closing a hand around a held object is shown on a posed copy in Game mesh and Rigging.

## Before shaping

1. **Confirm description, tags and parts.** Confirm camera distance and tags in `glopper show` (`start.md`). For multi-part assets, register parts with `glopper add-part NAME PART blockout refine` (`--inside OTHER` for an inner part, approved first and reopening the outer part if revised). Give high-round likeness parts (such as a head) their own part so approved parts stay untouched. Keep each part in its own source and export file (skip parts for one-part assets), reusing identical file names across round folders (`blockout-1/`, `blockout-2/`) for round comparisons and `glopper tool join-parts`.
2. **Shape bare volume first** when an asset has clothes, hair, fur or leaves. Keep independent rigid accessories separate; put riding details (like a cuff) in their moving part.
3. **Start from simple shapes or a sound base model.** For a realistic human head, starting from a sound base head is recommended (not required; optional too for a realistic hand or animal): shaping a face from nothing rarely reads as human early, while a complete base head already carries sound underlying forms. Use your own work or a model licensed to modify and ship, recording source and license with `--file-info` at hand-in. Reshape its complete surface with finished features (lids, lips, nose, ears) toward the pictures, large proportions first; never copy only depth or outline onto an earlier form. Likeness must come from the pictures, keeping no unshown traits.

## Techniques

Tag every fitting technique (`start.md`):
- **Organic:** shape volume, continuous curves and forms between landmarks (landmarks can fit while forms between them fail). Compare inner lines per "Landmarks and matching" in `references.md`.

  On realistic human heads, grow features from underlying masses (features laid on a smooth surface read as a mask): cheeks turning from high point into hollow, a jaw with a back edge (never an oval with a nose), neck flaring into skull and shoulders, ~24 mm adult eyeballs wrapped by lids, mouth on the tooth curve, nostril wings meeting the cheek in a crease, and ears with rim and bowl. On realistic human hands, shape a palm with thumb pad and fanning fingers (never parallel tubes). Other subjects take their primary forms from references. Watch brow and eye slant, which can make a calm face scowl while every landmark fits. On solid hair or fur, shape those few large masses along real flow (crown to nape, around ears, along partings or growth), inspecting from high behind and straight from behind before adding more.
- **Hard surface:** hold exact sizes, flat planes, crisp edges, and clean fit and movement between parts.
- **Cloth:** shape thin closed sheets over the same body pose with and without cloth, inspecting diagonals where cloth flares. On straps, ribbons and twisted bands, follow one face end to end and confirm which side the picture shows at each turn, diagonals included.
- **Cards:** shape the solid outer volume flat cards will fill later; for trees, shape trunk and boughs first, then solid leaf clumps with gaps, inspected from above too.

## Shaping workflow

1. **Stop after the first rough round.** Shape only the biggest masses of the Blockout column (no fold, lock or buckle yet), then inspect the plain figure straight from front, both sides and back (never from the picture's camera). Walk through "The basics" one by one and inspect big proportions (head to body, shoulders, limbs, hands, feet). Inspect a character's head bare before hair, clothes or any line matching: from front, side and below beside the pictures, do age, sex and expression read right? Matched lines confirm landmark places; only looking bare shows whether the face reads right. Fix any fault or restart now, before adding detail, since every later round builds on this base. Show this round with `glopper live`.
2. **Shape the rest of the Blockout column.** Push, add and subtract clay until forms hold all around. Keep organic transitions smooth with no unintended steps or ledges (cheek into muzzle, shoulder into back, ear into head), and watch curved forms for horizontal bands or rings from stacked sections. Inspect turned and raised views, since straight profiles hide both.
3. **Cut real depth.** Cut through-openings (armholes, handles) cleanly through and carve hollows (eye or joint sockets) as real depth, never surface marks; inspect wall thickness and silhouette after every cut.
4. **Keep gaps and pivots clear.** Inspect every gap so closed clay never fuses (merged fingers, curled tip touching the body). Give loose objects real support (letters in a bag, fruit in a bowl), and leave moving parts room around pivots (`glopper tool turned-part` shows where a part cuts in). Take ranges from the request and construction; when unspecified, pick what it plainly must do (a claw closes until tips meet, a lid opens to see inside) and note it in the hand-in so reviewers turn it the same way.
5. **Revise from the best round.** Fix the worst angle first and inspect neighbors until the form holds all around. On likeness parts (face, hand), continue from the best earlier round (not always the latest), adjusting neighboring areas together. Compare against earlier rounds from matching views (`glopper tool turnaround-sheet --earlier`, adding `--around` and `--angle` for close parts) and keep a change only if it beats every earlier round. After two consecutive failed reviews on likeness or volume, change approach (new base model, better or missing pictures, another tool or splitting out a part) and note why.
6. **Reshape big faults, brush local ones.** Fix wrong proportions in base shapes; use `glopper tool clay-brush` with `glopper tool turnaround-sheet --ruler` for local dents or flats, inspecting neighboring angles after.

## Changing an existing asset

Blockout is plain closed clay: if a model already has textures, a game mesh or a skeleton, tell the user this extension does not cover changing it yet and stop or agree on a plain clay copy (never strip the original). Close every open surface and export a plain GLB without materials, textures, painted color, skeleton or animation (`glopper tool file-summary` confirms closure and plain clay, yet misses a leftover skeleton). Keep the original untouched, save a copy in the asset folder and attach it to Reference (`--attachments ORIGINAL.glb`); render straight **Construction** views with `turnaround-views` and record the wanted change in `notes.md` so it wins (plus any change pictures). Walk through "The basics" first: if any is off, tell the user and fix it first unless their project expects it as is. Detail the original already has may stay. Make the smallest change, compare beside the original in one frame (`glopper tool turnaround-sheet --earlier ORIGINAL.glb`, with `--around` and `--angle` for a close region) so untouched areas stay put, and still compare likeness against the reference (both versions can be wrong).

## Before handoff

Compare likeness parts (head or face, hands, paws, fins, mechanical joints, canopy) at their own size from front, side, turned and above beside the clearest picture; whole-asset views hide faults. When gray clay makes likeness feel off, `glopper tool picture-on-clay` (optional) separates color from shape; always inspect bare clay first and never confirm shape from the colored view.

Confirm closure and plain clay (`glopper tool file-summary`) and inspect contacts (`glopper tool part-contacts`: page one flags open ends stopping short and parts touching nothing; `--only` compares shapes inside one part). Shape glass and clear shells hollow in opaque clay with real thickness, inspecting inside with `--only` and `glopper tool cross-sections` (depth maps read through glass). `glopper tool depth-map` hints at faults inside a matching outline (good clay shows false marks too; confirm from another angle).

Fix what looks wrong by eye, then hand in with `glopper hand-in --stage blockout` and `--note` (naming both endpoints for any reported size), adding `--part PART` for a part (including revising an approved part named in a whole-asset review). Once every part is approved, join approved part files with `glopper tool join-parts` in the exact order `glopper show` lists them (another order yields a different file) and hand in the whole without `--part`; repeat both after any later approved part change, since Glopper marks the whole "Changed" yet cannot spot an old joined file.
