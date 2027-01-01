# Make or review a Game mesh

Game mesh turns approved clay into the light mesh a game draws and moves: far fewer triangles, the same form, clean bends and stored smooth and sharp edges. It starts after whole-asset Refinement approval and ends with a **bare mesh in plain clay**. Final texture coordinates, baking and final card pictures wait for Materials, which may cut along existing edges and never moves a point.

Read `start.md` (`glopper guide models/start`) first. Any program and workflow is fine. An asset brought in with a finished mesh is not covered yet: tell the user and stop.

**Flow:** Plan (`mesh-notes.md` and a clay copy) → Build over the clay copy → Set edges and pose to every limit → Inspect the export and ask for a review.

## 1. Plan before building

Keep `mesh-notes.md` beside the mesh for steps 1 to 5.

1. **Say what the mesh has to do:** the closest camera distance and how much of the asset fills the frame (such as "0.7 m, head and chest fill the frame"), since reviewers weigh triangles against it, plus what the user wants it to do. Look at how a shipped game built a similar asset first ("See how real games build it" in `references.md`).
2. **List what moves, and how far.** Do this before the budget, since it sets where loops and hidden overlap go. Give every joint its range in each direction from what the user wants it to do, how the body is built (a knee bends one way, a shoulder nearly every way) and what the design allows (such as armor or a tight sleeve). Say how each range is meant, since joint angle, direction from the body and final hand position give different numbers. Name multi-joint moves that push several joints to their limits together. Name what never moves; it needs no ranges. Where a part has to sit inside another (such as a leg in a boot collar), note which stays inside which, and over what stretch. Rigging uses this same list.

   An opening mouth needs an inside; closing lids need an edge over a separate eyeball; turning parts need their own shape and room. A close-up eye is built in layers here: the iris sits behind a clear outer layer, with a narrow wet-line strip along the lid. Keep that outer layer as a separate shape, and show the eye once without it since it hides the iris in plain clay. None of this can be added later without rebuilding. A drawn or simple-shape face stays that way: add no lids or lips, and note how it blinks (such as another picture or a flattened eye).

   The mesh keeps the clay's neutral pose ("Neutral pose" in `making.md`), so both share place, size and pose; clay in any other pose goes back to Blockout. A hand closing around what it holds is one of the posed models.
3. **Set the triangle budget.** Without a project budget, choose a number and explain it: that distance, how many appear on screen together, engine limits and what similar shipped games spend. Published counts often omit equipment, platform or level of detail, so separate what is known from guesses. Count character and props separately, and watch the count of separate parts, which also costs even when sharing one material.
4. **Fix the clay in a copy first.** Take each part out of the approved whole (`glopper tool join-parts --only`), not from its older part file: the whole may have shifted since, and neighbors would no longer line up. Review every passed-on Refinement note (`glopper show`, under "Previous completed steps") and fix each form change in a clay copy (`glopper tool clay-brush` is for clay, never the mesh). Leave the approved clay untouched; otherwise baking puts the old form back onto the new mesh. A wrong big form returns to its own stage.
5. **Decide what stays mesh and what gets baked.** Anything that changes an outline, gap, contact, shadow or movement at the closest distance stays mesh. Only surface relief can be baked. The bake list may be empty: hard surfaces often need no bake.

## 2. Build over the clay copy

6. **Build part by part.** Mix methods to suit each shape:

   | Way | Good for | Watch for |
   | --- | --- | --- |
   | Re-run your build script with fewer steps | Hard surface with exact sizes | Clay fused or brushed afterwards |
   | Rings along a limb, neck, tail or sleeve, pulled onto the clay | Tube-like forms, loops right at bends | Tube joins, deep or angled folds, rings too close together |
   | Good loops pulled onto the clay (`glopper tool mesh-from-loops`; any outside quad mesh must be licensed to modify and ship) | Faces, hands, bodies (and animals with a matching quad mesh) | Deep nostrils carved after Blockout, shallow nails, open ends, or an outside mesh's look |
   | Cloth mesh from refined cloth clay (`glopper tool cloth-mesh`) | Cloth of all kinds: keeps folds whole, clean hems | Strips under ~6× thickness, even rows; deep bends (elbow, knee, hip) can still cross, so pose sleeves and trousers |
   | Automatic thinning | Still or far objects; bodies if started from clean flow and finished by hand | Pinched bends, slits, closed gaps, jagged or torn cloth |
   | By hand in a 3D program | Everything | Time |

   No automatic method makes a good face or joint alone. Never promise a talking face without trying it posed.
7. **Spend points where they show:** outlines, curves, faces, hands and bends—few on flat, hidden or far areas. Reducing a whole part flattens small round features (bag corners, cords, feet, buttons) or corners a jaw while leaving hidden faces dense (eye backs, ring folds, skull under a cap); thin only hidden faces and list every thinned spot in `mesh-notes.md`. Triangles are fine; nothing has to be four-sided. Run edges where seams hide (inner arms, under hair, behind straps, sharp edges), since Materials only cuts there, and keep rows that can drop out one by one for cleaner far copies.
8. **Put loops across every bend,** denser in the middle—limb joins (shoulders, hips) tear first. Twisting parts (like a forearm) need loops along their full length. Size loops and room for the whole step-2 range. Bending skin stays one surface; rigid parts (teeth, buckles, armor) stay separate so they never bend like rubber.
9. **Keep every gap reviews named, then turn the part again.** Fewer points cut corners and can jam parts; give hidden faces more room, never the visible curve.
10. **Open the mesh only where no camera or pose looks inside.** Drop unseen surfaces—even a body under permanent clothes (ask the user if unsure). Card rims and single-layer cloth are open by nature; list all other openings in `mesh-notes.md`.

## 3. Set edges, pose and inspect the export

11. **Set smooth and sharp edges before saving poses,** since sharp edges split points. Round forms stay smooth and real edges sharp. Hand-set shading for a look (such as broad planes on a stylized face) is fine when `mesh-notes.md` names it. `glopper tool sharp-edges` sets them by angle, line or box.
12. **Try every joint to its limits on the bare mesh,** covering the step-2 list in every direction and multi-joint combination (a walk or wave proves little). Bend unrigged parts directly with placed joints (`glopper tool poses MODEL.glb --poses poses.json --clay CLAY.glb --stills FOLDER`; re-save if mesh or edges change). Pass neighboring or layered parts together from their latest approved files (`glopper show NAME --stage mesh --part PART`), never an older folder. `--clay` bends the clay copy the same way below each pose: corners only on the mesh (such as a bent wrist's back, missed by crossing and contact checks) mean too few points, while flaws on both belong to the bend. Inspect below and behind, check poke-throughs (`glopper tool part-contacts MODEL.glb --posed FOLDER`; pass the whole model or parts closing openings so visibility holds), and save a mid-way step for tight reaches. (`glopper tool turned-part` renders only and skips open parts.) On hair cards, turn the skull whole (only the neck bends), moving each card with its root's skin—never by height, which stretches strips into a ridge—letting lower strips partly follow the neck; turn both ways and measure the longest strip's stretch.

    The placed joints only test the mesh (saved poses are attached for review; Rigging builds the real skeleton): if a pose looks wrong—however far off—yet its points can make the shape, note pose, place and amount in `mesh-notes.md` for Rigging. Reshape only enough to prove the mesh works, listing reshaped spots.
13. **Inspect the exported file, never only the working file.** Exporters change shading—inspect any purple thin-triangle spots in `glopper tool file-summary --stage mesh` up close and mend those that show as scratches. Engines can change shading too: in Unity, keep Normals on `Import` instead of `Calculate`. Keep existing texture coordinates for Materials.

## Techniques

- **Organic:** follow anatomy with loops and spend more on joints, face and hands, with loops around moving eyes and mouth. Short fur stays a smooth body until Materials; only manes, tail tips and long tufts need cards or solid clumps.
- **Hard surface:** choose per edge between narrow rounded bevels where light catches and clean sharp breaks. Rigid parts need only round outlines, clean shading and their gaps.
- **Cloth:** use `glopper tool cloth-mesh` (usually closer to the clay than hand-made trial meshes, with fewer self-crossings in most poses; two-sided material) or hand-made loop rows across bends—never automatic thinning. On a shirt, ~6,000 triangles look angular without a bake, 14,000 look clean. By hand, keep outline folds (turn quad diagonals only where clearly closer to clay) and smooth baked-only seams out. Keep full form even for simulation (uses its own simpler mesh), pose layered garments together in `glopper tool poses` (deep bends can still cross), and drop covered surfaces only where no pose uncovers them.
- **Cards:** note hair type (straight, wavy, curly, coiled) in `mesh-notes.md` first for card shape; weigh cover, flow and outline against triangles.
  - **Rough strands first:** test a throwaway strand/leaf texture on a few spots (hair: curl, temple, nape)—bare strips hide cut-out roots, merged clumps and floating tips; Materials draws final strands. View cut-out strands with `glopper tool textured-views STRANDS.glb --distance 0.7 --around X Y Z HEIGHT` (`turnaround-sheet` shows bare strips only).
  - **Shape:** follow reference flow—clay sets only overall shape and hairline (for short or tied hair, `glopper tool hair-cards` lays flow cards, leaving style locks—forelock, curls, tail—to draw; check them with `--quick` first). Straight strips read straight despite curly textures; on short wavy hair, sideways-bent cards beat rolled ones (braided). Set outline curls on edge all around, turned varied ways, checking sides and in-between angles (not just the picture's); avoid matching crescents or horn-like pairs.
  - **Layers:** layer skin cover, flow, shape, hairline, then loose hairs. Thin strands vanish small, so form must hold without them—check with loose hairs hidden so bald spots show.
  - **Placement:** root cards in skin or tucked under a wave at very different heights (level rows atop waves, as at the nape, read as a fringe), follow flow and taper cleanly—inspect temples, nape and behind both ears up close with strands on for square, stepped ends. Keep reference air between clumps; vary neighbor lengths/widths (0.5–1.5×) and cross every second lock near its tip.
- **Solid hair or fur:** keep hollow clumps sunk into the scalp with round outer curves and tips; open their hidden ends.
- **Multi-part:** build each part alone and ask for its review. Add this stage with `glopper set-part NAME PART --stages STAGE`, repeating every stage the part already has (the option replaces the list). For a part without a Refinement (such as hair that becomes cards), also run `glopper plan NAME mesh --part PART --after refine` so its Game mesh waits for the whole asset's Refinement and the refined head. Where two parts share one skin (such as a neck), match their points and shading along the join; join and turn them together before attaching the whole.
- **Static mesh:** no bend poses unless something turns; outline and shading decide.
- **Skeletal mesh:** loops, posed models, mouth and lids are most of the work. When only rigid parts move, turning them and their gaps matter most.

## 4. Before the review

Compare mesh beside clay copy (`glopper tool turnaround-sheet --earlier`) with triangles drawn and at the closest and usual distances (`--distance`, with `--around` for close framing; three columns—approved clay, clay copy, mesh—if you edited the copy). Check the export with `glopper tool file-summary --stage mesh` (without `--stage`, openings fail), run `glopper validate NAME` and check the rest in `glopper show`.

Attach one bare-mesh GLB in plain clay (two-sided is fine), with `--supporting` for the clay copy, posed models, rough-strands version (if cards exist), `mesh-notes.md` and working file; note how each passed-on note was settled. Once every part is Done, join, attach and ask for whole-asset review (`making.md`).

## Review a Game mesh

Follow the look order (basics first), likeness fault line and finding format from `reviewing.md`, then inspect:

1. **The mesh alone:** all around, and at the closest and usual distances (`glopper tool turnaround-sheet --distance`, with `--around` for the framing in `mesh-notes.md`). Do outlines and curves stay round there? Flats that only a closer crop shows are no fault.
2. **Beside the approved clay** in one frame, and beside the reference where a note asked for a change. Does a note explain every difference in the clay copy? Read the bake list before calling detail missing, and confirm each one really lies on the surface.
3. **The triangles:** on outlines, across bends, on flat areas. Do they fit the budget and that distance? Never fail a mesh for count alone.
4. **The stored edges,** lit from both sides: facets on round forms, dark smears beside flat faces, softened sharp edges, and any purple thin-triangle spots from `file-summary --stage mesh` up close (fail ones showing as scratches). Streaks staying under `glopper tool turnaround-sheet --no-hollows` are in the mesh.
5. **Every opening:** is it there on purpose, and can any camera or pose look in? In `glopper tool file-summary --stage mesh`, open edges are blue places to look at while other faults stay red.
6. **The posed models:** check the joint list against the request, trying missing directions or combinations first (at least one). Inspect inner bends, look below and behind for uncovered holes, and check layers and poke-throughs (`glopper tool part-contacts --posed FOLDER` with the whole model). Inspect bent outlines from the side (crossing and contact checks miss flat corners); to tell a mesh fault from a bend fault (below), run `glopper tool poses --clay` to compare the clay copy in the same bend—corners only on the mesh mean too few points, while flaws on both belong to the bend. Confirm `mesh-notes.md` lists reshaped spots and Rigging notes.
7. **Rigid parts:** turn them through their range (`glopper tool turned-part`) and measure every gap the last review named.
8. **Cards,** bare and with rough strands (`textured-views --distance --around`), from behind, above, sides and in between, plus loose hairs hidden. Inspect temples, nape and behind ears up close with strands on for square, stepped ends. Do curls hold shape all around without loose hairs? Watch for bare skin, cut ends, level rows, matching crescents, and cards standing off or crossing flow.
9. **Every passed-on note by name:** settled, half settled or still there.

Fail when a fault shows in play or cutscenes, or Materials or Rigging must change the rest mesh (move, add or reconnect points). A bad pose fails only when the rest mesh causes it (too few points, loops crossing a fold, or parts colliding under a good bend); if existing points could form the shape, any flaw is bending (weights, joint order, missing fix, lids shy of shut)—pass with a Rigging note (pose, place, amount). Texture-only issues wait for Materials.
