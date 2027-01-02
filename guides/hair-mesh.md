# Hair and fur: Game mesh

Covers building and reviewing the Game mesh of hair, fur and manes as cards or solid clumps. Only short and tied human hair and a mane have been tried as cards; long loose hair, other fur and feathers may need other steps.

## Cards

Add Game mesh and plan it after whole Refinement:

```
glopper set-part NAME PART --stages blockout --stages mesh
glopper plan NAME mesh --part PART --after refine
```

Note hair type (straight, wavy, curly, coiled) in `mesh-notes.md` first, weighing cover, flow and outline against triangles; card rims are open by nature.

- **Rough strands first:** test a throwaway strand texture on a curl, temple and nape first, since bare strips hide cut-out roots, merged clumps and floating tips. View cut-out strands at player distance with `glopper tool textured-views STRANDS.glb --distance 0.7 --around X Y Z HEIGHT`; `turnaround-sheet` shows bare strips only.
- **Shape:** follow picture flow, not clay. For short or tied hair, `glopper tool hair-cards` lays flow cards so you draw only style locks (forelock, curls, tail; check with `--quick` first). Straight strips read straight despite curly textures; sideways-bent wavy cards beat rolled ones (braided). Place outline curls on edge all around, turned varied ways and checked from sides and in between (not only the picture's angle), avoiding matching crescents or horn-like pairs.
- **Layers and placement:** layer skin cover, flow, shape, hairline and sparse loose hairs so form holds without thin strands. Root cards in skin or under waves at very different heights—level rows atop waves, as at the nape, read as a fringe—keep reference air, vary neighbor lengths and widths (0.5–1.5×), and cross every second lock near its tip.
- **Posing hair cards:** placed joints in `poses` are untried on hair cards. Turn the skull whole with only the neck bending, move cards with root skin (never by height, which stretches strips into a ridge), let lower strips partly follow the neck, and measure stretch both ways; see [Bending: Game mesh](bending-mesh.md).

**Check:** Inspect bare cards and rough strands (`textured-views --distance --around`) from behind, above, sides and in between, plus loose hairs hidden. Inspect temples, nape and behind both ears up close with strands on for square, stepped ends; watch for bare skin, cut ends, level rows, matching crescents, and cards standing off or crossing flow. Attach the rough-strands GLB via `--supporting`.

## Solid hair or fur

Sink hollow clumps into the scalp with round outer curves and tips, leaving hidden ends open.

**Check:** Confirm hollow clumps are sunk cleanly into the scalp with round outer curves and tips, and only hidden ends are left open.
