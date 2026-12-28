Clay pictures hide everything a texture does. This tool puts the textures back on and then takes them apart again, like a mechanic who first drives the car and then opens the hood.

Without any option it makes one sheet with a small picture of everything. Ask for one thing by name, and only that is drawn, large.

## The same model, with the lamp moved

A picture of a bump always looks fine in one light. Move the lamp, and the tricks show:

- **Bumps the wrong way round:** the side that should catch the light is dark. A rivet looks like a hole.
- **Light painted into the color:** a shadow stays where it is while the lamp moves.
- **Nothing but plastic:** the shine looks the same all over, because the roughness never changes.

![A mallet lit from the left and from the right. In the lower row the bumps are turned over, so the rivets look pushed in.](textured-lights.png)

Metal needs something to mirror. It gets a simple room with a dark floor, a bright ceiling and three lamps, the same in every picture.

## Each map alone

A finished picture can look good while one of its maps is almost empty. Here every map lies on the model by itself, without any light: color, roughness, metal, bumps, shade and glow.

![The color, roughness, metal, bumps and shade of the mallet, each alone.](textured-maps.png)

## The checkerboard

Imagine wrapping a present in checkered paper. Where the paper is pulled, the squares get long. Where you used a piece with finer checks, they get small.

- **Squares** all hold the same number of texture pixels. Small squares mean a sharp surface, large ones a blurry one, and a sudden change between neighbors is easy to spot.
- **Violet squares** are mirrored, and so is the F in them. Letters would read backward there.
- **Stretch** turns orange. **Sharpness** turns blue where it is finer than usual and brown where it is coarser.

Stretch and mirroring can be on purpose. The tool shows them and doesn't judge. It works before there is any map, so a layout can be checked before anything is baked.

![Squares, stretch and sharpness on a good layout above, and on one with a pulled, a mirrored and a finer piece below.](textured-layout.png)

## Bare bumps on clay

Only the bumps, on the gray clay you know from the other tools, lit from the left and from the right. Put the sculpted clay beside it, and a detail that got lost on the way is easy to see.

## Hair, leaves and glass

Cut-out edges are drawn as a game draws them, on a light and on a dark background. Another picture gives each kind of edge its own color. A one-sided card is simply gone from behind, as in a game, and red in that picture. Vertex colors come last.

![Hair cards with thin and thick strands on light and dark, and the kinds of edges in colors.](textured-edges.png)

## As small as in the game

A lighter level of a model only has to look right from far away. Say how many pixels tall the model is on the screen, and both levels are drawn exactly that small, side by side. Below, the same pixels are enlarged. Look at this sheet at its full size, or it shows less than there is.

![The full mallet and a lighter level, 86 pixels tall, and the same pixels enlarged.](textured-pixels.png)

## The words on the sheet

They list every map with its size, how many texture pixels each part has for a meter, how much is stretched or mirrored, and in red what is missing or can't be drawn.

## What it misses

- Nothing casts a shadow, and nothing mirrors its neighbors.
- Skin that light shines through, clear coats, glass that bends light and velvet are left out. The sheet names them.
- See-through surfaces are always in the right order here. A game can get that wrong.
- A model with a skeleton is drawn as it is stored, not in a pose.
- Every engine has its own light, so the final look has to be checked there.
