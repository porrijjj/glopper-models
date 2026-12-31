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
   | Rings along a limb, neck, tail or sleeve, pulled onto the clay | Tube-like forms, with loops right at bends | Where tubes meet, and deep folds |
   | Good loops pulled onto the clay (`glopper tool mesh-from-loops`; any outside quad mesh must be licensed to modify and ship) | Faces, hands, bodies (and animals with a matching quad mesh) | Deep nostrils carved after Blockout, shallow nails, open ends, or an outside mesh's look |
   | Automatic thinning | Still or far objects; bodies too, if started from clean flow and finished by hand | Pinched bends, slits, closing small gaps |
   | By hand in a 3D program | Everything | Time |

   No automatic method makes a good face or joint alone. Never promise a talking face without trying it posed.
7. **Spend points where they show.** Put them on outlines, curves, faces, hands and bends, and few on flat, hidden or far areas. When reducing, small round parts (bag corners, cords, feet, buttons) lose their roundness while hidden places (backs of eyes, folds at rings, a head under a cap) stay dense. Take points only from hidden faces so the visible outline of the same part stays round (a head thinned as a whole gets corners along the jaw). List every place that lost triangles in `mesh-notes.md`. Triangles are fine; nothing has to be four-sided. Help later stages in two ways: run edges where seams can hide (inner arms, under hair, behind straps, along sharp edges), since Materials can only cut there, and keep points in rows that can drop out one by one for cleaner far copies.
8. **Put loops across every bend,** closer in the middle. Shoulders, hips and other limb joins tear first and need the most care. Twisting parts (such as a forearm when the hand turns) need loops along their whole length so twist spreads evenly. Give loops and room for the whole range from step 2. Skin that bends together is one surface; hard things (teeth, buckles, armor) stay separate so they do not bend like rubber.
9. **Keep every gap reviews named, then turn the part again.** Fewer points cut corners and can jam parts; give hidden faces more room, never the visible curve.
10. **Open the mesh only where no camera or pose looks inside.** Unseen surfaces can go, even a whole body under clothes that never come off, leaving only the visible parts; ask the user when the request leaves that open. Card rims and single-layer cloth are open by nature. Name every other opening in `mesh-notes.md`.

## 3. Set edges, pose and inspect the export

11. **Set smooth and sharp edges before saving poses,** since sharp edges split points. Round forms stay smooth and real edges sharp. Hand-set shading for a look (such as broad planes on a stylized face) is fine when `mesh-notes.md` names it. `glopper tool sharp-edges` sets them by angle, line or box.
12. **Try every joint to its limits on the bare mesh,** covering the step-2 list in every direction and multi-joint combination (a walk or wave proves little). Pose a copy with a throwaway skeleton (`glopper tool poses --stills FOLDER`) or script (`glopper tool turned-part` renders only and skips open parts). Twist and bend, saving plain stills with exact point and triangle order (check triangle lists, not counts; exporters can reorder them), and re-save if mesh or edges change. On hair cards, turn the skull whole (only the neck bends), moving each card with its root's skin—never by height, which stretches strips into a ridge—letting lower strips partly follow the neck; turn both ways and measure the longest strip's stretch. Inspect below and behind (hidden ends, hair stretch), check poke-throughs (`glopper tool part-contacts MODEL.glb --posed POSES`; caps small openings, skips open sheets), and save a mid-way step for tight reaches.

    Test poses are discarded once they prove the mesh can bend: if a pose looks wrong but the points are there for the shape, note pose, place and amount in `mesh-notes.md` for Rigging and move on. Reshape only enough to prove the mesh works, listing reshaped spots for Rigging.
13. **Inspect the exported file, never only the working file.** Exporters change shading. Engines can too: in Unity, keep Normals on `Import` so it does not use `Calculate`. Keep existing texture coordinates for Materials.

## Techniques

- **Organic:** follow anatomy with loops and spend more on joints, face and hands, with loops around moving eyes and mouth. Short fur stays a smooth body until Materials; only manes, tail tips and long tufts need cards or solid clumps.
- **Hard surface:** choose per edge between narrow rounded bevels where light catches and clean sharp breaks. Rigid parts need only round outlines, clean shading and their gaps.
- **Cloth:** keep folds that change the outline. Keep the coat's full form even for simulation, which can use its own simpler mesh. Remove the body underneath only where no pose uncovers it.
- **Cards:** note hair type (straight, wavy, curly, coiled) in `mesh-notes.md` first, since it sets card shape. Hair may take a large share of triangles; weigh cover, flow and outline here.
  - **Rough strands first:** before placing many cards, try a simple throwaway strand or leaf picture with texture coordinates in a few spots (for hair: one curl, one temple and a patch of the nape). Bare strips hide which roots survive cut-out, which clumps merge and where tips float. Materials draws the final picture.
  - **Shape:** follow the pictures' flow, since hair-card clay sets only overall shape and hairline (for short or tied hair, `glopper tool hair-cards` lays flow cards from a hairline and a few places, leaving only style locks—forelock, big curls, tail—to draw; judge drawn curls with `--quick` before the full run). A straight strip with a curly picture still reads straight. On short wavy hair, cards bent sideways along the wave read better than rolled ones, which looked braided. A curl leaving the outline needs a card on edge.
  - **Layers:** build over the bare form in layers: full skin cover, flow, shape, then hairline and a few loose hairs. Thin strands vanish first when small, so the overall form must hold without them; inspect with loose hairs hidden so they do not mask bald spots.
  - **Placement:** start every card in the skin or under another card, follow the flow and end in a tip. Leave the reference's air between clumps and break up the hairline. Never draw neighboring locks side by side with the same width and end: vary their lengths and widths (about half to one and a half times) and let every second one cross over its neighbor near the tip, since even bundles and clean edges give hair away up close.
- **Solid hair or fur:** keep hollow clumps sunk into the scalp with round outer curves and tips; open their hidden ends.
- **Multi-part:** build each part alone and ask for its review. Add this stage with `glopper set-part NAME PART --stages STAGE`, repeating every stage the part already has (the option replaces the list). For a part without a Refinement (such as hair that becomes cards), also run `glopper plan NAME mesh --part PART --after refine` so its Game mesh waits for the whole asset's Refinement and the refined head. Where two parts share one skin (such as a neck), match their points and shading along the join; join and turn them together before attaching the whole.
- **Static mesh:** no bend poses unless something turns; outline and shading decide.
- **Skeletal mesh:** loops, posed models, mouth and lids are most of the work. When only rigid parts move, turning them and their gaps matter most.

## 4. Before the review

Compare the mesh beside the clay copy in one frame (`glopper tool turnaround-sheet --earlier`), close, small and with triangles drawn. If you edited the clay copy, show approved clay, clay copy and mesh in three columns. Inspect the exported file with `glopper tool file-summary --stage mesh` (without the stage, openings count as faults), then run `glopper validate NAME` and check the remaining validations `glopper show` lists.

Attach one bare-mesh GLB in one plain clay material (two-sided is fine), plus `--supporting` for the clay copy, posed models, rough-strands version (if cards exist), `mesh-notes.md` and the working file. Say in your note how each passed-on note was settled. Once every part is Done, join them, attach the whole and ask for its review (`making.md`).

## Review a Game mesh

Follow the look order (basics first), likeness fault line and finding format from `reviewing.md`, then inspect:

1. **The mesh alone:** all around, small, and at its real size on screen, through a camera with perspective at the closest distance and framing in `mesh-notes.md`. Do outlines and curves stay round there? Flats that only a closer crop shows are no fault.
2. **Beside the approved clay** in one frame, and beside the reference where a note asked for a change. Does a note explain every difference in the clay copy? Read the bake list before calling detail missing, and confirm each one really lies on the surface.
3. **The triangles:** on outlines, across bends, on flat areas. Do they fit the budget and that distance? Never fail a mesh for count alone.
4. **The stored edges,** lit from both sides: facets on round forms, dark smears beside flat faces, softened sharp edges. A streak that stays with `glopper tool turnaround-sheet --no-hollows` is in the mesh.
5. **Every opening:** is it there on purpose, and can any camera or pose look in? In `glopper tool file-summary --stage mesh`, open edges are blue places to look at while other faults stay red.
6. **The posed models:** check the joint list against the request, trying missing directions or combinations first (at least one). Inspect inner bends, look below and behind for uncovered holes, and check poke-throughs (`glopper tool part-contacts --posed`). Separate mesh faults from bending faults (below), and confirm `mesh-notes.md` lists reshaped spots and Rigging notes.
7. **Rigid parts:** turn them through their range (`glopper tool turned-part`) and measure every gap the last review named.
8. **Cards,** bare and with rough strands, from behind, above and both sides, plus once with loose hairs hidden. Do curls live in card shape, and does the form hold without loose hairs? Watch for skin showing through, cut ends, repeating rows and cards standing off or crossing the flow.
9. **Every passed-on note by name:** settled, half settled or still there.

Fail when a fault shows in play or a cutscene, or Materials or Rigging would have to move, add or reconnect a point. A bad pose fails only when the mesh causes it (too few points, loops crossing the fold, or parts colliding under a good bend); if moving existing points gives the shape, it is the bending (weights, joint order, missing correction, lids shy of shut)—pass with a Rigging note naming pose, place and amount. Texture-only issues wait for Materials.
