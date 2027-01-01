Detailed cloth clay is a closed shell with a front wall and a back wall, often holding hundreds of thousands of triangles. Thinning that shell automatically wastes roughly half the budget on the hidden inside, gives hems sharp corners, and chops gathers into jagged pieces.

This tool builds a light, single-layer game mesh within your triangle budget: the outer side players see, a rounded rim along every hem, and a short strip of lining tucked inside (so the cloth uses a two-sided material in the game). It works on shirts, trousers, skirts, wraps and a blanket on an animal, taking about 4 minutes for a large wrap.

![A trouser leg gathered above its cuff: clay at 456,000 triangles on the left, thinned automatically to 5,500 in the middle, and Cloth mesh at 5,500 on the right. Below, the two light meshes with their triangles drawn.](cloth-mesh.png)

## What changes in the mesh

- **Gathers and folds:** automatic thinning breaks gathers into pieces. Cloth mesh keeps a gather whole—or leaves fine seams, slits and small folds out whole for baking and names every one it skipped, which you can overrule per spot.
- **Hems and the inside:** automatic thinning gives the hem corners and spends about half its triangles on the hidden inside (2,681 of 5,500). Cloth mesh gives the hem a round rim and spends 919 triangles inside, nearly all for the short lining.
- **Cleaner shading:** the thinned mesh leaves 189 long, thin triangles that catch the light as scratches; Cloth mesh leaves 28.
- **Edges and small pieces:** rounded edges, such as on a fitted cover over a machine, stay in one even line while the flat cloth beside them stays flat. Small loose pieces, such as a patch on a skirt, stay too; any piece too small to keep is named with its size and place.

## Loops, covered cloth and limits

For a fitted garment, the body underneath gives the mesh its loops; loose cloth needs none. Cloth hidden under another garment can go coarse, or be taken away once you confirm no pose opens a gap.

Cloth mesh cannot do strips narrower than about 6 times their thickness, and sleeves and trousers can still go through themselves in the deepest bends, so always check them posed. The report names the worst distances from the clay, hems and corners included; square corners on a thick blanket stay the farthest off (about 5 mm on a blanket 6 mm thick).
