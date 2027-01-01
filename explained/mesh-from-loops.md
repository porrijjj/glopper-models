Detailed clay can hold half a million tiny triangles—far too heavy for a game, and messy to bend. A good game mesh uses far fewer triangles arranged in clean rings—called **edge loops**—around eyes, mouths and joints, like neat seams on fabric so the skin folds smoothly instead of crumpling. Rebuilding those rings by hand takes most of an hour.

This tool takes a mesh that already has clean loops, wraps it onto your refined clay, and adds extra triangles only where curves need them until it reaches your triangle budget. A head takes about a minute and a half, and a hand takes about half a minute.

![A face as clay, thinned automatically to 10,000 triangles, and made with this tool at the same number. Below, the mouth opens: without loops its edge gets corners and the skin creases, with loops it stays round.](mesh-from-loops.png)

## Where the loops come from

The closer the starting loops match your clay, the tighter they land—in order from best to fallback:

1. **Your fitted Blockout base person:** the best choice for a human head, hand, foot or body, taken from before the clay was cut, melted or given more triangles. Mouth corners land within a third of a millimeter with no marks needed.
2. **A built-in base woman or man:** works with your marks file so features line up (without marks, a mouth corner can land 4 to 8 mm off). Base people fit people only.
3. **A four-sided quad mesh file (OBJ):** for animals or anything else, bring a quad mesh of that kind along with marks on both the clay and the quad mesh. A mesh made of triangles is refused because triangles do not show which way the rings run. Without a matching quad mesh, build the loops by hand instead.

## Spending triangles where they show

- **Hidden under hair or clothes:** pass covering parts (such as hair or garments) in the same position as the clay so the mesh goes coarse underneath them. Anything not covered counts as visible and stays round, so a bald head needs no cover.
- **Cut away behind eyes:** name parts of the cover, such as eyes, to remove the hidden mesh behind them (the tool stops if nothing—or all of the clay—sits behind them). Name both sides to cut behind both.
- **Finer or lighter spots:** eyelids, lips, nostrils, nose wings and nails stay dense automatically on base people, and you can name any base-person spot, mark name or position to keep dense or thin out (one side at a time; name both sides for both). Thinning a spot changes only that spot, leaves everything else as it was, and reports how many triangles it saved.

## What it tells you and what to check

The tool prints how close the light mesh sits to the open surface and its four worst spots. Places tucked deep inside (such as inside a nostril, visible from fewer than 20% of directions) appear on a separate line with their worst spot and what share of directions can see it (spots hidden from every direction are named but not drawn; without deep spots, that line is left out). It also reports triangle shape, open edges and open ends, nail fit, any marks that did not lie on the clay, and any self-crossings it fixed or left, and can draw a sheet comparing the clay, the light mesh and its triangles side by side with close-ups of the worst spots.

Inspect three places afterward: nostrils carved deeper after Blockout may not be followed all the way inside; shallow nails can lose their side edges and need baking or loops of their own; and open ends at the neck or wrists must be matched to the neighboring part.
