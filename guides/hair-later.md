# Hair and fur: Materials, Rigging and LODs

Covers texturing, rigging and making LODs for hair, fur and manes.

## Materials

- **Short fur:** paint short fur on the smooth body so markings cross seams.
- **Cards:** replace the rough texture keeping clumps in place: varied-width strands with gaps, darker at roots and thicker than looks right close up so they survive small. Use cut-out cover and see-through loose hairs; paint dark skin under roots only for hand-laid cards (`hair-cards` adds its own dark layer and edge cards). In `material-notes.md`, note engine hair shading and alpha coverage: `Preserve Coverage` in Unity, `Preserve Alpha Test Coverage` in Godot, or alpha coverage in Unreal. Curly hair holds from the game camera, not yet in close dialogue shots—warn first and plan extra rounds.

**Check:** Inspect cut-out hair front and behind, on light and dark (`glopper tool textured-views --show edges`), and small.

## Rigging

Cards follow root skin; short hair follows only the head, and chains go only on long locks.

## LODs

Drop loose hairs early, then thin hair separately: fewer cards first, then a solid shape.

**Check:** Check on light at swap size so hair does not thin or shrink.
