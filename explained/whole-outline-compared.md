A tailor who measures only the shoulders cannot say that the whole coat fits. It is the same with a model's outline: any stretch nobody laid beside a picture can be wrong without anyone noticing.

## What the tool checks

It takes the outline of the attached model from the front or back and from a side, then lays the outlines traced on the approved reference pictures over it using the points marked on both. Every gap without a traced line of its own is drawn in red on the saved sheet, and long gaps are named in the finding.

Several pictures from nearby angles count together, including from the opposite side. A different pose—or another individual of the same kind—is no fault, because the traced lines are bent to the marked points first.

## What it needs

Attach the marks file from Reference overlay as supporting material, along with every sheet (or earlier model file) it names. Mark the approved reference picture itself, not a copy or a crop. For each picture, include:

- four or more points on the model, including tips such as the ends of the head, hands or feet (without tip points, a line in another pose can miss the clay),
- the whole `outline` traced along the visible edge (not needed on a transparent background, which carries its own outline),
- its `angle`, if fewer than eight points are marked or the camera is hard to place.

## What no picture shows

If part of the outline (up to a fifth of one side) or one side is missing from the pictures, say so in the marks file with the reason. If a side picture shows only one part (such as a head), that part is compared and the same side-level reason covers everything beyond the marked area; any gap inside the marked area still fails, and at least one side must be compared whole. Because the tool sees only marks and cannot judge whether a reason is true, the finding opens with anything left out—how much of which side, the reason, and which picture to open. On the sheet, unseen stretches appear in gray and a wholly unseen side is omitted.

- A stretch: `"unseen": [{"from": "hip", "to": "knee", "why": "covered by the coat"}]` in the picture.
- A whole side, or the rest of a side beyond a partial picture: `"unseen": {"side": "only the head is shown from the side"}` beside `"pictures"`.

## What the reviewer judges

The tool only checks that the whole outline was compared, never how well the model matches. Whether the shape and proportions actually match the pictures is judged by the reviewer under **Looks like the reference**.

The reviewer opens each picture named in the finding and judges whether each reason holds; if a picture does show the rest, it must be marked and traced too.
