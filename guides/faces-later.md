# Faces: Materials, Rigging and LODs

Covers texturing, rigging and making LODs for close-up faces, eyes and mouths; people-only rules say so.

## Materials

Give faces higher texture sharpness than the body.

- **Skin (human faces):** tint lips, nose, ears and eye areas redder, close bone yellow, thin skin blue. Make nose tip and lips shinier; note any light-through map in `material-notes.md`.
- **Eyes:** place the iris deep behind the smooth clear layer with soft lid shade and a wet line. A cast can share eye maps; note eyes in `material-notes.md`.
- **Lashes and brows:** use see-through edges, not cut-out.
- **Warning (people):** realistic faces and eyes are unproven from scripts alone. Warn first, plan extra rounds, or use a scan, finished material or human help.

**Check:** Inspect close eyes, lashes and skin in moving light.

## Rigging

Use bones for jaw, eyes and lids, single-bone teeth, and stored shapes for the rest. Use up to 8 bones per point only on close faces if supported (note in `rig-notes.md`). Likeness-keeping talking faces are out of reach today; tell the user.

**Check:** Check jaw, eye and lid ranges.

## LODs

Drop teeth and tongue first, then lashes, fine face motion, and outline last. Engine LODs can break face shapes.

**Check:** Confirm face shapes hold at swap sizes.
