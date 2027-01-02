# Bending: Rigging and LODs

Covers testing extreme poses on a rigged model and its LODs. See [Rigging](rigging.md) for skeletons, weights and `rig-notes.md`.

## Rigging

Take over ranges and noted shapes from `mesh-notes.md`, refining them on real bones (unbuilt ranges return to Game mesh). Test the real skeleton with `glopper tool poses` and `glopper tool part-contacts`:

- Draw limits and combined moves, hardest first, with `glopper tool poses`. Where something bends, folds or slides, put a real picture of the same movement beside each extreme pose (from Reference or found now, using `"picture"`, `"angle"`, and `"crop"` for a small figure in a wide photo) before judging it—same joint at that end suffices (two pictures for a combined pose; nearest real animal or person for an invented creature). A stiff part that only rides along (like a buckle, helmet or belt) needs no photo, only a check that it stays in place and cuts into nothing. Mend any pose that does not read like its picture; pictures set no limits and are no list to copy.
- Check mid-way jumps or collapse with `--show limits`, and map gaps with `--show coverage` (full maps never pass a bad pose).
- Save every pose as a plain still model of its own, named for what it shows, so every tool and reviewer can look at it (`glopper tool poses MODEL.glb --poses poses.json --stills FOLDER --out poses.png`). Then `glopper tool part-contacts MODEL.glb --posed FOLDER --out contacts.png` lists where layers or parts come through others.

**Check:** Check ranges first, then pose missing directions plus at least two unseen poses (one moving everything at once). Where something bends, folds or slides, hold each extreme pose beside a real picture (from Reference or your own choice) and the rest pose, checking from several sides, below and behind for realism, thickness, layers coming through and rigid parts staying whole. Fail faults inside ranges or any extreme pose that does not read like the real movement; never fail poses beyond ranges or because body type or exact pose differs from the picture.

## LODs

Pose each level in the same extreme poses beside the one before.

**Check:** Fail any LOD that tears in a pose.
