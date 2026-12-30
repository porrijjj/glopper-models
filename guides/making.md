# Make a Blockout

A Blockout puts the right mass in the right place in plain clay, with accurate curves between views.

Read `start.md` (`glopper guide models/start`) first, and `references.md` for **Reference set** rules. `glopper tool clay-from-shapes` turns a short list of shapes into closed clay.

## What belongs in a Blockout

**Be exact where later work builds on the clay** (face, body, hands), following the **Reference set** standard. **Anything replaced later only needs its right overall shape:** hair, fur or a mane that becomes cards needs outline, thickness and hairline, with no clumps and no flow (on short wavy hair, about half a centimeter off was close enough).

| | Blockout | Refinement | Later |
| --- | --- | --- | --- |
| **Shoes, boots** | Shaft, foot, heel, plain sole and arch | Treads, welt, laces, wrinkles | Leather grain, scuffs |
| **Clothes** | Main volume, shape-making seams (sleeve-shoulder ridge), only two or three large uneven bulges shaping outline (cloth gathered above a boot) | Smaller folds, wrinkles, hems, piping, buttons | Weave, stitching, flat seams, patterns |
| **Hair, fur** | Outer mass; large clumps only if staying solid | Single locks, smaller clumps, loose tips (solid only) | Individual strands |
| **Belts, bags** | Strap or body, plain buckle or clasp, load-bearing loops and tabs | Belt holes, rivets, edge thickness | Stitching, scratches |
| **Close face** | Lids around the eyeballs, lips, nostril wings, ears, brow ridge | Lid folds, lip edges, nostril rims, ear folds, frown lines, teeth, tongue | Pores, fine lines, lip color |
| **Hands, paws** | Palm or paw, fingers or toes, pads | Knuckles, nails, claws, tendons | Fine skin lines |
| **Machines, props** | Body, moving parts, mounts and pivots | Rounded edges, surface seams, screws, grooves | Wood grain, scratches |

**How to decide:** view the whole model thumb-tall. If removing a form leaves outline and volume unchanged and nothing fits against it, leave it out. Only the small exceptions in the table stay. **Extra detail in a Blockout is a fault:** it hides wrong big shapes and has to be redone when they move.

## The basics

All seven must hold from round 1 to the last stage. `glopper tool turnaround-sheet --ruler` checks the first five on straight views; `glopper tool file-summary` prints the size.

1. **Real size** in meters.
2. **Y up, front facing +Z,** model's own left at +X.
3. **Standing on the ground at height 0, centered at the origin.** For a held, mounted or hanging object, note where its origin sits and why.
4. **Neutral pose** for every skeletal mesh.
5. **Symmetric left and right wherever the design is.** Every asymmetry comes from the pictures (scar, bag), never camera angle.
6. **Everything that moves or comes off separately is its own part.**
7. **Unmistakable at first glance:** the right person, animal or object in age, build, sex and character, never a mannequin or someone else.

### Neutral pose

Every skeletal mesh stands in this pose from round 1 through the finished rig, whatever pose the pictures show. A closed fist or an arm pressed against the body cannot be rigged or reused.

- **People and humanoids:** body straight facing front, weight even, neck and head upright, arms out in an A, elbows and knees slightly bent, hands open and relaxed with fingers apart, feet flat pointing forward, calm face with resting mouth from the pictures.
- **Animals** stand evenly on all legs with head and tail relaxed; **machines** sit with joints centered or at rest.
- **Another rest pose** counts only when the user or project names it, or the design's own picture shows a clean modeling rest pose.
- **Pictures in another pose:** the model still stands neutral. Match a picture directly when it already shows this pose; otherwise use it for shape only ("Pose is not shape" in `references.md`).
- **Held objects stand free beside the body:** anything held, carried or put down (staff, cup) is its own part touching no hand. Worn parts that stay on (belt, bag on its strap, hat) sit where worn.

## Before shaping

1. **Confirm camera distance, Body, tags and parts** in `glopper show` (`start.md`). Tags decide which validations are asked for. Decide from the user's request and style whether hair, fur or a mane becomes cards (realistic hair does; sculpted stylized hair stays solid) and set the tag `cards`.
2. **Register parts** with `glopper add-part NAME PART blockout refine` (`--inside OTHER` for an inner part, approved first), then run `glopper plan NAME refine --part PART --after blockout` so each part's Refinement waits for the whole Blockout. Register hair, fur or a mane that becomes cards with `blockout` only, with no `plan` command here. Split high-round likeness parts (such as a head) so Done parts stay untouched. Keep one source and export file per part (`glopper tool join-parts --only` extracts parts), reusing names across round folders (`blockout-1/`, `blockout-2/`).
3. **Shape bare volume first,** before clothes, hair, fur or leaves. Put riding details (like a cuff) in their moving part. One part owns each visible surface (such as the whole neck). Hide every cut end under another part.
4. **Start from simple shapes or a sound base.** For a realistic adult, start from `glopper tool base-person` (neutral-pose woman or man, model marks filled); for a realistic hand or animal, another sound base is optional. Use your own work or a model licensed to modify and ship, noting source and license via `--file-info` when attaching. Reshape the whole surface with finished features (lids, lips, nose, ears); never copy only depth or outline onto an earlier form, and keep no unshown traits.

## Techniques

- **Organic:** shape volume, continuous curves and forms between landmarks.

  **Realistic human heads and hands:** grow head features from underlying masses: cheeks turning from high point into hollow, jaw with a back edge (never an oval with a nose), neck flaring into skull and shoulders, ~24 mm adult eyeballs wrapped by lids, mouth on the tooth curve, nostril wings meeting the cheek in a crease, ears with rim and bowl. On hands, shape a palm with thumb pad and fanning fingers (never parallel tubes). Watch brow ridge and eye slant, which can make a calm face scowl while landmarks fit.
- **Hair and fur:** for hair that stays solid with visible clumps (`glopper tool hair-mass` runs steps 1 to 4 from hairline, outlines and flow):
  1. Mark the hairline, then grow one closed mass from the scalp with thickness set in each direction.
  2. Fit it to every picture's outline before carving (skip loose curls). Below the skull (nape, long hair), stack rings instead of hugging the skin: depth from the side view, width from behind.
  3. Lay or carve wide, unequal clumps (10 to 17, 3 to 6 cm on an adult; valleys at most three quarters of hair thickness) along the pictures' flow from whorl, parting, tie or hairline, each crest near one edge so clumps overlap. Leave straight hair straight; never lay ridges or tubes on top.
  4. Add only free-hanging parts (hook, ponytail) with broad roots buried.
  5. Inspect straight behind, high behind and both sides: matching flow, no even valleys, no gap at the nape.

  On solid fur, shape a few large masses along real growth flow (around ears too), inspecting straight and high behind before adding more.
- **Hard surface:** hold exact sizes, flat planes, crisp edges, and clean fit and movement between parts.
- **Cloth:** shape thin closed sheets over the same body pose (`glopper tool clothes-from-body`), inspecting with and without the cloth and from diagonals where it flares. On straps, ribbons and twisted bands, follow one face end to end and confirm which side the picture shows at each turn.
- **Cards:** shape the solid outer volume cards will fill. For hair, fur or a mane, stop once the mass fits the hairline and outlines—no clumps or flow (on short wavy hair, run `glopper tool hair-mass` with only `"edge"` and `"outlines"`). For trees, shape trunk and boughs first, then solid leaf clumps with gaps, inspected from above too.

## Shaping workflow

1. **Stop after round 1.** Shape only the biggest Blockout masses.
   - Under **Unrelated views**, skip `glopper tool fit-to-marks` and shape to the sizes in `notes.md`.
   - Under every other **Reference set**, fit only pose-matching parts (usually head and trunk; keep a base person whole so the neck stays joined). Build a `glopper tool reference-overlay` marks file: mark points on every step-2 picture, trace outlines and inner form lines (within 2 mm on a head; never hair, eyebrows, clothes or color), set `"model"` to the base and run `glopper tool fit-to-marks`. Fix marks and refit first; sculpt only clear differences, comparing before and after.
   - Inspect plain clay straight from front, both sides and back (never the picture's camera) for "The basics" and proportions (head to body, shoulders, limbs, hands, feet). Inspect a bare head from front, side and below beside the pictures before hair or clothes for age, sex and expression. Fix faults or restart first.
2. **Match every Construction picture each round, side view included.** Before building to a size read from an approved picture in `notes.md` (user-given sizes still win over everything), measure it once on that picture; if they differ, follow the picture and say so in your note.
   - **Outline check (whole asset only, every Reference set):** `whole-outline-compared` reads `glopper tool reference-overlay`'s marks file (`--help` gives format). Mark approved front-or-back and side pictures themselves—never crops or copies—with 4+ clay points (tips included), `"angle"` below 8 points, and all visible edges including jaw, throat and hair (transparent backgrounds need only points). Put unshown stretches, a missing side, or the rest beyond a partial side picture under `"unseen"` (one side stays whole), attaching marks and named files via `--supporting`.
   - **Turnaround, angled and single views (plus front or side views made for them):** run `glopper tool reference-overlay --marks`, trusting each picture for what `notes.md` says (the side view decides depth; see "Landmarks and matching" in `references.md`). Open the close-up marks sheet before moving clay: carried marks can slide off reshaped features, and a wrong clay mark still looks "sure" in every picture (skewing small features most). Fix real misses biggest first—each must get closer—and never add smaller forms while one clearly misses unless `notes.md` says why the picture is wrong there.
   - **Unrelated views:** still trace front and side outlines with `glopper tool reference-overlay` for `whole-outline-compared`, ignoring millimeter misses (no single photo is this subject). Compare proportions and curves side by side (`glopper tool turnaround-sheet --marks`) and with `glopper tool shape-comparison`, failing only what differs from every clear photo.
   - Repeat step 1's bare look each round, since fitted lines can hide a wrong face.
3. **Shape the remaining Blockout forms.** Keep organic transitions smooth, with no ledges or horizontal bands from stacked sections.
4. **Cut real depth.** Cut through-openings (armholes, handles) through and carve hollows (eye or joint sockets), never surface marks; inspect wall thickness and silhouette after every cut.
5. **Keep gaps and pivots clear.** Inspect every gap so clay never fuses. Give loose objects support, and leave moving parts room around pivots (`glopper tool turned-part` shows where clay cuts in). Take ranges from the request and construction; if unspecified, pick what it plainly must do (lid opens to see inside) and note it.
6. **Revise from the best round.** Fix the worst angle first, then its neighbors. On a face or hand, keep an edit only if it beats the best earlier round or fit in matching views (`glopper tool turnaround-sheet --earlier`). After two failed reviews in a row on likeness or volume, change approach (new base, better or missing pictures, another tool or splitting a part) and note why.
7. **Reshape big faults, brush local ones.** Use `glopper tool clay-brush` with `glopper tool turnaround-sheet --ruler`.

## Changing an existing asset

Blockout is plain closed clay: if a model has textures, a game mesh or a skeleton, tell the user this extension does not cover changing it yet and stop or agree on a plain clay copy (never strip the original). Close open surfaces and export a plain GLB without materials, textures, painted color, skeleton or animation (`glopper tool file-summary` checks closure and plain clay, but misses a leftover skeleton). Keep an untouched copy in the asset folder attached to Reference (`--supporting ORIGINAL.glb`), render straight **Construction** views with `turnaround-views`, and write the wanted change in `notes.md` so it wins (plus change pictures). Check "The basics" first; fix faults after telling the user unless their project expects them as is. Existing detail may stay. Make the smallest change, compare beside the original in one frame (`glopper tool turnaround-sheet --earlier ORIGINAL.glb`) so untouched areas stay put, and check likeness against the reference.

## Before the review

Compare likeness parts (head, hands) at their own size from front, side, turned and above beside the clearest picture, with each Construction picture's final step-2 overlay (or side-by-side sheet and spans under **Unrelated views**).

Check contacts with `glopper tool part-contacts` (`--only` checks shapes inside one part). Shape glass and clear shells hollow in opaque clay with real thickness, checking inside with `--only` and `glopper tool cross-sections`. Inspect all parts together from every side with `glopper tool turnaround-sheet --colors`, checking joints and openings close up from three-quarter front and back (high and low) and outlines from straight sides. Inner-part color showing through is a fault, as is daylight behind eyelids, at shoulders or under a belt.

**Never ask for a review while a miss is visible.** Name both endpoints for any size in your note:

- **Single part:** attach the part, run `glopper validate NAME --part PART`, record the remaining results and ask for its review.
- **Whole asset:** once all parts are Done, join them with `glopper tool join-parts` in `glopper show` order (you may shift it as one straight move, e.g. onto the ground), attach the whole without `--part` plus the step-2 marks and named files (`--supporting`), run `glopper validate NAME`, record the rest and ask for review.
