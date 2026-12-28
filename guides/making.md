# Make a Blockout

A Blockout puts the right mass in the right place in plain clay, with accurate curves between views. What belongs depends on how close the camera comes (play or cutscenes): keep every form that carries likeness at that distance or that a neighbor fits against, and leave out smaller forms and surface relief (those wait for Refinement in `refining.md`), as well as fine lines, skin pores, stitching, flat seam lines, small trim and individual strands (a seam that shapes a form, such as a ridge or step where a sleeve meets a shoulder, belongs in Blockout). For a face seen up close, features like lids around the eyeball, both lips, nostril wings, ears and brow ridge are Blockout masses when the reference shows them.

Read `references.md` for **Reference set** rules. Any 3D tool works if exports meet them and the validations `glopper show` lists; `glopper tool clay-from-shapes` turns a short list of shapes into closed clay.

## The basics

Every model has these right from the first rough round to the last stage. `glopper tool turnaround-sheet --ruler` shows the first five on straight views; `glopper tool file-summary` prints the size.

1. **Real size** in meters.
2. **Y up, the front facing +Z** and the model's own left at +X.
3. **Standing on the ground at height 0, centered at the origin.** For a thing that is held, mounted or hung, note where its origin is and why.
4. **Neutral pose** for every skeletal mesh, with everything held standing free beside it (below).
5. **Left and right match wherever the design does.** Every difference is one the pictures show (a scar, a streak, a bag), never an accident of the photo's angle.
6. **What moves or comes off separately is its own part.**
7. **It reads as the right person, animal or thing at first glance:** age, build, sex and character, not a mannequin or somebody else.

### Neutral pose

A skeletal mesh keeps this pose from the first Blockout round to the finished rig: every later bend starts from it, and a closed fist or an arm against the body cannot be weighted or reused.

- **People and whatever is built like them:** body straight and facing front, weight even, neck and head upright, arms held out from the body in an A, elbows and knees very slightly bent, hands open and relaxed with the fingers apart, feet flat and pointing forward, a calm face with the mouth as the pictures show it at rest.
- **Animals** stand evenly on all their legs, head and tail relaxed. **Machines** have their joints in the middle or at their resting position.
- **Another rest pose** (such as a T) only when the project or the user names it.
- **The pose in a picture is never the pose of the model.** Compare on a posed copy or part by part ("Pose is not shape" in `references.md`).
- **Everything held, carried in a hand or put down is its own part,** standing free beside the body and touching no hand: staff, sword, cup, lantern. What is worn and stays on (belt, bag on its strap, hat) sits where it is worn. How a hand closes around a thing is shown on a posed copy in Game mesh and Rigging.

## Before shaping

1. **Confirm the description, tags and parts.** Confirm the description (how close the camera comes) and tags in `glopper show` (`start.md`). For a multi-part asset, add each separate part with `glopper add-part NAME PART blockout refine`. Add `--inside OTHER` for a part inside another one: it has to be approved first, and a new revision of it sends the outer part back to review. Make a likeness-carrying area that will likely need more rounds than the rest (such as a head) its own part so already approved parts stay untouched. Give each part its own source file too: editing a shared source file reopens already approved parts as well. Save each round in a folder of its own (such as `blockout-1/`, `blockout-2/`) using the same file names in every round, since comparing beside earlier rounds needs earlier files and `glopper tool join-parts` takes part names from the file names. Export each part to its own file and join them into the whole asset with `glopper tool join-parts`; omit parts for a one-part asset.
2. **Shape bare volume first** whenever an asset has clothes, hair, fur or leaves. Keep independent rigid accessories separate; put riding details (like a cuff) in their moving part.
3. **Start from simple shapes or a sound base model.** For forms hard to shape by feel (such as a realistic head, hand or animal), you may optionally start from a sound model of a similar subject (your own earlier work, or one whose license allows changing and shipping it; record source and license with `--file-info` when you hand it in). Start from its complete surface with its own finished features (for a head: its lids, lips, nose and ears) and bend that toward the pictures, large proportions first; never copy only its depth or outline onto an earlier form, which loses what makes it sound. Likeness must still come from the pictures, and never keep traits the pictures do not show.

## Techniques

Tag every technique that fits the asset (`start.md`):
- **Organic:** shape volume, continuous curves and the forms between landmarks (landmarks can fit while the shape between them is wrong). Compare inner lines as in "Landmarks and matching" in `references.md`.

  For realistic human heads, features must grow out of the masses beneath them (features set onto a smooth surface read as a mask): shape cheeks turning from a high point into a hollow, a jaw with a back edge (not an oval with a nose), a neck flaring into skull and shoulders, believable eyeballs (~24 mm across in adults) wrapped by lids, a mouth sitting on the curve of the teeth, nostril wings meeting the cheek in a crease, and ears with a rim and bowl. For realistic human hands, shape a palm with a thumb pad and fanning fingers (not parallel tubes). Any other subject (including stylized characters, animals or plants) takes its equivalent primary forms from its own references. Watch face expression too: brow and eye slant can turn a calm face angry while every landmark fits. On solid hair or fur, run the big locks or clumps along their real flow already (such as from crown to nape, around ears, or along the picture's parting or fur growth) and inspect the back as its own view, not only as a volume.
- **Hard surface:** hold exact sizes, flat planes, crisp edges, and clean fit and movement between parts.
- **Cloth:** shape thin closed sheets over the same body pose with and without the cloth, and inspect diagonal angles where cloth often flares. On straps, ribbons and other twisted bands, follow one face from end to end and confirm which side the picture shows at each turn, including from a diagonal.
- **Cards:** shape the bare form first, then the solid outer volume that flat cards will fill later; for trees, shape trunk and boughs first, then solid leaf clumps with gaps, also inspected from above.

## Shaping workflow

1. **Stop after the first rough round.** Shape the primary masses only, then look at the plain figure straight from the front, both sides and the back, not from the picture's camera. Go through "The basics" one by one, and through the big proportions: head to body, shoulders, limbs, hands, feet. Fix what is wrong or start again now, since every later round builds on it. Show this round on the page with `glopper live`.
2. **Then shape medium forms.** Push, add and subtract clay until they hold all around; detail cannot fix a weak base. On organic forms, masses flow continuously so separate shapes do not leave unintended steps or ledges (cheek into muzzle, shoulder into back, ear into head); on any smooth curved form, stacked sections can leave horizontal bands or rings, which are real shape faults. Inspect turned and raised views, since straight profiles hide both.
3. **Cut real depth.** Cut through-openings (such as armholes or handles) cleanly through, and carve hollows (such as eye or joint sockets) as real depth, never surface marks; inspect surrounding thickness and silhouette after every cut.
4. **Keep gaps and pivots clear.** Closed clay can still fuse (like merged fingers or a curled tip touching the body); inspect every gap, give loose things that rest on something (such as letters in a bag or fruit in a bowl) real support, and leave moving parts room around pivots (`glopper tool turned-part` shows from which angle a part cuts in). Take the range from the user's request and from how the thing is built; when the request says nothing, pick what it plainly has to do (a claw closes until its tips meet, a lid opens to see inside) and note it in the hand-in so the reviewer turns it the same way.
5. **Revise from the best round, not from scratch.** Fix the worst angle first and inspect its neighbors until the form holds all around. When revising a likeness-carrying part (face, hand), continue from its best earlier round (not always the latest), watch the whole part, and adjust each area with what it touches. Compare beside every earlier round from the same views (`glopper tool turnaround-sheet --earlier`, with `--around` and `--angle` for a close part), keeping a change only if it beats every earlier round; otherwise go back. If two reviews in a row fail the same part for likeness or volume, change approach (another starting model, better or missing pictures, another tool, or making it its own part) and note what changed and why.
6. **Reshape big faults, brush local ones.** Fix wrong proportions in base shapes; use `glopper tool clay-brush` with `glopper tool turnaround-sheet --ruler` for local dents or flats, then inspect neighboring angles.

## Changing an existing asset

Blockout is plain closed clay: if a model already has textures, a game mesh or a skeleton, tell the user this extension does not cover changing it yet and stop or agree on a plain clay copy (never strip the original). For that copy, close every open surface and export a new GLB from any 3D program without materials, textures, painted color, skeleton or animation; `glopper tool file-summary` confirms closed surfaces and plain clay, but cannot spot a leftover skeleton. Keep the original untouched, save a copy of the original in the asset's folder and attach it to Reference (`--attachments ORIGINAL.glb`) for the reviewer to compare with; render straight **Construction** views in Reference with `turnaround-views` and write the wanted change in reference `notes.md` so it wins (plus any change pictures). Go through "The basics" before anything else: when one is off, tell the user and put it right first, unless their project works with it as it is. Then name the smallest change, compare before and after side by side in one frame (`glopper tool turnaround-sheet --earlier ORIGINAL.glb`, adding `--around` and `--angle` for a close region) so untouched areas stay put, and still compare likeness against the reference (both versions can be wrong).

## Before handoff

Compare likeness-carrying parts (head or face, hands, paws, fins, mechanical joints, canopy) at their own size from front, side, turned and above beside the clearest picture; whole-asset views hide faults. When gray clay makes likeness feel off, `glopper tool picture-on-clay` (optional) separates color from shape; inspect bare clay first and never confirm a shape from the colored view.

Confirm closure and plain clay (`glopper tool file-summary`) and inspect multi-part contacts (`glopper tool part-contacts`: page one flags open ends stopping short and parts touching nothing first; `--only` compares shapes inside one part). Shape glass and clear shells hollow in opaque clay with real thickness; inspect inside with `--only` and `glopper tool cross-sections` (depth maps read through glass). `glopper tool depth-map` hints at faults inside a matching outline (good clay shows false marks too; confirm from another angle).

Fix what looks wrong by eye, then hand in with `glopper hand-in --stage blockout` and `--note` (naming both endpoints for any size you report), passing `--part PART` for a part, including revising an approved part named in a whole-asset review. Once every part is approved, join the approved part files in the order `glopper show` lists them (another order gives a different file) and hand in the whole without `--part`; do both again after any later approved part change, since Glopper marks the whole "Changed" but cannot spot an old joined file.
