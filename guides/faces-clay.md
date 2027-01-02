# Faces: clay

Covers close-up faces, eyes and mouths on people, animals and creatures across References, Blockout and Refinement; people-only rules say so.

## References

- Under **Single view**, settle front and side views before Blockout; feature depth and the back of the head are easily left open.
- Gather **Study** pictures of close openings: an opening mouth (upper teeth) and an eye rim.
- Front and side views made from a user's angled picture must match it:
  1. No far eye or eyebrow shows in the side view.
  2. Match all three views to the same eye-to-chin height.
  3. Measure eyes, nose tip, lips and chin from the middle between the ears: sideways in the front view, forward in the side view.
  4. Turned by an angle, each point lands at *sideways × cos + forward × sin*.
  5. Where the user's picture differs, it wins; update width or depth in `notes.md`.

**Check:** Confirm close views cover front, side and visible openings, and that derived views pass the angled check.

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
- **One surface:** build the whole head (forehead, sockets, bridge, cheeks, muzzle, jaw, under the chin, back of the skull) through about 100–130 measured points for one half, mirrored: `glopper tool clay-from-shapes` with "points" and "half", or your own script. Never add and cut balls. 30 points were up to 14 mm off between them. Fur that changes the outline (cheek ruff, neck fur) belongs to this surface as a smooth swelling that thins toward ear and jaw, never lumps and never left for cards.
- **Measure rows:** from crown to under the chin; in each row, how far forward the surface is at several steps from midline to side (dense at brow, sockets, bridge and muzzle sides, sparse behind). Read sideways steps and the widths of muzzle, lips and cheeks at mouth height from the front photo, forward from the side photo, and the steps between from photos turned 20–50°. Before adding features, correct the points until `glopper tool reference-overlay` lists no clear miss.
- **Features and check:** add lids fitting eyeball and photo opening (no ring or gap), ears, mouth, and a nose whose openings have the slant and shape in the photo, never round drilled holes. Check 20–50° turned, above, and level `glopper tool cross-sections --across y` slices at nose, cheek and eye: widen smoothly nose to cheek, judging bridge step by eye.

Use `glopper tool fit-to-marks` and `reference-overlay` with 15–20 face points (within 2 mm) and solid form lines—eye socket, slant, nose bridge—never eyebrows, hair or color.

**Check:** Each round, inspect bare clay before hair or clothes from front, side, below, turned and above (not just the photo's angle), plus any head outline, for age, sex, character, expression, lid daylight and brow scowl. Slice with `glopper tool cross-sections`: lengthwise (nostrils, ears, mouths, muzzles—darkness proves no depth) and the face level. Never fail missing eyebrows or color.

## Refinement

Sculpt close forms: lid folds, lip edges and corners, sharp nostril rims, ear folds, frown lines, and teeth, gums and tongue inside any opening mouth. Pores, fine lines and lip color wait for Materials.

Keep lids wrapping eyeballs, the volume of the lips with clean corners, and reference expression. Never sculpt color borders (lip edge, nose leather meeting fur). Adjust nostrils, lids or lips alone with `glopper tool fit-to-marks --only`; run `glopper tool part-contacts` after moving lids or lips.

**Check:** Compare picture, Blockout and Refinement in both lights, including 25° above, to check mood. Confirm mouth interiors and slice openings lengthwise. Never fail color borders.
