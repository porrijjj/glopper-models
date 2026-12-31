Reading a turnaround sheet is like walking in a full circle around a statue without changing how close you stand. The solid black outlines along the bottom strip away lighting so the outer shape stands on its own.

![A full turnaround sheet shows the penguin from all around, raised angles, top and bottom, with solid black outlines underneath.](turnaround-penguin.png)

## What fills the sheet

- **Straight-on ring:** eight evenly spaced views walking all the way around the clay.
- **Raised, top and low views:** higher and lower angles that catch flat crowns, hidden undersides and chin shapes.
- **Added custom angles:** any extra angle chosen for a closer look appears right at the top.
- **Black silhouettes:** flat shadow outlines along the bottom that make lopsided edges or awkward gaps jump out.
- **Red warning patches:** any surface pointing the wrong way lights up in bright red.
- **Triangles:** an optional view draws the sides of every triangle over a paler surface, to see where a game mesh spends them.
- **Per-part colors:** an optional color view gives each part its own color with a key at the top so spots where one part pokes through another stand out.
- **At a real game distance:** an optional perspective view shows the model at its true size on a 1080-pixel-high screen from a chosen distance, lit from both sides (front and back slightly turned and raised by default). Small pictures are enlarged by whole pixels with no detail added, and anything larger than the screen is cut off at the sides; look at the sheet at full size.

![A close-up turnaround view highlights a flipped cheek patch and the inside of an open belly hole in bright red.](turnaround-flipped-closeup.png)

## Triangles and two-sided sheets

On a game mesh you can draw the triangles over the surface, on the full sheet and on close-ups. The lines grow fainter where triangles are tiny, so the form still shows; zoom in there to tell them apart.

![Triangle lines over a chest: long ones on its flat sides and many small ones on the cloth over the lid.](turnaround-triangles.png)

Cloth, hair cards and other open sheets are often marked two-sided, so a game draws them from behind too. Their back is then plain gray, lit like a front. A face in the sheet that is turned against the others is still red from the side where it is wrong. Without the mark the whole back is red, because a game would not draw it.

![A sheet of cloth three times: one-sided with a red back, two-sided with a plain back, and two-sided with one flipped face in red.](turnaround-two-sided.png)

## Shaded hollows and two lights on close-ups

Every clay render darkens spots on the model (not the picture) the less light reaches them past nearby clay, keeping about a third of their brightness at the deepest spots so shape still shows. Depth versus width decides: wide and shallow stays light, wide and deep gets dark, and deep openings read darker than shallow ones of the same width. Older sheets differ inside and right beside deep openings (now darker and evenly shaded, with rims beside them no longer shining), and the crease under an ear rim can be a bit darker; the rest looks as before.

On large game-mesh triangles, this darkening can shift per triangle, making streaks near a cuff or down a button look like bad shading on a clean mesh. Turn it off to disable all of it and see only the mesh's shading: any streak that stays is real.

![A boot below its cuff, twice. With darkened hollows there are streaks under the cuff, and without them the same mesh is smooth.](turnaround-no-hollows.png)

When you zoom in on a close-up region at chosen angles, each angle is drawn twice: once lit from the left and once lit from the right. A single light can hide a bump or make a shallow dip look the wrong way round. Seeing both lights shows the true shape, and a form that appears under only one light is still really there.

![Lit from the left, the groove around the face looks like a raised rim; lit from the right, it shows as the groove it is.](turnaround-two-lights.png)

## Good for volume, symmetry, close spots and rounds

Because every frame shares one scale, lopsided flippers, a sunken back or a flipped surface jump out right away. The sheet can also zoom in on one small region, like a scarf knot or flipper gap, to inspect tight forms from every side.

Putting earlier rounds side by side with the latest clay in the same frame makes regressions easy to spot. Fixing one fault often softens or shifts something nearby that was already right, and seeing every version from the same camera at one scale shows at a glance what improved and what slipped.

You can also place one or more reference pictures right beside the clay and earlier rounds in one sheet, using the same marks file as Reference overlay. Seeing only earlier and newer clay can fool you when the newer clay looks better yet still misses the design; putting the reference beside both shows what improved and what is still wrong. Every picture in the marks file that shows the place appears once, beside clay seen from that picture's own angle at the same place and size, lit from both sides (and you can add extra clay angles from other sides). When you know the side a picture is seen from, two firm shared points far apart (such as an eye corner and the nose tip, or two corners of a machine) plus that side are enough, with an optional tilt if the head or picture leans; with eight or more shared points, you can leave the angle out or give it as a starting guess, and the tool finds the camera with the picture's own tilt and perspective (perspective views carry no ruler). The sheet warns in red when three or more marks clearly do not fit a given angle, or when the subject looks tilted against the clay (another animal's proportions can cause that tilt warning too, so look before turning the clay). Photos of other animals or designs work too: the marks only set place, size and angle, so a difference from the clay is no fault by itself; look for what all the photos share. In a close-up, any picture that does not show that spot is left out and named; if none shows it, the sheet says so in red and shows only the clay.

![The painted reference penguin head sits beside an earlier round and the newest clay round at one size. The newest round adds the eyes and looks better, while the reference shows the beak is too long in both.](turnaround-reference.png)

## What a turnaround sheet leaves out

Without reference pictures, a turnaround shows only the clay. Even with reference pictures placed beside the clay from a marks file, a wrong given angle brings a red warning only when three or more marks clearly do not fit it; many wrong angles still stay quiet, so comparing how both are turned remains the way to catch and adjust one, and with fewer than eight marks a given angle keeps the clay flat without matching the picture's perspective. The pictures sit beside the clay for your eye to compare, never stacked over it; for outlines and traced inner lines laid directly over a picture, or rings on every mark, use Reference overlay. A turnaround also cannot look inside hidden contacts where two parts overlap beneath the surface.
