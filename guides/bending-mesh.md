# Bending: Game mesh

Covers joint ranges, bend loops and bare-mesh test poses for any moving model—person, animal or machine.

## Plan ranges and loops

List what moves in `mesh-notes.md` before the triangle budget (Rigging reuses this list):

- Give each joint its range in every direction from the request, how it is built—knee, shoulder or hinge pin—and design limits (armor, tight sleeve).
- Say how each range is meant, since joint angle, direction and end position differ.
- Name combined moves pushing several joints together, including a hand closing around what it holds.
- Name what never moves, and any overlap stretch where one part sits inside another (such as a leg in a boot collar).

Keep the clay's neutral pose, or return to Blockout. Put loops across bends, denser in the middle; limb joins tear first and automatic thinning fails joints. Give twisting parts like a forearm loops along their full length. Keep bending skin one surface, keep rigid parts separate, and set smooth and sharp edges before saving poses.

## Pose the bare mesh

Test every joint to its limits in each direction and combined move (a walk proves little); static meshes need poses only if something turns.

- **Placed joints:** Bend unrigged parts with placed joints (`glopper tool poses MODEL.glb --poses poses.json --clay CLAY.glb --stills FOLDER --out poses.png`; re-save if mesh or edges change), passing layered or neighboring parts from their latest approved files (`glopper show NAME --stage mesh --part PART`), never an older folder. If a nearby joint bends a firm part or pulls a small loose piece off, limit which joints move it with `"follows"` in `poses.json` (giving touching layers their shared joints; see `glopper tool poses --help`).
- **Real picture first:** where something bends, folds or slides, put a real picture of the same movement beside each extreme pose (from Reference or found now, using `"picture"`, `"angle"`, and `"crop"` for a small figure in a wide photo) before judging bends or layers (a stiff part that only moves along, like a buckle, helmet or belt, needs no photo—only check it stays in place and cuts into nothing); when no photo shows the whole pose, use one showing the same joint at that end (two pictures for a combined pose, or the nearest real animal or person for an invented creature). If a pose does not read like the picture, mend the bend first (raised arms on a person need the collarbone to rise; trunk, shoulder blades and pelvis move along in most big poses), and try moving the test joint itself with the same turns if skin creases, stretches or thins near it—then check a pose bending the other way too. If it still misses, it is a mesh fault only when you can point at the cause in the rest mesh (too few points at the bend, loops crossing a fold, or parts colliding under a good bend). Otherwise the test bend is at fault—whether the tool guessed wrong where limbs stand close, or a deep fold needs one surface to slide over another (a helper bone or corrective shape in Rigging)—so note the pose and place for Rigging and move on, never rebuilding a mesh for it.
- **Mesh vs bend fault:** once the pose reads right, `--clay` bends the clay copy below it. Corners only on the mesh (like bent wrist-back corners, missed by crossing checks) mean too few points; flaws on both belong to the bend.
- **Layers and contacts:** Only in a pose that reads right do bend, layer and poke-through checks count: inspect below and behind, save a mid-way step for tight reaches, and run `glopper tool part-contacts MODEL.glb --posed FOLDER --out contacts.png` (whole model, or parts closing openings so visibility holds; `glopper tool turned-part` renders only and skips open parts).
- **Hair cards:** Placed joints have not been tried on hair cards; for posing hair cards, see "Cards" in [Hair and fur: Game mesh](hair-mesh.md).
- **What stays for Rigging:** placed joints only test the mesh; saved poses stay attached. A small flaw that only better weights would fix goes in `mesh-notes.md` (pose, place, amount)—never a pose that does not read like its picture. Reshape only enough to prove the mesh works, listing reshaped spots.

**Check:** Check ranges against the request and try a missing direction or combination yourself, not just the maker's stills. Where something bends, folds or slides, hold each extreme pose beside a real picture (Reference or your choice) before judging bends or layers; if it reads wrong, mend the bend in `poses.json` (or your own) and write the change in your review for Rigging. Once it reads right, check inner bends, side outlines, and holes below and behind (`part-contacts` on the whole model; `poses --clay` for mesh vs bend). Never fail a bad bend alone—fail mesh faults (too few points, wrong loops, collisions under a good bend) and pass small weight-fixable flaws with a Rigging note.
