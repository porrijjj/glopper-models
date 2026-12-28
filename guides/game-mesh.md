# Make or review a Game mesh

Game mesh turns the approved clay into the light mesh a game draws and moves: far fewer triangles, the same form, bends where it has to bend, and smooth and sharp edges stored in the file. It starts after whole-asset Refinement approval and ends with a **bare mesh in plain clay**. Texture coordinates, baking and the pictures on cards belong to Materials, which may cut the mesh along edges it already has but never moves a point.

Any program and any way of working is fine. An asset brought in with a finished mesh is not covered yet: tell the user and stop.

## Plan before building

Keep a `mesh-notes.md` beside the mesh for what steps 1 to 4 decide.

1. **Say what the mesh has to do.** Write down how close the camera comes, what the user wants it to do, and the triangle budget if the project has one. Without a budget, choose a number and say why: how close it is seen, how many like it are on screen at once, what the engine takes (some are made for very dense meshes), and what similar shipped games spend. Look at how a shipped game built a similar asset first ("See how real games build it" in `references.md`).
2. **Fix the clay in a copy first.** Go through every note the Refinement reviews passed on (`glopper show`, under "Previous approved steps") and fix each one that changes a form in a copy of the clay (`glopper tool clay-brush` is for clay, never for the mesh). The approved clay stays untouched. Otherwise the bake puts the old form back onto the new mesh. A wrong big form goes back to its own stage.
3. **Decide what moves, and how far.** List every joint with its range in each direction. The range comes from what the user wants the character or machine to do, how its body is built (a knee bends one way, a shoulder nearly every way) and what the design allows, such as armor or a tight sleeve. Pictures of extreme movement give ideas and set no limits. Name what never moves; it needs none of this. Rigging uses the same list.

   A mouth that opens needs an inside, lids need an edge that can close over a separate eyeball, and a part that turns needs its own shape and room. An eye seen close is made in layers here: the iris lies behind a clear outer layer, and a narrow strip along the lid becomes its wet line. Keep the outer layer as a piece of its own, and since it hides the iris in plain clay, show the eye once without it. None of this can be added later without building again. If the rest pose has to change (joints about halfway through their movement bend best), change it in the clay copy too, so mesh and clay always share place, size and pose.
4. **Decide what stays mesh and what gets baked.** Whatever changes an outline, a gap, a contact, a shadow or a movement at the closest distance stays mesh. Only what lies on the surface can be baked. The bake list may be empty: hard surfaces often need no bake at all.

## Build

5. **Build over the clay copy, part by part.** Use what suits the shape, and mix freely:

   | Way | Good for | Watch for |
   | --- | --- | --- |
   | Run your own build script again with fewer steps | Hard surface with exact sizes | Clay that was fused or brushed afterwards |
   | Rings along a limb, neck, tail or sleeve, pulled onto the clay | Anything like a tube, with loops right at the bends | Where tubes meet, and deep folds |
   | A finished mesh with good loops, pulled onto the clay (its license must allow changing and shipping it) | Faces, hands, bodies | Its own look staying behind |
   | Automatic thinning | Things that stay still or far away; bodies too, from a clean mesh with good flow and finished by hand | Pinched bends, slits, small gaps closing |
   | Automatic four-sided faces | A start for soft shapes | Loops around eyes and mouth, thin parts |
   | By hand in a 3D program | Everything | Time |

   No automatic way makes a good face or joint on its own. Do not promise a talking face without trying it posed.
6. **Spend points where they show.** Put them on outlines, curves, faces, hands and bends, and few on flat, hidden or far areas. Triangles are fine, and nothing has to be four-sided. Two things help the stages that follow: let edges run where a seam can hide (inner arms, under hair, behind straps, along sharp edges), since Materials can only cut there, and keep points in rows that can be left out one by one, since that makes better far versions than automatic thinning.
7. **Put loops across every bend,** closer together in its middle. Shoulders, hips and every other place where a limb meets the body tear first and need the most care. A part that twists, such as a forearm when the hand turns, needs loops along its whole length so the twist can spread. Give loops and room for the whole range from step 3, not for the easy half. Skin that bends together is one surface; hard things (teeth, buckles, armor) stay separate so they do not bend like rubber.
8. **Keep every gap the reviews named, then turn the part again.** Fewer points cut corners, so parts can jam. Give the hidden faces more room, never the visible curve.
9. **Open the mesh only where no camera or pose looks inside.** Surfaces nobody ever sees can go. The rims of cards and of cloth with one layer are open by nature. Name every other opening in `mesh-notes.md`.
10. **Try every joint to its limits on the bare mesh,** in each direction it has, then several joints at once as they really move together. Go through the list from step 3 until the poses cover it. Use a throwaway skeleton, a script or the rough bend in `glopper tool turned-part`. Twist as well as bend, and save each pose as a plain still model of its own, so every tool and reviewer can look at it. Turned part and `glopper tool part-contacts` skip open parts, so turn those yourself. Rigging makes the real skeleton later.
11. **Set smooth and sharp edges.** Round forms are smooth and real edges sharp. Rounded edges often look best when the large faces decide the shading. Shading set by hand for a look, such as broad planes on a stylized face, is fine when `mesh-notes.md` names it. `glopper tools` lists the tool that sets edges by angle or by name.
12. **Look at the exported file, never only at the working file.** Exporters change shading. An engine can too: in Unity, keep Normals on `Import`, not `Calculate`. A mesh that already has texture coordinates keeps them for Materials.

## Techniques

- **Organic:** follow the anatomy with the loops, and give joints, face and hands more than the rest. Loops go around the eyes and the mouth when they move. Short fur is a smooth body whose fur comes in Materials; only manes, tail tips and long tufts need cards or solid clumps.
- **Hard surface:** choose for each edge: narrow and rounded where light catches it, or clean and sharp. How round depends on its size on screen. Rigid parts need no loops, only round outlines, clean shading and their gaps.
- **Cloth:** lay the faces along the cloth and its folds, and keep folds that change the outline. One layer is enough where no camera sees the back; turn visible rims inward so they look thick. Do not thin the coat for the simulation, which can use a simpler mesh of its own. Remove the body underneath only where no pose uncovers it.
- **Cards:** write the hair type (straight, wavy, curly, coiled) in `mesh-notes.md` first, since it sets card shape. Hair may take a large share of triangles. Weigh cover, flow and outline here; strands wait for Materials.
  - **Shape:** a straight strip with a curly picture stays straight; big curls need cards rolled or wound along the curl, with short ones between and flat ones at the outline.
  - **Layers:** cover the bare form in layers: full skin cover, flow, shape, then hairline and a few loose hairs. Thin strands vanish first when small, so the overall form must hold without them.
  - **Placement:** every card starts in the skin or under another card, follows the flow and ends in a tip. Give it edges only where it bends or twists, vary neighbors, and leave the picture's air between clumps.
- **Solid hair or fur:** keep hollow clumps, sunk into the scalp, with their outer curve and tip round. Open their hidden ends.
- **Multi-part:** build and hand in each part on its own (`glopper set-part NAME PART --stages STAGE` gives a part this stage; repeat `--stages` for every stage it already has). Where two parts share one skin, such as at a neck, give both the same points and the same shading along the join. Join and turn them together before the whole goes in.
- **Static mesh:** no bend poses unless something turns. Outline and shading decide.
- **Skeletal mesh:** loops, posed models, mouth and lids are most of the work. When only rigid parts move, turning them and their gaps matter most.

## Before handoff

Compare the mesh with the clay copy in one frame (`glopper tool turnaround-sheet --earlier`), close, small and with its triangles drawn, and go through the validations `glopper show` lists. Hand in one GLB of the bare mesh with `glopper hand-in --stage mesh` (`--part PART` for a part), all in one plain clay material (a two-sided setting is fine). Attach the clay copy, the posed models, `mesh-notes.md` and the working file with `--attachments`. Name in `--note` how each passed-on note was settled. Once every part is approved, join the parts and hand in the whole, as in `making.md`.

## Review a Game mesh

Keep the order, the fault line for likeness and the way to write findings from `reviewing.md`. Then add:

1. **The mesh alone:** all around, at the closest distance and small. Do outlines and curves stay round?
2. **Beside the approved clay** in one frame, then beside the reference where a note asked for a change. Read the bake list before calling something missing, and confirm each one really lies on the surface.
3. **The triangles:** along outlines, across bends, on flat areas. Is the total right for the budget and the use? Never fail a mesh for its count alone.
4. **The stored edges,** in light from both sides: facets on round forms, dark smears beside flat faces, edges gone soft.
5. **Every opening:** is it there on purpose, and can any camera or pose look in? Open edges in `glopper tool file-summary` are places to look at, not faults.
6. **The posed models.** Hold the list of joints against the user's request, then look for directions and combinations no pose shows and try those first, at least one in any case. Look into the inner fold of every bend, and at what the pose uncovers.
7. **Rigid parts:** turn them through their range again (`glopper tool turned-part`) and measure the gaps the last review named.
8. **Cards:** from behind and above, both sides. Do curls lie in the shape of the cards, and does the form hold without the loose hairs? Look for skin showing through, cut ends, rows that repeat, and cards that stand off or run against the flow.
9. **Every passed-on note by name:** settled, half settled or still there.

Fail when a fault shows in play or a cutscene, or when Materials or Rigging would have to move a point to fix it. What only a texture can show waits for Materials.
