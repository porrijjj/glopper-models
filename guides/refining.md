# Make a Refinement

Refinement comes after whole-asset Blockout approval; Glopper opens a part's Refinement as soon as that part's Blockout is approved, so confirm the whole asset's Blockout is approved too. Over the approved big masses, sculpt medium and small forms in the same plain, closed clay with more triangles. Next come Game mesh (`game-mesh.md`) and Materials.

Read `start.md` (`glopper guide models/start`) first, `references.md` for **Reference set** rules and `making.md` for shared shaping, technique and file rules.

## What belongs

The table "What belongs in a Blockout" in `making.md` shows which forms wait for this stage. Sculpt forms that catch light or change an edge at the closest camera distance in the description (play or cutscenes): lid folds, lip edges and corners, nostril rims, ear folds, knuckles, finger joints, nails and visible tendons; cloth folds, wrinkles, hems, piping and collars; treads and belt holes; hair and fur that stay solid shaped into locks and clumps; rounded edges, surface seams, steps and visible screws; bark ridges and leaf clumps.

Keep a detail only if it changes the outline, fit, bend or light at that distance; fine detail waits for Materials: skin pores, fine skin lines, fabric weave, stitching, scratches, wood grain and anything painted.

Work follows the asset: a background prop may need only rounded edges; say so plainly and skip needless detail.

## Refining workflow

1. **Start from approved files and review notes.** Keep approved Blockout files untouched. Fix notes passed forward from Blockout reviews first, heaviest first (`glopper show` lists them under "Previous completed steps"; where two disagree, the whole asset's review counts, or the later one between two whole-asset reviews). Treat any suggested fix as one way: aim at the picture and inspect its neighbors. Save each round in its own folder (`refine-1/`, `refine-2/`) with the same file names, as in `making.md`.
2. **Gather close references where needed.** If the pictures do not show a detail clearly, gather a close reference for it. Any picture showing this subject from a side the camera sees that no approved picture shows settles a chosen guess: put it in Reference and have it reviewed first, as with any added or changed Construction picture or guess in reference `notes.md` (`references.md`). That marks every Done Blockout as Changed, so it needs another review before its Refinement continues. Only a general study photo that leaves the design unchanged (such as how leather folds) skips Reference review: keep it with working files and name it in your note.
3. **Plan flow before sculpting.** Decide flow first: folds from where cloth hangs, pulls or gathers; hair from roots and parting; wrinkles across skin bend; bark along growth. Compare a close picture first, since turning flow later means redoing it.
4. **Sculpt medium forms all over before small ones.** Bring the whole part up together; never finish one spot while the rest stays bare.
5. **Shape both sides before cutting a line.** Shape both sides of a groove first (swell a cheek before creasing beside it) or it looks scratched in. Smooth before creasing, since smoothing wipes creases out. `glopper tool clay-brush` has `move`, `swell`, `smooth` and `crease`, plus `keep` to hold a spot still.
6. **Vary natural detail; keep manufactured detail even.** On organic forms, vary size, spacing, depth and direction (folds, wrinkles, teeth, toes, bumps) and fade detail where the real form does; regular detail looks fake. Keep manufactured features (bevels, seams, screws) even.
7. **Do not sculpt shadows or color edges.** A dark mark, painted stripe or color edge (nose leather meeting fur, the border of lip color, painted trim) may be flat; confirm relief in another picture or light direction first.
8. **Protect approved volumes and thin walls.** Compare beside the approved Blockout in one frame from the same camera (`glopper tool turnaround-sheet --earlier`). Keep proportions, outline, gaps, contacts and expression; any Blockout-note change must land on the picture, never past it. When a fix needs room from a neighbor, the pictures win: clear unseen clay or move the fixed part before cutting an approved visible shape; if a moving part needs room in a visible spot, find the least it needs, change the approved edge only there, and keep the rest of the curve one clean sweep. Smoothing or pressing thin clay thins it and moves the back too, so inspect it (slice its corners and ends too, not only the middle).
9. **Return big faults to Blockout.** Never hide a wrong big form under detail: reopen that part's Blockout to In progress, attach a better one, and redo its Refinement once that Blockout is Done. Other parts stay Done (except an outer part it sits inside), but join and re-review the whole Blockout before the whole Refinement can be Done.
10. **Inspect small as well as close.** At usual camera distance, detail must read as one clear form, not noise.

## Techniques

- **Organic:** on faces, watch lids wrap eyeballs through turns, keep lip volume and clean corners, and hold reference expression. Shape muscles attachment to attachment, not as separate bumps. Inspect every join closely on small attachments such as claws, nails and leaves.
- **Solid hair or fur:** let the picture set lock size and tip shape. Where it shows finer locks or clumps, replace big Blockout shapes inside the approved outline with smaller overlapping ones. Follow root flow, and let locks bend, split, vary in width and end as shown; grooves or thin cords on a big lock do not make it smaller. On soft hair, most tips lie on the mass; they curl gently along their lock only where shown. Only free tips may pass the outline, and only as far as shown. Hide every lock start under the lock or row above it. Where no row lies above (at the crown or along a parting), let the starts meet closed as the picture shows, with no gap and no cut, square start lying open. Keep back and sides one continuous mass unless the picture shows a parting or separate groups, with no unintended meeting seam, bare ear gaps or scalp holes. Tip: laying rows from the nape up covers each row's starts naturally; try one corner beside the picture before covering the whole head.
- **Hard surface:** edge widths follow size and use, and matching edges keep the same width everywhere. Give hidden pins, posts and supports real holding thickness: a paper-thin one shows as a loose blade up close, and no tool warns about it. Straight seams are lighter to cut with a thin hard shape in `glopper tool clay-from-shapes` than to brush.
- **Cloth:** find what holds the cloth, let it hang, follow pulls and gathers, letting folds fade as they leave, and keep wall thickness even.
- **Cards:** leave hair, fur and manes that become cards unchanged: they need no Refinement of their own (`making.md`), and the whole Refinement carries their approved Blockout file forward as is. For leaves, shape leaf groups with their main flow and gaps; single strands and individual leaves wait for the cards.

## Before the review

Confirm every shape is closed plain clay that still fits neighboring parts. Inspect key parts and every edited spot at the closest camera distance beside the clearest pictures and approved Blockout in one frame (`glopper tool turnaround-sheet` with `--earlier`, `--around` and `--marks`; large close-ups are lit from both sides). Note what waits for Materials.

- **Single part:** attach the refined part and its working source files (`--supporting`), run `glopper validate NAME --part PART`, record the remaining results and ask for its review.
- **Whole asset:** once every part is Done, join them in `glopper show` order (`making.md`) and attach the whole without `--part`. Prepare a `glopper tool reference-overlay` marks file that fits the whole refined model (`making.md` step 2) and attach it—with every sheet and `"model"` file it names, plus working source files—via `--supporting`. Then run `glopper validate NAME` (which checks `whole-outline-compared` and `newest-parts` on the attached whole), record the remaining results and ask for its review.
