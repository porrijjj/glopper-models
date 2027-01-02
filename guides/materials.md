# Make or review Materials

Materials gives the approved Game mesh its color, fine detail and shine. It starts with the bare mesh, the clay copy and the bake list in `mesh-notes.md`, and ends with **one GLB holding the mesh and its maps**. It may cut along existing edges, never move a point; if the reference needs another edge, other cards or more shape, return to [Game mesh](game-mesh.md).

Read [3D models](start.md) first. Any program or painting script works. Open every technique guide your model needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/hair-later`):

[Bodies and hands: Materials, Rigging and LODs](bodies-later.md)

[Faces: Materials, Rigging and LODs](faces-later.md)

[Hair and fur: Materials, Rigging and LODs](hair-later.md)

[Cloth: Materials, Rigging and LODs](cloth-later.md)

[Hard surface: Materials and Rigging](hard-surface-later.md)

[Models in parts: Game mesh and Materials](parts-later.md)

[Generated pictures](generated-pictures.md)

## Plan, lay out and bake

Keep `material-notes.md` beside the model for these decisions and the engine note.

1. **List every surface:** what it is, unlit color, roughness, whether metal, wear or dirt and where, closest camera distance and any map size limit. If unstated, plan for a camera behind the hero and occasional close dialogue shots.
2. **Choose the look:** realistic, painted, or flat with lines. Look at how a shipped game of the same style and camera distance handled its surfaces first (without copying its design); a plain color on every part is finished when the look asks for no more (note it).
   - **Painted:** give each part its own brightness, lighter toward the face than feet; painted shade is wanted, one-sided light is not because the asset turns.
   - **Flat with lines:** usually no bumps. Lines stay sharp when straight along the map—stretching an island for that is on purpose—so note engine shading in `material-notes.md`.
3. **Set `baked` when baking:** if the bake list names anything, tag the asset `baked` (`glopper set NAME --tags TAG`, repeating existing tags) so bake validation is required. If empty, leave it off; a plain-color model with nothing to bake skips to step 7.
4. **Cut where nobody looks:** inner arms, under hair, behind straps, sharp edges. Make few cuts, since each costs points, and leave island gaps that still hold at an eighth of map size.
5. **Pick one sharpness** for everything (such as 512 texture pixels per meter), raising it only for close or hero parts without sudden jumps between neighbors.
6. **Check the checkerboard before baking or painting,** because changing layout later redoes both (`glopper tool textured-views MODEL.glb --show layout`). Bake part by part with matching names so a strap does not land on the body behind it, then check bare bumps on gray beside the clay copy in both lights (`--show bumps --earlier CLAY.glb`, needing no paint) for missed spots—check the bake list by name—and pushed-in bumps, which look right in one light and wrong in the other.

## Paint in game order

7. **Material first:** give every surface its base material all over before detail, reusing one recipe where the same material returns.
8. **Wear:** rub edges and corners, and put dirt or dust in hollows and toward the ground; even wear looks fake.
9. **Unique marks:** scars, letters, patches, spots—place patterns by body position so they cross seams.
10. **Roughness:** vary it within each surface for a reason (touch, wear, damp); uniform roughness looks like plastic.
11. **Keep light out of color:** no cast shadows, highlights or brighter lamp side (soft hollow shade is fine). Strip baked-in light from photos, scans and generated pictures ([Generated pictures](generated-pictures.md)).
12. **Inspect maps alone, then in moving light and at game distances:** run `glopper tool textured-views` with `--show maps lights`, then `--distance` or `--pixels` for game size. Empty maps hide behind good renders, and parts must still separate at usual distance.

Warn before promising unproven realistic materials (see [Faces: Materials, Rigging and LODs](faces-later.md) and [Hair and fur: Materials, Rigging and LODs](hair-later.md)), planning extra rounds or using a scan, finished material or human help, and tell the user what still falls short.

## Write the engine note and prepare review

End `material-notes.md` with setup notes for the engine:

- **Bumps:** GLB stores green up (Godot, Unity); Unreal needs `Flip Green Channel`.
- **Cut-out hair and leaves:** turn on `Preserve Coverage` in Unity, `Preserve Alpha Test Coverage` in Godot, or alpha coverage in Unreal, or they thin from afar.
- **Engine materials:** name parts and feeding maps for what GLB cannot carry (such as light-through skin, eyes, hair shading, detail maps, velvet or flat shading with lines).
- **Edge types:** list cut-out, see-through and two-sided surfaces and why.

Compare the exported GLB beside the approved Game mesh with `glopper tool turnaround-sheet --earlier` (shape and triangle count must match), and check missing maps or coordinates with `glopper tool file-summary --stage surface`. Attach one GLB with PNG or JPEG maps inside and one material per surface type, plus `--supporting` for separate maps, `material-notes.md` and working files or scripts; for multi-part review, see [Models in parts: Game mesh and Materials](parts-later.md).

## Review Materials

Follow [Review any stage](findings.md) for look order, verdict rules and finding format, plus the Checks in each fitting technique guide. `glopper tool textured-views` draws the model for steps 1 to 7 (open references beside it), naming skips and casting no shadows; the verdict stays yours:

1. **Beside the reference at usual distance,** then closest (`textured-views --distance`, with `--around` up close or `--pixels` for a pixel height; left/right light only). Do color, pattern and surface match without the picture's light?
2. **In moving light** (`--show lights` without `--distance`: left, right, behind, below). Does each surface act like what it is? Spot plastic shine and painted shadows.
3. **Each map alone:** catch light in color, empty maps and flat roughness.
4. **Checkerboard:** check stretch, sharpness jumps and mirrored letters against `material-notes.md`.
5. **Bare bumps beside clay copy** in both lights through the bake list by name; if bumps were baked without the `baked` tag, have the maker set `baked` before Done.
6. **Seams and joins** close and far, where colors can bleed across.
7. **Cut-out edges** via [Hair and fur: Materials, Rigging and LODs](hair-later.md).
8. **Shape beside Game mesh:** any moved point fails.
9. **Generated surfaces** via [Generated pictures](generated-pictures.md), plus engine note and passed-on notes.

Fail faults visible in play or close shots; never fail map sizes alone or intentional unseen stretch or mirroring. If shape is wrong, name the stage it returns to.
