# Changing an existing model

Covers revising an already-built model while keeping the original intact and untouched areas unchanged.

## What is covered

Blockout works on plain closed clay only. If a model brings textures, a finished game mesh or a skeleton, tell the user this extension does not cover changing it yet and stop—or agree on a plain clay copy, never stripping the original.

In Game mesh, an asset brought in with a finished mesh is not covered yet: tell the user and stop.

## References

- For an existing 3D model or scan used as reference, render the needed views (exact if this design, or anatomy and structure only if another subject).
- When changing a model, keep an untouched copy in the asset folder attached to Reference (`--supporting ORIGINAL.glb`).
- Render straight **Construction** views and set **Reference set** to `turnaround-views`.
- Write the wanted change in `notes.md` so it wins over the original, and attach pictures showing the change.

**Check:** Confirm the untouched `ORIGINAL.glb` is attached to Reference, straight views are rendered, and `notes.md` states the wanted change clearly.

## Blockout

- Close open surfaces and export a plain GLB without materials, textures, painted color, skeleton or animation; `glopper tool file-summary` checks closure and plain clay, though it misses a leftover skeleton.
- Check "The basics" first; fix any basic fault after telling the user, unless their project expects it as is.
- Detail already on the existing model may stay (it does not fail Blockout for extra detail).
- Make the smallest change needed and compare beside the original in one frame with `glopper tool turnaround-sheet --earlier ORIGINAL.glb` so untouched areas stay put, while checking likeness against the reference.

**Check:** Walk through "The basics" first, then compare against `ORIGINAL.glb` in Reference. Confirm the original stayed intact, only the needed change was made, untouched areas stayed put, and likeness holds against the reference.
