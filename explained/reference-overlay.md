This tool places plain clay right beside a reference picture from the same camera, and stacks them together like tracing paper over a drawing. Red shows where the clay sticks out past the picture, and blue shows where it falls short.

![Red marks where the oversized head and long flipper extend past the reference, while blue marks where the clay falls short.](overlay-real-catch.png)

## Finding the camera automatically

You can only compare a 3D model fairly with a flat picture when both are seen from the exact same angle. A camera off by only a few degrees makes good clay look too narrow, too tall or lopsided, and guessing yaw, height, tilt and lens by hand is slow and error-prone.

Mark about eight recognizable spots on a clay sheet and in the reference picture (such as eye corners, nose tip, chin and ear lobe, or the corners of a machine), spread across width, height and depth. If you roughly know which side a picture shows, put that angle in the marks file. With eight or more spots, the tool starts there and finds the exact camera, lens included. With fewer, it keeps your angle flat (no perspective), and two firm shared spots far apart (such as an eye corner and nose tip, or two corners of a machine) place and size the model, with an optional tilt if the subject leans (a tilt warning can also come from another animal's proportions, so look before turning the clay). A saved sheet remembers which part each mark lies on; an older sheet can be refused when several parts share a name, so make a new sheet then. You can also mark straight direction lines in the picture that run right to left, bottom to top, or back to front on the subject, such as the straight edges of a box. Because direction lines come only from the picture, they find the camera angle without relying on the clay, and they even work before any clay exists.

The tool works out the camera angle on its own, and the same marks file works directly in Turnaround sheet and the other tools. It prints that camera as four numbers—copy them into the marks file to lock the camera there. It keeps the camera upright with no perspective unless the marks clearly call for tilt or perspective, so a flat drawing stays flat and a close-up photo gets the lens it needs. Green rings show how closely each spot landed, and marked lines appear in green beside the camera's matching direction in blue; once clay and picture sit large and side by side, you can refine the marks for an even tighter match.

When no single camera can explain the marks, or when the spots and direction lines disagree, the sheet prints a clear red warning naming the marks that stand out most (and follows the lines when both are given). That tells you to inspect the marks first. If the marks are right, either a part is posed, the clay differs from the picture (as it always does with another animal or design), or the picture was not drawn from one true camera.

## How far, and which way

An outline that is slightly off tells you something is wrong, not how far to fix it. For a picture of your exact design, the tool also measures each marked spot and says how many millimeters to move the clay—first as you see it in the picture (up, down, left, right), then along the model's x, y and z. The largest miss comes first, and spots that already fit are left out.

![Arrows on a green lizard with a lantern. The hand and lantern hang about 50 mm too low, so two filled arrows point up; a smaller hollow arrow at the snout is less sure.](overlay-moves.png)

Above, the clay's left hand and lantern were pushed down 55 mm on purpose. Each arrow starts where the clay sits and ends where it belongs, at true length, reading 51 mm and 50 mm—a few millimeters shy because the fit comes from the spots themselves.

Before those moves, it lists the worst distances between pairs of marked spots and by what percent each is too large or too small on the clay. Those sizes stay true even if the whole model sits slightly off to one side, and you can pick which pairs to check.

**How sure is it?** Because the tool places and scales the model from your spots alone, far-off spots get less say so one bad mark cannot drag the rest along. The tool then re-checks with each spot dropped in turn and with slightly turned cameras that fit almost as well. Any gap that shrinks by half or more is marked **less sure** with a hollow arrow, though still listed at full size. When the whole camera is in doubt, every gap is less sure.

A small slip matters most on short distances: two millimeters at each end of a 28 mm feature is already a 14% error, and in a small picture a pixel or two can make a narrow span like lip height look a quarter off, so that distance is marked **less sure** too. If you marked the same spots in another picture from nearly the same side, the tool checks that picture as well. When both show the miss, it is sure (though a mark placed wrong on the clay itself still looks sure in every picture); when the other does not, the distance moves under **Check these marks first**, because a mark is likely off or the two pictures disagree.

**What it cannot know:** if every spot is off the same way—like a head that is too big all over—the tool thinks it fits. And a flat picture shows no depth.

## Marks that stay put while you work

When you reshape a model by only moving its surface points, each marked spot stays on the same triangle—not necessarily on the same feature. Name the original file in your marks file to carry marks across edits; if the triangles change, or the original file was edited after you marked its sheet, the tool warns you and stops instead of measuring from a shifted mark.

If a corner or ear lobe is reshaped, its carried mark can slide off the feature and tell you to move the clay the wrong way. To make spotting that easy, the tool writes a close-up sheet beside your output (match-marks.png, continuing onto match-marks-2.png past 15 marks), and removes it once a later run on changed clay or marks has nothing left to check. For each picture it pairs up to three worst-missing marks—plus up to two whose clay was reshaped most—side by side at one scale, showing only the worse of a left/right pair. It does not judge whether a mark is right (fitting marks appear too), so look at each pair and re-place any mark that slid off before moving clay; you can read new pixels straight off that close-up sheet.

## The frames on the sheet

- **Reference:** the target picture you are matching.
- **Model:** the plain clay seen from the matching camera angle.
- **Model over reference:** both stacked together, with red and blue differences on cut-out references, or a bright colored outline when the reference has a full background.
- **Moves in millimeters:** a close-up of the marked spots with an arrow for each gap (shown only when something misses).

## When the outline is off

Marked spots miss the curves between them, and hair has no firm spots at all. Trace the outer edge in each picture as an outline, and the tool compares it against the clay's own edge. It reports the average miss and up to three worst stretches—where they sit, whether the clay is too large or too small, and by how many millimeters—filled on the sheet in red (too far out) and blue (too short).

**Loose curls do not count.** The tool smooths out single curls to compare the main mass, not every lock, and tells you how small a miss it ignores for mark and curl tolerance.

**Only real edges are measured.** A jaw drawn across the neck sits on the surface rather than an outer edge, so the tool skips that stretch and says so—same if the clay is too far off to match.

**Untraced edges are flagged.** Hair can fit from the front yet look like a wedge from the side. When much of the clay's edge has no outline nearby, the tool tells you where to trace next.

Inner lines (like a brow ridge or seam) are measured only when marked on the clay under the same name; otherwise they are drawn only.

## Forms inside the outline

Outlines alone say nothing about the forms inside them. Add traced inner lines (brow ridge, lids, lips or jaw—never an eyebrow, which is only hair and color) and an outline to the marks file, and the sheet draws them on the clay from the matching camera—once the part lines up, shifted inner forms stand out right away. With photos of another animal or design, the marks only give place, size and angle: the photo always differs from the clay, so misses and red or blue edges are no faults there. Look at those photos beside the clay in Turnaround sheet (or in the matched side-by-side frame here) and look for what all the photos share.

## Locking two spots when one part is off

If you set a straight camera by hand, the tool scales the whole model evenly to fit the subject's height or width. When one part like a head or flipper is far too large, automatic fitting shrinks everything else to make room, lighting up the whole body in red and blue. Aligning on two spots on the good body keeps everything else steady so only the faulty part stands out.

![Automatic fitting makes the whole body look wrong, while locking two spots on the body isolates the oversized head and flipper.](overlay-two-spots.png)

## What an overlay cannot show you

Without traced inner lines, an overlay only compares the flat outer edge from one angle. Clay can fit an overlay closely while hiding a sunken belly, a flat back or a boxy turn.

A camera match is also only a guide, never a guarantee. Too few points, points all in one flat plane, or one shaky mark leaves the camera unreliable. Even when the rings look tiny, a fault in the clay can pull a point-only camera toward itself and hide part of the error, so always inspect the clay from other angles with your own eyes.
