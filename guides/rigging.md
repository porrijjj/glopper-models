# Make or review Rigging

Rigging puts bones inside the approved model and weights every point. It starts from [Materials](materials.md) for skeletal meshes only, and ends with **one GLB in the approved neutral pose** ([Bending: neutral pose and movement](bending-clay.md)) holding the model, skeleton and weights. It never moves a point at rest; a joint that cannot bend well with good weights returns to [Game mesh](game-mesh.md).

Read [3D models](start.md) first. Rig the whole asset at once; parts need no step of their own here. Any program or script works. Open every technique guide your model needs (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/bending-later`):

[Bending: Rigging and LODs](bending-later.md)

[Bodies and hands: Materials, Rigging and LODs](bodies-later.md)

[Faces: Materials, Rigging and LODs](faces-later.md)

[Hair and fur: Materials, Rigging and LODs](hair-later.md)

[Cloth: Materials, Rigging and LODs](cloth-later.md)

[Hard surface: Materials and Rigging](hard-surface-later.md)

## Plan and build

Keep `rig-notes.md` beside the model for these decisions and what the file cannot carry.

1. **Take over joints and ranges** from `mesh-notes.md` ([Bending: Rigging and LODs](bending-later.md)).
2. **Choose the skeleton.** Use a project skeleton if given. Otherwise people get Unreal's names and order (`root`, `pelvis`, `spine_01`, `thigh_l`, `upperarm_r`), while animals and machines get plain names of their own. Always keep one root bone carrying all others.
3. **Use as many bones as move something visible:** small creatures often use around 50, close heroes more (mostly in the face), and small distant assets few.
4. **Place every pivot where the real joint turns,** from front and side (hinges on their pin; see [Hard surface: Materials and Rigging](hard-surface-later.md)). A wrong pivot looks like bad weights, and no weights can hide it.
5. **Weight every point.** Four bones per point is the safe limit (see [Faces: Materials, Rigging and LODs](faces-later.md) for the close-face exception). Hard parts follow one bone, things resting on each other move together, zero points stay unweighted, and each point's weights sum to one. For cloth weights, hair-card roots and face shapes, see [Cloth: Materials, Rigging and LODs](cloth-later.md), [Hair and fur: Materials, Rigging and LODs](hair-later.md) and [Faces: Materials, Rigging and LODs](faces-later.md).
6. **Add helper bones** where one bone wrings the mesh like a wet towel: add one or two twist bones along forearms, and along upper arms or legs when needed.
7. **Add loose chains:** give tails, scarves, skirts or long locks a short row of bones for the game to swing (real cloth simulation is the game's own).
8. **Add attachment points:** place an unweighted bone with a plain name wherever something is held, worn or ridden (hand, back, saddle, hook).

Scripted weights hold up well for legs, necks, tails and machines, but struggle at shoulders and hips—see [Bodies and hands: Materials, Rigging and LODs](bodies-later.md)—and cannot yet build a likeness-keeping talking face—see [Faces: Materials, Rigging and LODs](faces-later.md).

## Pose, repair and write the rig note

Test every joint and combination to its limits using [Bending: Rigging and LODs](bending-later.md). Repair faults in order—pivot first, then weights, then helper bone, and corrective pose shapes last since the game has to switch them on—then pose again.

End `rig-notes.md` with what the GLB cannot carry:

- **Ranges:** how far each joint turns in each direction, and what never moves.
- **Helper bones:** driver bone, share, and when each corrective shape turns on.
- **Chains:** which swing, how stiff they are, and what they must not pass through.
- **Attachment points:** what each is for.
- **More than four bones per point,** if any.

## Before the review

Return the model to rest pose and inspect the exported GLB beside approved Materials in one frame: clay shape with `glopper tool turnaround-sheet --earlier` so nothing moved, and textures with `glopper tool textured-views --earlier`. Run `glopper validate NAME` (checks rest shape and shading, one root bone, weights and loose points) and record remaining validations. Attach one GLB plus `--supporting` for posed models, `rig-notes.md` and working file or script.

## Review Rigging

Follow [Review any stage](findings.md) for look order, verdict rules and finding format, plus the Checks in each fitting technique guide:

1. **Rest pose beside approved Materials** in clay and textures (`textured-views --earlier`): confirm nothing moved or lost its material.
2. **Ranges, gaps and posed models:** inspect via [Bending: Rigging and LODs](bending-later.md), checking shoulders, hips, limbs, cloth over skin and rigid parts staying whole on their pivots ([Hard surface: Materials and Rigging](hard-surface-later.md)).
3. **Skeleton and `rig-notes.md`:** confirm plain names, pivots, attachment points, chains and everything the file cannot carry (`glopper validate NAME` already checked rest shape, root bone, weights and loose points).
4. **Passed-on notes** by name.

Fail any fault inside the ranges, or an extreme pose that does not read like the real movement beside its picture. Never fail bone count alone, poses beyond ranges, or a body type or exact pose differing from the picture. State whether pivot, weights, a missing helper bone or an earlier stage causes each fault.
