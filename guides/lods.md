# Make or review LODs

Read [3D models](start.md) first. LODs are lighter copies of the finished model that a game swaps in as it shrinks on screen. Level 0 is the approved model. This stage is optional (`glopper plan NAME lod`) and comes after [Rigging](rigging.md), or after [Materials](materials.md) for a static mesh.

**Leave it out** when the game engine makes good levels on import, the model is always seen close, or it is already light. Unreal, Godot and newer Unity can build levels on import, but sometimes fail skeletons, face shapes and see-through surfaces—then make only the levels the engine does badly.

Open any technique guide your model needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/hair-later`):

[Hair and fur: Materials, Rigging and LODs](hair-later.md)

[Faces: Materials, Rigging and LODs](faces-later.md)

[Bodies and hands: Materials, Rigging and LODs](bodies-later.md)

[Cloth: Materials, Rigging and LODs](cloth-later.md)

[Bending: Rigging and LODs](bending-later.md)

## Make the levels

Any program or workflow works. Keep `lod-notes.md` for these decisions:

1. **Choose swap sizes first, then level count.** Note the screen-height share where each level takes over; two or three levels are often enough, each with about half the previous triangles or less.
2. **Build every level from the full model,** never from the level before, because errors add up.
3. **Remove detail in order:** hidden parts first, then tiny details, then fine movement, and the outline last (see [Faces: Materials, Rigging and LODs](faces-later.md), [Bodies and hands: Materials, Rigging and LODs](bodies-later.md) and [Cloth: Materials, Rigging and LODs](cloth-later.md)). Drop whole rows where you can; automatic thinning needs a look at every bend. Thin hair separately ([Hair and fur: Materials, Rigging and LODs](hair-later.md)).
4. **Keep texture layout, materials and bone names** so all levels share maps and poses. A level losing a rounded edge may need new shading or its own small bake.
5. **Inspect at swap size,** not enlarged (`glopper tool textured-views LEVEL1.glb --earlier LEVEL0.glb --pixels HEIGHT`), and pose moving levels in Rigging's extreme poses via [Bending: Rigging and LODs](bending-later.md).

## Before the review

Attach all levels in one `glopper attach` command, level 0 first (`NAME_LOD0.glb`, `NAME_LOD1.glb`…), sharing one origin and size. Pass `--supporting` for `lod-notes.md` (triangles, swap size and what was removed per level), posed models and working files. Run `glopper validate NAME` (`levels-get-lighter` confirms level 0 and lighter counts, not whether swaps jump).

## Review LODs

Follow [Review any stage](findings.md) for look order, verdict rules and finding format:

1. **Each pair at swap size,** side by side then alternating in one place: watch for jumps in outline or dark and bright spots.
2. **Hair and cut-out edges** on a light background via [Hair and fur: Materials, Rigging and LODs](hair-later.md).
3. **One extreme pose per level** beside the level before ([Bending: Rigging and LODs](bending-later.md)).
4. **Savings and level 0:** confirm each level is clearly lighter and level 0 matches the approved model.
5. **Zoom in only afterward** to see why something jumped.

Fail when a swap shows at its size or a level tears in a pose; enlarged-only faults pass.
