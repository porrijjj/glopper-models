This tool places plain clay right beside a reference picture from the same camera, and stacks them together like tracing paper over a drawing. Red shows where the clay sticks out past the picture, and blue shows where it falls short.

![Red marks where the oversized head and long flipper extend past the reference, while blue marks where the clay falls short.](overlay-real-catch.png)

## Finding the camera automatically

You can only compare a 3D model fairly with a flat picture when both are seen from the exact same angle. A camera off by only a few degrees makes good clay look too narrow, too tall or lopsided, and guessing yaw, height, tilt and lens by hand is slow and error-prone.

Mark about eight recognizable spots on a clay sheet and in the reference picture (such as eye corners, nose tip, chin and ear lobe, or the corners of a machine), spread across width, height and depth. If you already know the side a picture is seen from, giving that angle in the marks file lets two firm shared spots far apart (such as an eye corner and the nose tip, or two corners of a machine) place and size the model, with an optional tilt if the subject leans (a tilt warning can also come from another animal's proportions, so look before turning the clay). A saved sheet remembers which part each mark lies on; an older sheet can be refused when several parts share a name, so make a new sheet then. You can also mark straight direction lines in the picture that run right to left, bottom to top, or back to front on the subject, such as the straight edges of a box. Because direction lines come only from the picture, they find the camera angle without relying on the clay, and they even work before any clay exists.

The tool works out the camera angle on its own, and the same marks file works directly in Turnaround sheet and the other tools. It keeps the camera upright with no perspective unless the marks clearly call for tilt or perspective, so a flat drawing stays flat and a close-up photo gets the lens it needs. Green rings show how closely each spot landed, and marked lines appear in green beside the camera's matching direction in blue; once clay and picture sit large and side by side, you can refine the marks for an even tighter match.

When no single camera can explain the marks, or when the spots and direction lines disagree, the sheet prints a clear red warning naming the marks that stand out most (and follows the lines when both are given). That tells you to inspect the marks first. If the marks are right, either a part is posed, the clay differs from the picture (as it always does with another animal or design), or the picture was not drawn from one true camera.

## How far, and which way

An outline that is slightly off tells you something is wrong, but not what to do about it. So for a picture of your exact design, the tool also measures the gap at every spot you marked. It says how far to move the clay in millimeters, first the way you see it in the picture (up, down, left, right), then along the model's own x, y and z. The largest gap comes first, and spots that already fit are left out.

![Arrows on a green lizard with a lantern. The clay's hand and lantern hang about 50 mm too low, so two filled arrows point up. A small hollow arrow at the snout is less sure.](overlay-moves.png)

In the picture above, the clay's left hand and lantern were pushed down 55 mm on purpose. The arrows start where the clay is and end where it should be, at their true length, and say 51 mm and 50 mm. The few missing millimeters are explained below.

After that come distances between two spots, such as the height of the lips. They are useful because they stay the same even when the whole model sits a little too high or too far left. You can name the ones you care about.

**How sure is it?** The tool has to guess where the model sits and how large it is, and it only has your spots to go by. One wrong spot could pull all the others along, so spots that miss by a lot get less say. Then the tool tries again with each spot left out, and with cameras that are turned a little but fit about as well. A gap that shrinks by half or more in one of those tries is called **less sure** and gets a hollow arrow. It is still listed with its full size. When the tool doubts the whole camera, every gap is less sure.

**What it cannot know:** if all your spots are off in the same way, such as a head that is too large everywhere, the tool sees a head that fits. It also cannot see depth, because a flat picture has none.

## Marks that stay put while you work

If you reshape a mesh by only moving its points, every spot you marked is still on the same little triangle afterwards. Name the file you marked first in the marks file, and the marks travel along: you mark once and run the same command after every change. If the triangles are no longer the same, or the first file was changed after you marked it on a sheet, the tool says so and measures nothing, because a mark in the wrong place is worse than none.

## The frames on the sheet

- **Reference:** the target picture you are matching.
- **Model:** the plain clay seen from the matching camera angle.
- **Model over reference:** both stacked together, with red and blue differences on cut-out references, or a bright colored outline when the reference has a full background.
- **Moves in millimeters:** a close-up of the marked spots with an arrow for each gap. It is only there when something misses.

Outlines alone say nothing about the forms inside them. When you trace inner lines such as brow, lids, lips or jaw on the reference and put them in the marks file, with the outline if you like, the sheet draws those same lines on the clay from the matching camera, so once that part is lined up properly, shifted inner forms stand out right away. With photos of another animal or design, the marks only give place, size and angle: the photo always differs from the clay, so misses and red or blue edges are no faults there. Look at those photos beside the clay in Turnaround sheet (or in the matched side-by-side frame here) and look for what all the photos share.

## Locking two spots when one part is off

If you set a straight camera by hand, the tool scales the whole model evenly to fit the subject's height or width. When one part like a head or flipper is far too large, automatic fitting shrinks everything else to make room, lighting up the whole body in red and blue. Aligning on two spots on the good body keeps everything else steady so only the faulty part stands out.

![Automatic fitting makes the whole body look wrong, while locking two spots on the body isolates the oversized head and flipper.](overlay-two-spots.png)

## What an overlay cannot show you

Without traced inner lines, an overlay only compares the flat outer edge from one angle. Clay can fit an overlay closely while hiding a sunken belly, a flat back or a boxy turn.

A camera match is also only a guide, never a guarantee. Too few points, points all in one flat plane, or one shaky mark leaves the camera unreliable. Even when the rings look tiny, a fault in the clay can pull a point-only camera toward itself and hide part of the error, so always inspect the clay from other angles with your own eyes.
