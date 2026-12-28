A game mesh has few triangles, so shading has to help it look round. Every edge is either smooth, where light runs across it as if it were curved, or sharp, where the light breaks. This tool sets that for each edge and saves a new file. It never moves a point.

![The same chest three times: smooth all over with smeared light, with crisp edges set by angle, and with one front corner made smooth by hand.](edges-chest.png)

## Three ways to pick edges

- **By angle:** every edge where the surface turns more than the angle you give becomes sharp, and all others become smooth. The lid above turns only a little from one strip to the next, so it stays round, while its rim is crisp.
- **By box:** every edge inside a box you name becomes smooth or sharp.
- **By line:** the edges along a line you name become smooth or sharp. Two places are enough for a straight edge, and a few places around a rim make a loop.

A line wins over a box, and both win over the angle, so one run can set everything.

## Edges somebody chose stay as they are

If the file already says which edges are smooth or sharp, the angle leaves that part alone and the tool names it. Most 3D programs save this with every export, even when nobody picked anything, so you often have to ask for a fresh choice. Lines and boxes change only the edges you name, and leave the rest untouched.

## Looks the same everywhere

The result is saved as directions on every point (called normals), the way games read shading. Nothing is left for a viewer to work out. Where textures sit and everything else saved on the points stay as they were. Where an edge is sharp, its points are saved once for each side, so sharp edges cost a few more points but no triangles.

The tool says for each part how many edges became sharp or smooth and how many there are now.

## What it cannot do

- **Choose for you:** an angle knows nothing about the design. Look at the new file in light from both sides.
- **Stop in the middle of a smooth surface:** a sharp line fades out where it ends. A single sharp edge in the middle of a smooth surface shows nothing, and the tool says so.
- **Round an outline:** only more triangles can do that.
- **Close gaps:** points that lie a hair apart are an open edge, so this tool cannot smooth across them. File summary shows those.
