A tailor who measures only the shoulders cannot say that the whole coat fits. It is the same with a model's outline: any stretch nobody laid beside a picture can be wrong without anyone noticing.

## What the tool checks

It takes the outline of the attached model from the front or back and from a side, then lays the outlines traced on the approved reference pictures over it using the points marked on both. The sheet shows gaps without a reason in red and gaps with a reason in gray. The finding names long gaps.

Several pictures from nearby angles count together, including from the opposite side. Pictures from clearly different angles are compared separately: the best covered angle counts, and the finding names the pictures it did not use. A different pose—or another individual of the same kind—is no fault, because the traced lines are bent to the marked points first.

## What it needs

Attach the marks file from Reference overlay as supporting material, along with every sheet (or earlier model file) it names. Mark the approved reference picture itself, not a copy or a crop. For each picture, include:

- four or more points on the model, including tips such as the ends of the head, hands or feet (without tip points, a line in another pose can miss the clay),
- the whole `outline` traced along the visible edge (not needed on a transparent background, which carries its own outline),
- its `angle`, if fewer than eight points are marked or the camera is hard to place.

## What no picture shows

Compare at least one side with no more than a fifth left out. Only one side can rely on a whole-side reason. If no picture shows it straight on, trace what you can. The reason covers gaps even between marked points.

- For the front or back, put `"unseen": {"front": "All front and back views are at an angle."}` beside `"pictures"`. Use `"side"` for a side view. This also works when no picture shows that side at all, or when none of its pictures can be laid over the model.
- For a hidden stretch, put `"unseen": [{"from": "hip", "to": "knee", "why": "covered by the coat"}]` inside the picture. All such stretches on a side together may cover up to 20% of its outline.

The finding gives the share left out, the maker's reason and which pictures to check. The sheet omits a side only if none of its pictures could be laid over the model.

## What the reviewer judges

The tool only checks that the whole outline was compared, never how well the model matches. Whether the shape and proportions actually match the pictures is judged by the reviewer under **Looks like the reference**.

The reviewer opens each picture named in the finding and judges whether each reason holds; if a picture does show the rest, it must be marked and traced too.
