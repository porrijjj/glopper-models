# Cloth: clay

Covers garments, wraps, blankets, flags, belts, bags, straps and footwear across References, Blockout and Refinement. See [Bending: neutral pose and movement](bending-clay.md) for neutral pose, [Hard surface: clay](hard-surface-clay.md) for rigid hardware, and [Models in parts: clay](parts-clay.md) for multi-part ordering.

## References

- Gather **Study** pictures for missing sides and joins: coats of the same cut, and for footwear the back, inside and sole to show how sole, seam and cuff join—even on stylized or invented designs.
- Solve odd or impossible details before Blockout (such as a strap swapping sides partway across), backing invented construction like a hidden seam with a real **Study** picture.
- Check shipped games of the same style and camera distance for fold scale, overlap and what is sculpted versus painted.

**Check:** Confirm missing sides and hidden joins have Study pictures of the same cut, and odd details or hidden seams are settled in `notes.md`.

## Blockout

Shape the bare body in neutral pose first via [Bending: neutral pose and movement](bending-clay.md), then build garments as thin closed sheets over that pose (`glopper tool clothes-from-body` builds fitted layers on a body). Keep only Blockout forms—smaller forms wait for Refinement and flat detail waits for Materials:

- **Clothes:** main volume, shape-making seams like a sleeve-shoulder ridge, and two or three large uneven outline bulges such as cloth gathered above a boot.
- **Shoes and boots:** shaft, foot, heel, plain sole and arch.
- **Belts and bags:** strap or body, plain buckle or clasp, and load-bearing loops and tabs.

On straps, ribbons and twisted bands, follow one face end to end and confirm which side the picture shows at each turn. Inspect the same pose with and without each layer (`glopper tool turnaround-sheet --colors` catches inner clay showing through) and check diagonals where cloth flares; daylight at shoulders or under a belt is a fault.

**Check:** Confirm thin closed walls, no inner color showing through (`turnaround-sheet --colors`), no daylight at shoulders or under a belt, clean diagonals where cloth flares, and twisted bands followed end to end including from diagonals. Fail Refinement detail such as treads or wrinkles in Blockout.

## Refinement

Sculpt forms that catch light or change an edge at closest camera distance: smaller folds, wrinkles, hems, piping, collars, buttons, treads, welt, laces, belt holes, rivets and strap edge thickness. Weave, stitching, flat seams, patterns, leather grain and scuffs wait for Materials.

- **Plan flow and pulls:** check a real picture first for what holds the cloth and which way it hangs, pulls or gathers. Vary fold size, spacing, depth and direction so folds do not look fake, and let them fade as they leave.
- **Keep walls even:** smoothing or pressing thin clay thins it and moves the back too. `glopper tool clay-brush` lays blended `fold` and edge-following `seam` or hem strokes without thinning walls.

**Check:** Trace fold pull direction on a close picture and confirm folds vary and fade without sculpted shadow or color edges. Slice thin walls at corners and ends—not only the middle—with `glopper tool cross-sections`, and slice openings like sleeves lengthwise to confirm depth.
