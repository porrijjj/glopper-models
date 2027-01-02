# Models in parts: Game mesh and Materials

Covers building, joining and reviewing multi-part assets in Game mesh and Materials.

## Game mesh

Extract each part from the approved whole (`glopper tool join-parts --only`). Add stages with `glopper set-part NAME PART --stages STAGE`, repeating existing stages. For a part without Refinement, also run `glopper plan NAME mesh --part PART --after refine`. Match points and shading along shared joins, turning joined parts together before attaching the whole. Once all parts are Done, join in `glopper show` order with `glopper tool join-parts`, attach without `--part`, and run `glopper validate NAME`.

## Materials

Keep one recipe, sharpness and wear across parts, reviewing each (`glopper set-part NAME PART --stages STAGE`, repeating existing stages) then the whole.

## Review

**Check:** Even when a part fails, inspect the whole so fixes happen in one round; review the whole once every part is Done. In Game mesh, check `newest-parts` first (if failing, set whole to Needs changes with a note like `Join the new lid`); Materials has no `newest-parts`, so compare the whole with the last approved parts by eye. To reopen a Done part, set the whole to Needs changes first, then reopen that part to In progress with the fault and `--assignee`—the reverse order is refused. Note any old note on a Done part that no longer counts, and flag when a fix requires changing a Done neighbor.
