# Make a Refinement

Refinement comes after the Blockout of the whole asset is approved. The big masses are already right; now you sculpt medium and small forms onto them in the same plain, closed clay with more triangles. Next come Game mesh and Materials.

Read `references.md` for **Reference set** rules and `making.md` for shared shaping and file rules.

## What belongs

Sculpt forms that catch light or change an edge at the closest camera distance in the description (play or cutscenes): lid folds, lip edges and corners, nostril rims, ear folds, knuckles, finger joints, nails and visible tendons; cloth folds, hems and collars; hair and fur shaped into locks and clumps; rounded edges, surface seams, steps and visible screws; bark ridges and leaf clumps.

Ask one question for every detail: does it change the outline, the fit, how the part bends, or how light falls at that distance? If not, leave it out. Fine detail waits for Materials: skin pores, fine skin lines, fabric weave, stitching, scratches, wood grain and anything painted.

How much work is needed depends on the asset. A background prop may need only rounded edges; say so plainly and do not add detail for its own sake.

## Refining workflow

1. **Start from approved files and review notes.** Keep the approved Blockout files untouched. List every note passed forward from Blockout reviews and fix them first, heaviest first. `glop show` lists them under "Approved steps before"; where two disagree, the whole asset's review counts. A review's suggested fix is only one way: aim at the picture, and inspect what the fix does to its neighbors. Save each round in a folder of its own (such as `refine-1/`, `refine-2/`) using the same file names, as in `making.md`.
2. **Gather close references where needed.** If the pictures do not show a detail clearly, gather a close reference for it. If you add or change Construction pictures or approved guesses in reference `notes.md`, update the Reference stage first so it is reviewed again (see `references.md`). A general study photo that leaves the design unchanged (such as how leather folds) needs no new Reference review: keep it with your working files and name it in the handoff note.
3. **Plan flow before sculpting.** Decide which way forms run before adding them: folds from where cloth hangs, pulls or gathers; hair from its roots and parting; wrinkles across the way skin bends; bark along growth. Compare with a close picture first, since turning flow later means redoing it.
4. **Sculpt medium forms all over before small ones.** Bring the whole part up together; do not finish one small spot while the rest is bare.
5. **Shape both sides before cutting a line.** Shape the forms on both sides of a groove first (such as swelling a cheek before creasing the nose-to-mouth line), or the line looks scratched in. Smooth before creasing, because smoothing wipes out creases.
6. **Vary natural detail; keep manufactured detail even.** On organic forms, vary size, spacing, depth and direction (folds, wrinkles, teeth, toes, bumps) and let detail fade out where the real form does; even, regular detail looks fake. Manufactured features are the exception: bevels, seams and screws should stay even.
7. **Do not sculpt shadows or painted patterns.** A dark mark or painted stripe in one picture is not always a bump or dip. Look at a second picture or light direction before sculpting it.
8. **Protect approved volumes and thin walls.** Compare beside the approved Blockout in one frame from the same camera (`glop tool turnaround-sheet --earlier`). Keep proportions, outline, gaps, contacts and expression; any Blockout-note change must land on the picture, never past it. When a fix needs room from a neighbor, the pictures win: clear unseen clay or move the fixed part before cutting an approved visible shape; if a moving part needs room in a visible spot, find the least it needs, change the approved edge only there, and keep the rest of the curve one clean sweep. Smoothing or pressing thin clay thins it and moves the back too, so inspect it.
9. **Return big faults to Blockout.** If a big form turns out wrong, never hide it under detail. Hand in a new Blockout revision for that part and have it approved before refining it further. That part's own Refinement then has to be redone from the new Blockout and reviewed again. Other parts keep their approvals, except a part it is inside of, but the joined whole Blockout needs a new review before the whole Refinement can be approved.
10. **Inspect small as well as close.** Step back to the usual camera distance: detail must read as one clear form, not noise.

## Techniques

- **Organic:** on faces, watch how lids wrap the eyeball as the head turns, keep volume and clean corners on the lips, and preserve the reference expression. Shape muscles running from one attachment to the other, not as separate bumps. For solid hair or fur, let the picture set the lock size: where it shows finer locks or clumps, replace the big Blockout ones inside the same outer volume with smaller overlapping ones that follow the root flow, bend, split, vary in width and end in tips that break the outline (grooves or thin cords on a big lock do not make it smaller). Inspect every join closely on small attachments such as claws, nails and leaves.
- **Hard surface:** edge widths follow size and use, and matching edges keep the same width everywhere. Give hidden pins, posts and supports a thickness that could really hold their part: a paper-thin one shows as a line or loose blade up close, and no tool warns about it. Straight seams are lighter to cut with a thin hard shape in `glop tool clay-from-shapes` than to brush.
- **Cloth:** find what holds the cloth, let it hang, then follow pulls and gathers, letting folds fade as they leave. Keep wall thickness even.
- **Cards:** shape locks, clumps or leaf groups with their main flow and gaps. Single strands and individual leaves wait for the cards.

## Before handoff

Any 3D program works; `glop show` lists optional tools, including `glop tool clay-brush` (`move`, `swell`, `smooth`, `crease`, `keep`) and `glop tool turnaround-sheet` (close-ups lit from both sides, plus `--earlier` against Blockout).

Before handoff, confirm every shape is a closed surface in one plain clay material and still fits neighboring parts, and look at key parts and every place you changed at the closest camera distance, beside the clearest picture and the approved Blockout in one frame (`glop tool turnaround-sheet` with `--earlier`, `--around` and `--reference`). Hand in with `glop hand-in --stage refine` (and `--part PART` for a part), passing working source files with `--attachments` and a note in `--note` saying what waits for Materials. Hand in the joined whole asset without `--part` once its parts are approved.
