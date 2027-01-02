This tool gives the clay file a quick health summary before a review. It opens with the totals, any faults and four pictures, and lists the parts below. Whenever something is wrong, the trouble lines turn red and a red ring marks each surface fault on the clay: solid when you can see it clearly, and dashed when it is partly or fully hidden.

![A clean summary confirms closed surfaces and plain clay across four angled views.](summary-clean.png)

## Everything the summary inspects

- **Size and complexity:** overall width, height and depth, plus the triangles of each part and of each group of parts, and how many separate shapes a part has if it is more than one.
- **Closed surfaces:** catches holes, flipped faces, faces folded flat onto themselves, inside-out shapes and surfaces passing through themselves.
- **Shading normals:** flags stored normals (directions saved in the file that tell a game how light falls on the surface) in red when they do not fit the shape, and lists parts with no saved normals in neutral gray so you know they are shaded flat. Up to three visible single points whose saved shading normal points at least 40 degrees away from the surface around them—while the points beside them are fine and the spot is big enough to see—are ringed in green. Such a point shows as a small dark or bright spot on a smooth surface (often a dark slit after thinning triangles, fixed by recomputing the stored normals on the finished mesh). Green rings are a hint and never fail the file, because shading is sometimes set that way on purpose; tiny spots and neighboring wrong directions can go unmarked.
- **Plain clay:** flags painted color, photo textures, metallic finish, glow, transparency, multiple shades of gray, or one part shinier than another.

![A faulty summary lists surface leaks and the painted beak in red words, and rings each broken surface spot on the gray clay.](summary-faulty.png)

## A list that stays short

Parts are listed under the group they belong to in the file. Parts that repeat, like the nails of a chest, share one line as long as nothing is wrong with them. A part with a fault always keeps its own line, and its group comes first.

Every line says where the part is, by its middle and its size in meters. To look at a part up close, give those numbers to the turnaround sheet's close-up so you do not have to guess.

## Say which stage the model is at

The file cannot say what it is meant to be, so whoever runs the tool names the stage:

- **Blockout and Refinement:** closed, plain clay. A model without a named stage is inspected this way too.
- **Game mesh:** still plain clay, but it can be open on purpose.
- **Materials, Rigging and LODs:** it can be open and have textures, and its materials are listed.

## A game mesh can be open on purpose

Clay has to be closed, so every open edge is a fault. A game mesh may be open where cloth has one layer or an end is hidden. For a game mesh, openings are counted, measured and ringed in blue as places to look at: is each one there on purpose, and can a camera see into it? Long, very thin triangles whose shading turns away from what lies around them can show as bright or dark scratches, often from automatic thinning or points nearly in a line. Up to 20 of the longest are ringed in purple (bevels, hems and flat areas are left out) as places to look at up close, not faults by themselves. Every other fault stays red.

![A game mesh of a chest with a blue ring around the cloth over its lid and one around its open bottom. Its sixteen rivets share one line.](summary-game-mesh.png)

## Unwanted creases against the smooth clay

Rebuilding dense approved clay with far fewer triangles can leave small creases or folds where patches meet—showing as scratches, cuts or pinches up close, even when the mesh looks clean on its own.

When you give the approved clay in the same pose and place, the summary rings in orange up to 20 visible spots where the mesh turns sharply (40 degrees or more) while the clay is smooth, sharpest first, and prints close-up numbers for the turnaround sheet. Orange rings are places to inspect and never fail the file, since a crease can be intentional. If other parts are worn over this one (such as a coat over a shirt), include those parts and their clay too so covered areas are left out. Soft pinches—such as where a seam's rows stop—cannot be told from a real seam and go unmarked, so still check patch borders by eye at the closest camera distance.

![An orange ring marks a sharp crease on the game mesh where the approved clay beside it is smooth.](summary-new-creases.png)

## Pieces of clay missing from the mesh

A small piece tucked between layers can look hidden and get left out of a light mesh by mistake, leaving a gap you can see through from the side.

![Missing from mesh](summary-missing.png)

With the approved clay given in the same pose and place, pink rings mark up to 20 visible spots where clay shows from outside and the mesh has nothing there, at any distance, farthest from the nearest mesh first (shallow relief meant for baking is skipped; most hair cards get no ring because flat cards lie near the clay and face the same way, though a lock standing out with no card can get one). Like orange rings, pink rings are places to look at and never fail the file: a piece may be left out on purpose, or covered by another part worn over it—include those outer parts and their clay to leave covered spots out. Each line names the clay part, an estimate of how far the clay there sits from the nearest mesh (not the size of the missing piece), and a close-up spot and viewing angle so the turnaround sheet can show clay and mesh side by side where the gap shows.

At least two visible sides of a piece must meet at a clear angle (60 to 120 degrees), so a very thin missing piece showing only its front and back can go unmarked, along with very small pieces, missing flat faces and pieces seen only at a slant. Something can still be missing without a pink ring, so check the mesh beside the clay from the side, from below and into every gap between layers.

## Close-ups of marked places

When a game mesh has marked sharp turns, missing clay or visible thin triangles, a row of close-ups appears right under the four main views—up to three spots, or two on a narrow sheet when the clay is included. It picks the worst visible spot of each kind first, then a second of each; openings and thin triangles hidden from every direction get no close-up, and when none of these are marked that row does not appear.

In that row, when the approved clay is given, each spot shows the clay beside the mesh from the same camera and in the same light (without the clay, only the mesh appears). Sharp turns and thin triangles are lit from the side so scratches show, while missing clay uses normal light. Each close-up is drawn at the scale of a 1080-line screen from 35 cm away and enlarged three times, so a long scratch or wide gap may show only in part, and a soft scratch can still look faint. Because this row shows only a few spots, still check the rest of the ringed and listed places (up to 20 of each kind) with the turnaround sheet.

Up to three green-ringed shading spots appear in a row of close-ups of their own, lit from the side from a direction where nothing blocks the view, at the same 35 cm scale enlarged three times. These close-ups show only the model itself, even when the approved clay is given.

## What moves the model

Wherever the file has a skeleton, the summary says how many joints it has and the most joints that pull any single point. It also names the clips with their length and the face or body shapes. Before Rigging, it reminds you to leave out a skeleton that was only for trying poses. In Rigging, a file without a skeleton is a fault, and so is a part that stays behind when the skeleton moves.

Red lines name what is broken in a way no picture at rest shows:

- **Points without a joint:** they stay behind when the model moves.
- **Weights that do not add up:** each joint pulls a point by its share. If the shares are not a whole together, every program may move that point differently.
- **Saved bent:** the model stands in another pose than the one its skeleton was fitted in, so every turn starts from the wrong place.

How the model bends is for the Poses tool to show.

## Materials and their maps

From Materials on, the summary lists every material with its maps and their sizes, and says if it is cut out, see-through or two-sided. Red lines name what is missing: a map that the file asks for but does not hold, or a part without the texture coordinates that its map needs to lie on. How the maps look is for the Textured views tool to show.

![A chest whose cloth lacks its bump map and whose lid has no texture coordinates, both named in red, with its three materials listed below the pictures.](summary-materials.png)

## Catches invisible technical faults in seconds

Many file problems are nearly impossible to spot on a normal render, such as a single face folded flat onto its neighbor, a pinhole hidden behind a flipper, or two parts saved in slightly different grays. The summary catches them automatically, ringing surface faults on the clay and listing material problems in red.

## It also decides some validations

Some checks have only one right answer, such as whether a surface is closed. This tool decides those automatically, so nobody records them by hand: Closed surface, Plain clay, Skeleton holds the model and Levels get lighter.

## What a clean summary cannot promise

Each shape is inspected alone, because parts often go into each other on purpose. Part contacts shows where they do.

A clean summary of clay only confirms that the surface is closed, any saved shading normals fit the shape, and the clay uses one neutral, opaque, non-metallic color with one finish and no paint, texture, glow or mixed shades. It cannot tell you whether the clay looks like the reference, holds volume through the turn, keeps walls thick enough to read well, or fits neighboring parts cleanly. It also cannot tell a hard box shaded as if it were round from a soft post with four sides, because both are saved the same way. Look at the shading yourself.
