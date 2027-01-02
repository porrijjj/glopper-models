# Faces: clay

Covers close-up faces, eyes and mouths on people, animals and creatures across References, Blockout and Refinement; people-only rules say so.

## References

- Under **Single view**, settle front and side views before Blockout; feature depth and the back of the head are easily left open.
- Gather **Study** pictures of close openings: an opening mouth (upper teeth) and an eye rim.
- For a close animal or creature face, write these sizes in `notes.md` as shares of the height of the head from crown to chin, each with the photo it was read from: the width of the head at the top, at the brow, at the cheeks and at the mouth; how far below the crown the cheek ends in the side view; the distance from mouth corner to mouth corner; the width of the nose; the distance between the eyes; and the width of one eye opening.
- Front and side views made from a user's angled picture must match it:
  1. No far eye or eyebrow shows in the side view.
  2. Match all three views to the same eye-to-chin height.
  3. Measure eyes, nose tip, lips and chin from the middle between the ears: sideways in the front view, forward in the side view.
  4. Turned by an angle, each point lands at *sideways × cos + forward × sin*.
  5. Where the user's picture differs, it wins; update width or depth in `notes.md`.

**Check:** Confirm close views cover front, side and visible openings, that derived views pass the angled check, and that the face sizes of any close animal or creature are written in `notes.md`.

## Blockout

Shape primary shown features from masses. For a realistic human head:

- **Cheeks:** turn from high point into hollow.
- **Jaw:** real back edge, never an oval with a nose.
- **Neck:** flare into skull and shoulders.
- **Brow:** shape the brow ridge itself.
- **Eyes:** lids wrapped around eyeballs (~24 mm on human adults).
- **Mouth:** lips on the tooth curve.
- **Nose:** nostril wings creasing into cheeks, with real openings.
- **Ears:** rim and bowl.

For a realistic adult person, `glopper tool base-person` gives a neutral base; fit whole so the neck stays joined, reshape all surfaces, and keep no unshown traits.

For close animal or creature faces:

- **Head outline first:** before the first shape, never last, trace crown, forehead, eye dip, bridge, nose and underside, lip and chin on straight side photos (two if available), apart from body marks, placed by eye, nose tip and chin. Run `glopper tool reference-overlay` each round and after edits (moving eyes sinks the bridge); body outlines pass a 10 mm low bridge.
- **One surface:** build the whole head (forehead, sockets, bridge, cheeks, muzzle, jaw, under-chin and back of skull) through 100–130 mirrored half-head points via `glopper tool clay-from-shapes` ("points" and "half") or your own script, never added and cut balls; 30 points miss by up to 14 mm. Shape fur that only thickens the head—cheeks, cap, neck, ruff—into this surface as a smooth swelling thinning toward ear and jaw, never as lumps, a separate part or left for cards.
- **Measure rows:** go from crown to under the chin, setting how far forward the surface lies at steps from midline to side (dense at brow, sockets, bridge and muzzle sides, sparse behind). From the front photo read sideways steps, the width of the flat bridge top, the fullest muzzle height, and the widths of muzzle, lips and cheeks at mouth height; read forward depth from the side and steps between at 20–50°. Check each step down the rows so depths reverse only where photos do, and let each row cross the midline without a dip, or mirroring leaves a groove up the forehead; row-to-row scripts must smooth across rows before cutting openings ("points" gives no stripes). Fix points from `reference-overlay` misses before adding features.
- **Features and check:** add the lids with `glopper tool clay-eyelids` from the opening in the photo, on the smooth head, never by cutting a hole and setting an eyeball behind it; the lids must touch the eyeball all around, both corners included, seen from the front, turned and from the side (no ring or pockets). Add ears, a nose whose openings match the photo's slant and shape (never round drilled holes), and a closed mouth where two lips meet in one clean, shallow seam. Check the head turned 20–50°, from above, and in level `glopper tool cross-sections --across y` slices at nose, cheek and eye: the face widens smoothly from nose to cheek, with any bridge step judged by eye. Where two soft pads meet under the nose, as on cats and dogs, a level slice between nose and mouth must show two round arcs meeting in the middle, never one sloping wedge with a line down the middle. Before the review, remeasure all of the face sizes written in `notes.md` on the finished clay, following "Before the review" in [Make a Blockout](making.md).

Use `glopper tool fit-to-marks` and `reference-overlay` with 15–20 face points (within 2 mm) and solid form lines—eye socket, slant, nose bridge—never eyebrows, hair or color.

**Check:** Each round, inspect bare clay before hair or clothes from front, side, below, turned and above (not just the photo's angle), plus any head outline, for age, sex, character, expression, lid daylight and brow scowl. Slice with `glopper tool cross-sections`: lengthwise (nostrils, ears, mouths, muzzles—darkness proves no depth) and the face level. Never fail missing eyebrows or color.

## Refinement

Sculpt close forms: lid folds, lip edges and corners, sharp nostril rims, ear folds, frown lines, and teeth, gums and tongue inside any opening mouth. Pores, fine lines and lip color wait for Materials.

Keep lids wrapping eyeballs, the volume of the lips with clean corners, and reference expression. Never sculpt color borders (lip edge, nose leather meeting fur). Adjust nostrils, lids or lips alone with `glopper tool fit-to-marks --only`; run `glopper tool part-contacts` after moving lids or lips.

**Check:** Compare picture, Blockout and Refinement in both lights, including 25° above, to check mood. Confirm mouth interiors and slice openings lengthwise. Never fail color borders.
