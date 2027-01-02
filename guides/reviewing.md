# Review a Blockout or Refinement

Read [3D models](start.md) and [Review any stage](findings.md) first, and open every technique guide that fits the asset for its part checks (`glopper guide models/NAME`, without `.md`, such as `glopper guide models/faces-clay`):

[Bodies and hands: clay](bodies-clay.md)

[Faces: clay](faces-clay.md)

[Hair and fur: clay](hair-clay.md)

[Cloth: clay](cloth-clay.md)

[Hard surface: clay](hard-surface-clay.md)

[Bending: neutral pose and movement](bending-clay.md)

[Models in parts: clay](parts-clay.md)

[Generated pictures](generated-pictures.md)

[Changing an existing model](changing-a-model.md)

## How to inspect

1. **Start with the basics.** Check plain clay straight from front, sides and back against "The basics" in [Make a Blockout](making.md). If any basic fails, everything built on it must be redone: fail first and leave finer findings for later. Check neutral pose via [Bending: neutral pose and movement](bending-clay.md).
2. **Inspect clay alone.** Orbit plain clay all around before opening references; confirm it feels solid, balanced and believable on its own.
3. **Compare reference pictures beside clay.** Follow **Reference set** rules in [References](references.md), reading only picture roles and angles in `notes.md` so target sizes do not pull your eye:
   - **Revealing angles:** inspect angles exposing form plus one the maker skipped—straight, turned, top, bottom, raised, and join or opening close-ups. Slice openings lengthwise with `glopper tool cross-sections`, since dark shading never proves depth (flat openings turned from light look dark too). Large `turnaround-sheet` close-ups (`--around` `--angle`) light both sides; forms under one light are real.
   - **Key parts at own size:** inspect likeness parts from front, side, turned and above beside clear pictures (`turnaround-sheet --marks MARKS.json`, with `--around` and `--earlier`), because whole-asset views hide faults.
   - **Color vs shape:** optional `glopper tool picture-on-clay` projects the picture beside bare clay; always inspect bare clay first and never confirm shape from color, since painted shadows hide bad clay.
   - **Overlay every Construction picture, side view included:** landmarks can fit while forms between them fail. Run `glopper tool reference-overlay --marks MARKS.json` on every single-design picture ("Landmarks and matching" in [References](references.md), plus [Generated pictures](generated-pictures.md) when any picture is generated); the side view sets depth. Check the close-up marks sheet before failing a size or move, because wrong clay marks still read "sure" and skew small features sharply. Fail clear outline or inner-line misses naming line, direction and distance unless `notes.md` says the picture is wrong there. On background pictures, add `--only` for half-hidden parts; skip `--only` on cut-outs, where it compares one part to the whole subject.
   - **Leave the picture's angle:** makers matched clay there, so it hides the most; check front, above, below and behind too.
   - **Reference set standard:** under **Unrelated views**, use `shape-comparison` for hints, failing only what your eye confirms differs from every clear photo (note certainty with one or two clear photos). Under **Single view**, check depth against any side view and judge unseen sides on believability. Separate differing poses via [Bending: neutral pose and movement](bending-clay.md).
4. **Read `notes.md`, then check part by part and join by join.** If a `notes.md` size read from an approved picture (not given by the user) disagrees with that picture, measure it—the picture wins; say so. When two clear pictures of one design disagree without a `notes.md` ruling, clay truly following one while fitting the rest passes (name which it follows and the gap to the other; user pictures still win, and **Unrelated views** never copy one individual); unsupported differences fail. Name every part and join, failing whichever part must change and naming its neighbor.
5. **Read the maker's note last** via `glopper show NAME --stage STAGE --all`. Fail clay ignoring an approved guess in `notes.md` unless Reference was re-approved first, or clay following a guess that still looks wrong (say the guess must change in `notes.md`).
6. **Review the whole asset.** Follow [Models in parts: clay](parts-clay.md) for `newest-parts`, `fits-neighbors`, `part-contacts` and reopening Done parts. Check `whole-outline-compared` (coverage only, never likeness) by inspecting its traced sheet and weighing `"unseen"` reasons. Weigh proportions, silhouette, posture, balance and character before contacts.

## What to watch for

- **Too much detail in Blockout:** judge thumb-tall against [Make a Blockout](making.md). **Extra detail is a fault** because it hides wrong big shapes and must be redone when they move; fail Refinement forms naming the hidden big shape (existing-model detail and card-hair clumps are exceptions; see [Changing an existing model](changing-a-model.md) and [Hair and fur: clay](hair-clay.md)).
- **Part checks:** follow the **Check** sections in the technique guides above; on trees, inspect trunk and boughs under solid leaf clumps with gaps, including from above.
- **Plain clay traps:** gray over gray (like head over neck) looks narrower, so check outlines with `--only` before failing width. Missing color can make good clay look wrong; check forms first. Confirm which surface owns an outline, since hair, fur and sleeves hide body edges. Flat facets fail only when changing shape; horizontal section bands on smooth forms are real faults.
- **Tools are hints:** `cross-sections --around` enlarges joins. If a part name matches several places, pass `GROUP/PART`, `FILE/GROUP` or the printed path and verify on the render. Numbers, camera misses and overlays are hints only, because clay faults pull matched cameras toward themselves; confirm by eye from another angle.

## Reviewing a Refinement

Follow the order above, plus:

- **Approved Blockout holds:** compare beside approved Blockout (`turnaround-sheet --earlier`). Proportions, outline, gaps, contacts and expression must hold apart from Blockout notes; losing approved form or pushing a fix past the picture fails.
- **Every Blockout note:** read Blockout reviews after your own look and before the maker's note (`glopper show NAME --stage blockout`, `--part PART` for a part; whole-asset wins over part, later over earlier), checking each by name: gone, half fixed or still there.
- **Close and small, both lights:** inspect at closest distance in both lights (`turnaround-sheet --around --angle`), then small so detail reads as one clear form, not noise.
- **Flow, missing forms, real relief and thin walls:** trace flow on close references, confirming lines grow from neighboring forms and natural detail varies while manufactured detail stays even. Check technique-guide Refinement lists against described use, naming absent forms including hidden interiors. Flag sculpted shadows, paint or Materials detail, never failing color-only edges. Judge plain smooth forms by edges, joins and openings, not triangles gained. Slice thin-wall corners and ends with `cross-sections`, not only the middle.
- **Verdict line:** fail when Game mesh would inherit a wrong or missing form, or unintended relief changing an edge or shadow at closest distance, even if approved Blockout had it unnoted. Wrong big masses return to Blockout (name the part). Pores, weave, stitching and scratches never fail Refinement; note them for Materials.
