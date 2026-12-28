# Make a Blockout

A Blockout puts the right mass in the right place in plain clay, with accurate curves between views. It holds only the big shapes; Refinement (`refining.md`) adds the smaller ones.

Read `references.md` for **Reference set** rules. Any 3D tool works if exports meet them and the validations `glopper show` lists; `glopper tool clay-from-shapes` turns a short list of shapes into closed clay.

## What belongs in a Blockout

| | Blockout | Refinement | Later |
| --- | --- | --- | --- |
| **Shoes, boots** | Shaft, foot, heel, plain sole with its arch | Treads, welt, laces, wrinkles | Leather grain, scuffs |
| **Clothes** | The big volume, seams that shape it (a ridge where a sleeve meets a shoulder), at most the few folds that still show small | All other folds and wrinkles, hems, piping, buttons | Weave, stitching, flat seams, printed patterns |
| **Hair, fur** | Outer mass with the few large clumps that shape its outline | Single locks, smaller clumps, loose tips | Strands |
| **Belts, bags** | Band or body, buckle or clasp as a plain shape, loops and tabs that hold something | Belt holes, rivets, thickness of edges | Stitching, scratches |
| **Close face** | Lids around the eyeball, lips, nostril wings, ears, brow ridge | Lid folds, lip edges, nostril rims, ear folds, frown lines, teeth and tongue | Pores, fine lines, lip color |
| **Hands, paws** | Palm or paw, fingers or toes, pads | Knuckles, nails, claws, tendons | Fine skin lines |
| **Machines, props** | Body, moving parts, and what holds or turns them | Rounded edges, surface seams, screws, grooves | Wood grain, scratches |

**How to decide:** look at the whole model about as tall as a thumb. If its outline and volume stay the same without a form and nothing fits against it, that form is not Blockout. The exceptions are in the table: the features of a close face, toes and pads, a plain buckle or clasp. Up close even a tread changes the outline, so never decide there.

**More detail in a Blockout is a fault, not a bonus:** it hides wrong big shapes and has to be made again when they move. Game mesh decides later which Refinement forms stay mesh and which are baked.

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

Every skeletal mesh keeps this pose from the first Blockout round through the finished rig. It stands like this whatever pose the pictures show: every later bend starts from rest, and a closed fist or an arm pressed against the body cannot be rigged or reused.

- **People and humanoids:** body straight and facing front, weight even, neck and head upright, arms out in an A, elbows and knees slightly bent, hands open and relaxed with fingers apart, feet flat and pointing forward, calm face with the mouth as it rests in the pictures.
- **Animals and machines:** animals stand evenly on all legs with head and tail relaxed; machines sit with joints centered or at rest.
- **No other rest pose** (such as a T) unless the user or project explicitly names it. The design's own picture in a clean rest pose made for modeling counts as naming it: keep that one.
- **When a picture already shows this pose** (such as an A-pose sheet), match it directly. When it shows another pose, compare on a posed copy or part by part ("Pose is not shape" in `references.md`).
- **Held objects stand free beside the body:** anything held, carried or put down (staff, sword, cup, lantern) is its own part touching no hand. What is worn and stays on (belt, bag on its strap, hat) sits where it is worn. Closing a hand around a held object is shown on a posed copy in Game mesh and Rigging.

## Before shaping

1. **Confirm description, tags and parts.** Confirm camera distance and tags in `glopper show` (`start.md`). For a multi-part asset, register each part with `glopper add-part NAME PART blockout refine` (add `--inside OTHER` for an inner part, which must be approved first and sends the outer part back to review if revised). Make a likeness-carrying part likely to take more rounds (such as a head) its own part so approved parts stay untouched. Give each part its own source and export file (omit parts for a one-part asset), keeping the same file names across round folders (`blockout-1/`, `blockout-2/`) since comparing rounds needs earlier files and `glopper tool join-parts` names parts from file names.
2. **Shape bare volume first** whenever an asset has clothes, hair, fur or leaves. Keep independent rigid accessories separate; put riding details (like a cuff) in their moving part.
3. **Start from simple shapes or a sound base model.** For forms hard to shape by feel (such as a realistic head, hand or animal), you may start from a sound model of a similar subject (your own earlier work, or one whose license allows changing and shipping it; record source and license with `--file-info` at hand-in). Start from its complete surface with finished features (for a head: lids, lips, nose and ears) and reshape it toward the pictures, large proportions first; never copy only its depth or outline onto an earlier form. Likeness must come from the pictures, keeping no traits the pictures do not show.

## Techniques

Tag every technique that fits (`start.md`):
- **Organic:** shape volume, continuous curves and the forms between landmarks (landmarks can fit while forms between them fail). Compare inner lines as in "Landmarks and matching" in `references.md`.

  On realistic human heads, features grow out of underlying masses (features laid on a smooth surface read as a mask): cheeks turning from a high point into a hollow, a jaw with a back edge (never an oval with a nose), a neck flaring into skull and shoulders, believable eyeballs (~24 mm across in adults) wrapped by lids, a mouth following the curve of the teeth, nostril wings meeting the cheek in a crease, and ears with rim and bowl. On realistic human hands, shape a palm with thumb pad and fanning fingers (never parallel tubes). Stylized characters, animals and plants take equivalent primary forms from their own references. Watch expression too: brow and eye slant can make a calm face scowl while every landmark fits. On solid hair or fur, start with only a few big masses along their real flow (crown to nape, around ears, along partings or growth) and look at them from high behind before adding more; inspect the back as its own view.
- **Hard surface:** hold exact sizes, flat planes, crisp edges, and clean fit and movement between parts.
- **Cloth:** shape thin closed sheets over the same body pose with and without cloth, inspecting diagonals where cloth flares. On straps, ribbons and twisted bands, follow one face end to end and confirm which side the picture shows at each turn, diagonals included.
- **Cards:** over the bare form, shape the solid outer volume flat cards will fill later; for trees, shape trunk and boughs first, then solid leaf clumps with gaps, inspected from above too.

## Shaping workflow

1. **Stop after the first rough round.** Shape only the biggest masses of the Blockout column (no fold, lock or buckle yet), then inspect the plain figure straight from the front, both sides and the back (never from the picture's camera). Go through "The basics" one by one and inspect the big proportions: head to body, shoulders, limbs, hands and feet. Look at a character's head bare, before hair, clothes or any line matching: from the front, side and below beside the pictures, do age, sex and expression read right? Matched lines only confirm places, not the face. Fix any fault or restart now, before adding detail, since every later round builds on this base. Show this round on the page with `glopper live`.
2. **Then shape the rest of the Blockout column.** Push, add and subtract clay until forms hold all around; detail cannot rescue a weak base. Keep organic transitions continuous with no unintended steps or ledges (cheek into muzzle, shoulder into back, ear into head), and watch curved forms for horizontal bands or rings from stacked sections. Inspect turned and raised views, since straight profiles hide both.
3. **Cut real depth.** Cut through-openings (armholes, handles) cleanly through and carve hollows (eye or joint sockets) as real depth, never surface marks; inspect wall thickness and silhouette after every cut.
4. **Keep gaps and pivots clear.** Inspect every gap so closed clay does not fuse (merged fingers, a curled tip touching the body). Give loose objects real support (letters in a bag, fruit in a bowl), and leave moving parts room around pivots (`glopper tool turned-part` shows where a part cuts in). Take the range from the user's request and how the object is built; when unspecified, pick what it plainly must do (a claw closes until tips meet, a lid opens to see inside) and note it in the hand-in so reviewers turn it the same way.
5. **Revise from the best round.** Fix the worst angle first and inspect its neighbors until the form holds all around. For a likeness-carrying part (face, hand), continue from its best earlier round (not always the latest), watch the whole part and adjust neighbors together. Compare beside earlier rounds from the same views (`glopper tool turnaround-sheet --earlier`, with `--around` and `--angle` for a close part), keeping a change only if it beats every earlier round. After two failed reviews in a row on likeness or volume, change approach (another starting model, better or missing pictures, another tool, or splitting it into its own part) and note why.
6. **Reshape big faults, brush local ones.** Fix wrong proportions in base shapes; use `glopper tool clay-brush` with `glopper tool turnaround-sheet --ruler` for local dents or flats, then inspect neighboring angles.

## Changing an existing asset

Blockout is plain closed clay: if a model already has textures, a game mesh or a skeleton, tell the user this extension does not cover changing it yet and stop or agree on a plain clay copy (never strip the original). For that copy, close every open surface and export a new GLB without materials, textures, painted color, skeleton or animation (`glopper tool file-summary` confirms closure and plain clay, but cannot spot a leftover skeleton). Keep the original untouched, save a copy in the asset folder and attach it to Reference (`--attachments ORIGINAL.glb`); render straight **Construction** views with `turnaround-views` and record the wanted change in `notes.md` so it wins (plus any change pictures). Walk through "The basics" first: if any is off, tell the user and fix it first unless their project expects it as is. Detail the original already has may stay. Make the smallest change, compare beside the original in one frame (`glopper tool turnaround-sheet --earlier ORIGINAL.glb`, with `--around` and `--angle` for a close region) so untouched areas stay put, and still compare likeness against the reference (both versions can be wrong).

## Before handoff

Compare likeness-carrying parts (head or face, hands, paws, fins, mechanical joints, canopy) at their own size from front, side, turned and above beside the clearest picture; whole-asset views hide faults. When gray clay makes likeness feel off, `glopper tool picture-on-clay` (optional) separates color from shape; always inspect bare clay first and never confirm a shape from the colored view.

Confirm closure and plain clay (`glopper tool file-summary`) and inspect multi-part contacts (`glopper tool part-contacts`: page one flags open ends stopping short and parts touching nothing; `--only` compares shapes inside one part). Shape glass and clear shells hollow in opaque clay with real thickness; inspect inside with `--only` and `glopper tool cross-sections` (depth maps read through glass). `glopper tool depth-map` hints at faults inside a matching outline (good clay shows false marks too; confirm from another angle).

Fix what looks wrong by eye, then hand in with `glopper hand-in --stage blockout` and `--note` (naming both endpoints for any reported size), passing `--part PART` for a part (including revising an approved part named in a whole-asset review). Once every part is approved, join the approved part files with `glopper tool join-parts` in the exact order `glopper show` lists them (another order yields a different file) and hand in the whole without `--part`; repeat both after any later approved part change, since Glopper marks the whole "Changed" yet cannot spot an old joined file.
