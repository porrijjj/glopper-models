# Make or review LODs

Read `start.md` (`glopper guide models/start`) first. LODs are lighter copies of the finished model that a game swaps in as it gets smaller on screen. Level 0 is the approved model. The stage is optional: `glopper plan NAME lod` adds it to an asset. It comes last, after Rigging, or after Materials for a static mesh.

**Leave it out** when the game's engine makes good levels by itself, when the model is always seen close, or when it is light already. Unreal, Godot and newer versions of Unity can make levels on import, but do it badly at times for skeletons, face shapes and see-through surfaces. Then make only the levels the engine does badly.

## Make the levels

Any program and any way of working is fine. Keep a `lod-notes.md` for what these steps decide.

1. **Choose the sizes first, then the number of levels.** Write down at what share of the screen's height each level takes over. Two or three levels are often enough, each with about half the triangles of the one before or less.
2. **Make every level from the full model,** never from the level before, since errors add up.
3. **Take away in this order:** what is hidden (teeth, tongue, inner cloth), what is tiny (lashes, loose hairs, fingertips), what moves finely (face, fingers), and the outline last. Leave out whole rows of points where you can; automatic thinning needs a look at every bend.
4. **Keep the texture layout, the materials and the bones' names,** so all levels share their maps and poses. A level that loses a rounded edge may need new shading or a small bake of its own.
5. **Thin hair on its own:** fewer cards first, then a solid shape.
6. **Look at each level beside the one before, at the size where they swap** and not enlarged (`glopper tool textured-views LEVEL1.glb --earlier LEVEL0.glb --pixels HEIGHT`). Then put both in the same extreme poses from Rigging, if the model moves.

## Before the review

Attach all levels in one `glopper attach` command, level 0 first (`NAME_LOD0.glb`, `NAME_LOD1.glb` and so on), all sharing the same origin and size. Pass `--supporting` for `lod-notes.md` (triangles, swap size and what was left out per level), the posed models and the working files. Run `glopper validate NAME` (`levels-get-lighter` confirms level 0 is the approved model and each next level has fewer triangles, though it cannot see whether a swap jumps).

## Review LODs

Keep the order and the way to write findings from `reviewing.md`. Then add:

1. **Each pair at its swap size,** side by side, then one after the other in the same place. Does anything jump? Look at the outline, and at dark and bright spots.
2. **Hair and other cut-out edges** on a light background: does the hair get thinner or its outline smaller?
3. **One extreme pose of each level** beside the level before.
4. **What it saves:** is each level clearly lighter, and does the full model look the same as approved?
5. **Only then zoom in,** to find out why something jumped.

Fail when a swap shows at its size or a level tears in a pose. A fault that shows only when enlarged is no reason to send it back.
