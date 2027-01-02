# Hair and fur: clay

Covers hair, fur and manes across References, Blockout and Refinement. Fur that only thickens a face or body is shaped as part of that surface, with no part of its own and no `cards` tag for it. Hair, manes, tail tips and long tufts that stand away from the skin get their own part: realistic ones become cards (`--tags cards`, repeating any existing tags); stylized hair stays solid. Only short and tied human hair and a mane have been tried as cards; long loose hair, other fur and feathers may need other steps.

## References

- Settle a back view before Blockout, including under **Single view**, and flow notes before Blockout for solid hair or fur (before Game mesh for cards).
- Pick **Study** photos matching length and curl that show taper (such as at the neck), plus bare views without hair or fur.
- Trace solid-hair edges as inner lines, never single strands.

**Check:** Confirm a back view and needed flow notes are settled, and Study photos match length and curl.

## Blockout

Shape the head or body first, including fur that only thickens it: as a separate part, that fur leaves a hard edge around the face like a mask.

### Cards (hair, mane or tufts)

Shape only outer mass—outline, thickness and hairline—without clumps or flow (`glopper tool hair-mass`, `"edge"` and `"outlines"` only). On short wavy hair, clay 5 mm off was hidden by the cards, but clay 1 cm too wide, or flat at the back of the head, showed in the finished hair. Register with Blockout only:

```
glopper add-part NAME PART blockout
```

### Solid hair or fur

Follow five steps for solid hair with clumps (`glopper tool hair-mass` runs steps 1–4 from hairline, outlines and flow):

1. Mark the hairline and grow one closed mass from the scalp with thickness in each direction.
2. Fit to every picture's outline before carving, skipping loose curls. Below the skull (nape, long hair), stack rings instead of hugging skin: depth from side view, width from behind.
3. Lay or carve wide, unequal clumps along flow from whorl, parting, tie or hairline—10 to 17 clumps, 3 to 6 cm on an adult, valleys at most three quarters of hair thickness—each crest near one edge so clumps overlap. Leave straight hair straight; never lay ridges or tubes on top.
4. Add only free-hanging parts (hook, ponytail) with broad roots buried.
5. Inspect straight behind, high behind and both sides for flow, no even valleys and no nape gap.

On solid fur, shape large masses along growth flow (around ears too), checking straight and high behind before adding more.

**Check:** Fail card clay only for wrong overall shape or hairline; clumps already on it pass with a note at most. On solid hair or fur, inspect behind, high behind, back corners and above for continuous back/side flow (unless parted), no meeting seam, even valleys, exposed starts, ear or nape gaps, scalp holes or thorn-like tips on soft hair.

## Refinement

- **Cards:** leave hair, fur and manes unchanged; carry them forward from approved whole Blockout (`glopper tool join-parts --only` if shifted).
- **Solid hair or fur:** let pictures set lock size and tips, replacing big Blockout shapes inside the outline with smaller overlapping locks that bend, split and vary in width; grooves or cords on a big lock do not shrink it. On soft hair, most tips lie on the mass and curl only where shown; free tips pass the outline only as far as shown. Hide starts under the row above (working nape-up helps; try one corner first), close crown or parting starts cleanly, and keep back and sides one mass unless parted.

**Check:** On card clay, confirm by eye that whole Refinement holds approved Blockout unchanged, since `newest-parts` skips parts without Refinement. On solid hair or fur, inspect behind, back corners and above so locks match size, flow and tips without big Blockout shapes showing through.
