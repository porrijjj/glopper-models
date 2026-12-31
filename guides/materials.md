# Make or review Materials

Materials gives the approved Game mesh its color, fine detail and shine. It starts with the bare mesh, the clay copy and the bake list in `mesh-notes.md`, and ends with **one GLB that holds the mesh and its maps**. It may cut the mesh along edges it already has, but never moves a point. When the reference needs another edge, other cards or more shape, the mesh goes back to Game mesh.

Read `start.md` (`glopper guide models/start`) first. Any program and any way of working is fine, and so is painting with a script.

## Plan before painting

Keep a `material-notes.md` beside the model for what these steps decide and for the engine note at the end.

1. **List every surface in the reference.** Write down what it is, its color without the picture's own light, how rough it is, whether it is metal, and what is worn or dirty and where. Add how close the camera comes and any size limit for the maps. If the project says nothing else, plan for a camera behind the hero and a close dialogue shot now and then.
2. **Choose the look:** realistic, painted, or flat with lines (this decides which maps exist). First look at how a shipped game with that look and camera handled similar surfaces ("See how real games build it" in `references.md`). A plain color on every part is a finished material when the look asks for no more; note that.
3. **Say whether anything is baked.** If the bake list names anything, tag the asset `baked` (`glopper set NAME --tags TAG`, repeating every tag it already has) so the step requires that result. If the list is empty, leave the tag off; a plain-color model with nothing to bake can skip to step 7.

## Lay out and bake

4. **Cut where nobody looks:** inner arms, under hair, behind straps, along sharp edges. Every cut costs points, so make few. Leave a gap around every island that still holds when the map is drawn at an eighth of its size.
5. **Choose one sharpness for everything and give more only to what is seen close.** Some studios pick one number for a whole game, such as 512 texture pixels per meter, and go above it for faces and hero parts. Avoid sudden jumps between neighbors.
6. **Look at a checkerboard before you bake or paint.** A layout changed later means doing both again. Then bake part by part with matching names, so a strap does not land on the body behind it. Look at the bare bumps on gray beside the clay copy, in light from the left and from the right:
   - **Missed spots:** whole straps and rivets can vanish with no error. Go through the bake list by name.
   - **Bumps pushed in:** they can look right in one light and wrong in the other.

`glopper tool textured-views MODEL.glb --show layout` draws the checkerboard with stretch and sharpness as colors; `--show bumps --earlier CLAY.glb` draws bare bumps beside the clay copy. Neither needs any paint.

## Paint in the order real games use

7. **The material first.** Give every surface what it is made of, all over, before any detail. Use the same recipe wherever the same material returns.
8. **Then wear.** Rub edges and corners, and put dirt and dust in hollows and toward the ground, where use and weather would leave them. Wear that covers everything evenly looks fake.
9. **Then the marks only this asset has:** scars, letters, patches, spots. Place patterns by where they are on the body, not by where they lie in the map, so they run on across seams.
10. **Let roughness do its part.** Vary it within each surface for a reason, such as touch, wear or damp. The same roughness everywhere looks like plastic.
11. **Keep the light out of the color.** No cast shadows, no highlights, and no side that is brighter because a lamp stood there. Soft shade in hollows is fine, and some games add it on purpose. Photos, scans and generated pictures bring their own light: take it out, and look for sides that do not match.
12. **Look at each map alone, then at the whole in moving light,** and at the closest and usual distances (`glopper tool textured-views` with `--show maps`, `--show lights` and `--distance`, or `--pixels` for a known pixel height). A nearly empty map hides behind a good picture. At the usual distance the parts should still be easy to tell apart.

## Techniques

- **Skin:** redder on lips, nose, ears, and around the eyes, a little yellow where bone lies close, a little blue where it is thin. Shinier on the tip of the nose and the lips. Add a map for where light shines through when the engine can use one.
- **Eyes:** the iris lies deep behind a clear, very smooth outer layer. The lids need soft shade on the eyeball and a thin wet line along their edge, or the eyes seem to float. Separate layers have to come from Game mesh. A cast can share one set of eye maps.
- **Cloth:** a small weave repeated evenly, separate from the folds. Velvet and silk need help from the engine.
- **Metal:** a surface is metal or it is not. Values between belong only where rust, dust or paint meet it. Its look comes from roughness and what it mirrors, so look at it with something to mirror.
- **Wood:** the grain follows how it was cut and shows as rings on its ends.
- **Hard surface:** cut along sharp edges. Parts of a set can share strips of trims and edges. Many copies in one scene share one material.
- **Hair cards:** draw the final strand picture first, replacing the rough one the cards were fitted with in Game mesh: strands of several widths with gaps between them, darker at the root. Keep the clumps where the rough one had them, then lay it on the cards. Cut-out edges are cheap and sort well; keep see-through ones for loose hairs, lashes and brows. Draw strands thicker than looks right up close, since thin ones vanish when small, and inspect them on light and on dark (`--show edges`). Paint the skin under the hair roots dark, or it shows through the cards.
- **Coats:** paint short fur on the smooth body. Stripes and spots follow the body, not the map.
- **Painted:** give each part its own brightness, lighter toward the face than toward the feet. Painted shade is wanted; light from one side is not, since the asset turns.
- **Flat with lines:** usually no bumps. Lines stay sharp when they run straight along the map; stretching an island for that is on purpose. Say in `material-notes.md` how the engine should shade it.
- **Multi-part:** use one recipe, one sharpness and consistent wear across all parts, and inspect every join. Attach and ask for a review of each part on its own (`glopper set-part NAME PART --stages STAGE`, repeating every stage it already has), then the whole.

## Where agents are weak today

So far a small tool of wood, iron and leather came out well from scripts alone. **Realistic faces and eyes have not been shown to work yet, and curly hair holds up from the game camera but not yet in a close dialogue shot.** Say so before you promise one, plan more rounds beside close references, and tell the user what still falls short. A scan, a finished material or a person's help is often the better way.

## Write the engine note

Put a few lines at the end of `material-notes.md` for whoever brings the model into a game:

- **Bumps:** a GLB stores them with green pointing up, as Godot and Unity expect. Unreal expects green down, which `Flip Green Channel` in the texture sets right.
- **Cut-out hair and leaves:** turn on `Preserve Coverage` in Unity, `Preserve Alpha Test Coverage` in Godot, or alpha coverage in Unreal's texture settings, or they get thin far away.
- **What the file cannot carry the way a game needs it:** skin that light shines through, eyes, hair shading, real strands, fine detail repeated over a larger map, and flat shading with lines. Name the parts that need an engine material and which map feeds it.
- **Edge types:** which surfaces are cut out, see-through or two-sided, and why.

## Before the review

Look at the exported file, never only at the working file. Compare it with the approved Game mesh in one frame (`glopper tool turnaround-sheet --earlier`): shape and triangle count must stay the same. `glopper tool file-summary --stage surface` flags missing maps or texture coordinates. Go through the validations `glopper show` lists. Attach one GLB with its maps inside as PNG or JPEG and one material per surface type, plus `--supporting` for the separate map images, `material-notes.md` and the working files or scripts. Say in your note how each passed-on note was settled.

## Review Materials

Keep the order and the way to write findings from `reviewing.md`. `glopper tool textured-views` draws what steps 1 to 7 look at; it names what it leaves out, casts no shadows, and only shows, so the verdict stays yours. Then add:

1. **Beside the reference at the usual distance** first, then the closest (`textured-views --distance`, with `--around` for a close shot, or `--pixels` for a known pixel height). Do color, pattern and surface match without the picture's light?
2. **In moving light,** from the left, the right, behind and below. Does each surface act like what it is? What looks like plastic, and which shadow stays when the light moves?
3. **Each map alone.** Light in the color, an empty map and a roughness that never changes show only here.
4. **The checkerboard:** stretch, jumps in size, mirrored letters. Ask of each whether the notes name it.
5. **The bare bumps beside the clay copy** in light from both sides, through the bake list by name. If bumps were baked from the clay and the tag `baked` is missing, no bake validation is asked for—have the maker set `baked` before you set Done.
6. **The seams and joins** up close, then from far away, where colors can bleed across.
7. **Hair and other cut-out edges:** from the front and behind, on light and on dark, and small.
8. **The shape beside the approved Game mesh.** Any moved point sends the asset back.
9. **What a generated picture got wrong,** if one was used: light painted in, sides that do not match.
10. **The engine note and every passed-on note by name:** settled, half settled or still there.

Fail when a fault shows in play or a close shot. Never fail a model for its map sizes alone, or for stretch or mirroring that is there on purpose and does not show. When the shape is wrong and not its surface, say so and name the stage it goes back to.
