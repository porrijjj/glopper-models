# Make or review a Game mesh

Game mesh turns approved clay into the light mesh a game draws and moves: far fewer triangles, the same form, clean bends and stored smooth and sharp edges. It starts after whole-asset Refinement approval and ends with a **bare mesh in plain clay**. Final texture coordinates, baking and final card pictures wait for [Materials](materials.md), which cuts only along existing edges and never moves a point.

Read [3D models](start.md) first. Any program works. Open every technique guide your model needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/faces-mesh`):

[Bodies and hands: Game mesh](bodies-mesh.md)

[Faces: Game mesh](faces-mesh.md)

[Hair and fur: Game mesh](hair-mesh.md)

[Cloth: Game mesh](cloth-mesh.md)

[Hard surface: Game mesh](hard-surface-mesh.md)

[Bending: Game mesh](bending-mesh.md)

[Models in parts: Game mesh and Materials](parts-later.md)

[Changing an existing model](changing-a-model.md)

**Flow:** Plan (`mesh-notes.md` and a clay copy) → Build over the clay copy → Set edges and pose to every limit → Inspect the export and ask for a review.

## 1. Plan before building

Keep `mesh-notes.md` beside the mesh for steps 1 to 5. An asset brought in with a finished mesh is not covered yet; see [Changing an existing model](changing-a-model.md).

1. **Say what the mesh has to do:** note closest camera distance and framing (such as "0.7 m, head and chest fill the frame") so reviewers weigh triangles against it, plus what the user wants. Look at how a shipped game of the same style and camera distance built a similar asset first (breakdowns, bare models or the game itself), without copying its design.
2. **List what moves, and how far:** do this before the budget, since it sets loops and hidden overlap; follow [Bending: Game mesh](bending-mesh.md) and keep the clay's neutral pose, or return to Blockout. For opening mouths, closing lids, layered eyes or simple faces, read [Faces: Game mesh](faces-mesh.md).
3. **Set the triangle budget:** without a project budget, explain your target by distance, count on screen together, engine limits and shipped games. Separate known counts from guesses, since published counts often omit equipment, platform or level of detail. Count character and props separately, and watch separate part count, which costs even sharing one material.
4. **Fix the clay in a copy first:** extract each part from the approved whole (`glopper tool join-parts --only`), not an older part file, because the whole may have shifted. Fix passed-on Refinement notes from `glopper show` in a clay copy; `glopper tool clay-brush` is for clay, never the mesh. Check an edited copy with `glopper tool file-summary CLAY.glb --out clay.png` before building on it: folded or crossing faces would bake as specks. Leave approved clay untouched or baking puts the old form back; a wrong big form returns to its stage.
5. **Decide what stays mesh and what gets baked:** anything changing outline, gap, contact, shadow or movement at closest distance stays mesh. Only surface relief gets baked; the bake list may be empty (hard surfaces often need no bake).

## 2. Build over the clay copy

6. **Build part by part,** mixing methods to suit each shape:

   | Way | Good for | Watch for |
   | --- | --- | --- |
   | Fewer build-script steps | Exact rigid sizes ([Hard surface: Game mesh](hard-surface-mesh.md)) | Fused or brushed clay |
   | Tube rings pulled onto clay | Limbs, necks, tails, sleeves with bend loops | Tube joins, deep folds, rings too close |
   | Good loops (`glopper tool mesh-from-loops`; only quad meshes licensed to modify and ship) | Faces, hands, bodies ([Faces: Game mesh](faces-mesh.md), [Bodies and hands: Game mesh](bodies-mesh.md)) | Deep post-Blockout nostrils, shallow nails, open ends, an outside mesh bringing its own look |
   | Cloth mesh (`glopper tool cloth-mesh`) | Cloth of all kinds ([Cloth: Game mesh](cloth-mesh.md)) | Strips under ~6× thickness, even rows, deep bends |
   | Automatic thinning | Still or far objects; bodies finished by hand | Pinched bends, slits, closed gaps, torn cloth |
   | By hand in a 3D program | Everything | Time |

   No automatic method makes a good face or joint alone. For hair, fur or cards, read [Hair and fur: Game mesh](hair-mesh.md); for parts and shared skin joins, read [Models in parts: Game mesh and Materials](parts-later.md).
7. **Spend points where they show:** outlines, curves, faces, hands and bends—few on flat, hidden or far areas. Reducing a whole part flattens small round features like bag corners, cords, feet and buttons or corners a jaw while leaving hidden faces dense (eye backs, ring folds, skull under a cap); thin only hidden faces and list every thinned spot in `mesh-notes.md`. Triangles are fine; nothing has to be four-sided. Run edges where seams hide (inner arms, under hair, behind straps, sharp edges), since Materials only cuts there, and keep rows that can drop out one by one for cleaner [LODs](lods.md).
8. **Set bend loops and clearances:** put loops across bends and keep rigid parts separate from bending skin via [Bending: Game mesh](bending-mesh.md); keep named rigid gaps clear and choose bevels versus sharp breaks via [Hard surface: Game mesh](hard-surface-mesh.md).
9. **Open the mesh only where no camera or pose looks inside:** drop unseen surfaces, including a body under permanent clothes (ask the user if unsure). Card rims and single-layer cloth are open by nature; list all other openings in `mesh-notes.md`.

## 3. Set edges, pose and inspect the export

10. **Set smooth and sharp edges after every cleanup and before saving poses,** since sharp edges split points and cleanups that drop unused points can silently recalculate shading. Round forms stay smooth and real edges sharp; hand-set shading for a look (such as broad planes on a stylized face) is fine when `mesh-notes.md` names it. `glopper tool sharp-edges` sets them by angle, line or box. If a dark smear still spreads from a crisp edge across a broad flat face, add a row of points where the clay becomes flat (a bake hides it only if that whole face is on the bake list).
11. **Pose moving parts to their limits:** follow [Bending: Game mesh](bending-mesh.md) for bare-mesh posing, `poses --clay` and `part-contacts --posed`, plus [Cloth: Game mesh](cloth-mesh.md) for layered garments and [Hair and fur: Game mesh](hair-mesh.md) for hair cards. Static meshes need no bend poses unless something turns; outline and shading decide.
12. **Inspect the exported file, never only the working file.** Before dropping any clay piece as hidden, inspect it from the side and below at closest distance. Exporters change shading: after each rebuild, run `glopper tool file-summary MESH.glb --stage mesh --clay CLAY.glb --out summary.png`, inspect its close-ups plus every other orange, pink (`--earlier CLAY.glb`) and purple spot, patch border and layer gap (soft pinches and thin, tiny or slanted gaps can go unmarked), and mend what shows. In Unity, keep Normals on `Import`, not `Calculate`. Keep existing texture coordinates for Materials.

## 4. Before the review

Compare mesh beside clay copy with `glopper tool turnaround-sheet --earlier`, drawing triangles at closest and usual distances (`--distance`, with `--around` for close framing; use three columns—approved clay, clay copy, mesh—if you edited the copy). Check the export with `glopper tool file-summary MESH.glb --stage mesh --clay CLAY.glb --out summary.png` (without `--stage`, openings fail), run `glopper validate NAME` and check the rest in `glopper show`.

Attach one bare-mesh GLB in plain clay (two-sided is fine), with `--supporting` for the clay copy, `poses.json` and posed models, rough-strands version if cards exist, `mesh-notes.md` and working file. Once every part is Done, join and ask for whole-asset review via [Models in parts: Game mesh and Materials](parts-later.md).

## Review a Game mesh

Follow [Review any stage](findings.md) for look order, verdict rules and finding format, plus the Checks in each fitting technique guide:

1. **Mesh alone:** all around and at closest and usual distances (`turnaround-sheet --distance` with `--around` for the framing in `mesh-notes.md`). Outlines and curves must stay round there; flats only a closer crop shows are no fault.
2. **Beside approved clay** in one frame, and beside the reference where a note asked for a change. Confirm a note explains every clay-copy change, read the bake list before calling detail missing, and verify each item lies on the surface.
3. **Triangles:** weigh outlines, bends and flats against budget and distance. Never fail a mesh for count alone.
4. **Stored edges and missing pieces,** lit from both sides: run `glopper tool file-summary MESH.glb --stage mesh --clay CLAY.glb --out summary.png` yourself (never trust the maker's alone) and check its close-ups plus every other orange, pink (`--earlier CLAY.glb`) and purple spot, patch border and layer gap from the side and below, with facets on round forms, dark smears beside flats and softened sharp edges. Fail creases, pinches, scratches or missing visible pieces. Streaks staying under `turnaround-sheet --no-hollows` are in the mesh.
5. **Openings:** confirm each opening is intentional and no camera or pose looks inside (`file-summary --stage mesh` marks open edges blue and other faults red).
6. **Technique checks and notes:** run the Game mesh Checks in [Bending: Game mesh](bending-mesh.md), [Hard surface: Game mesh](hard-surface-mesh.md), [Cloth: Game mesh](cloth-mesh.md) and [Hair and fur: Game mesh](hair-mesh.md) where they apply, and check every passed-on note by name.

Fail when a fault shows in play or cutscenes, or Materials or Rigging must change the rest mesh (move, add or reconnect points); separate mesh faults from bend faults via [Bending: Game mesh](bending-mesh.md). Texture-only issues wait for [Materials](materials.md).
