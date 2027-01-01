# Make or review Rigging

Rigging puts bones inside the approved model and decides how much each bone moves every point. It starts with the model from Materials, for a skeletal mesh only, and ends with **one GLB in the approved neutral pose** ("Neutral pose" in `making.md`) that holds the model, its skeleton and its weights, ready for whoever animates it. It never moves a point at rest. A joint that cannot bend well with good weights goes back to Game mesh.

Read `start.md` (`glopper guide models/start`) first. Rig the whole asset at once; its parts need no step of their own here. Any program and any way of working is fine, and so is a script.

## Plan before rigging

Keep a `rig-notes.md` beside the model for what these steps decide.

1. **Take over the joints and their ranges** from `mesh-notes.md`: what bends or turns, in which directions and how far, and every shape noted there that a plain bend could not give. They come from what the user wants the character or machine to do and from how its body is built. Refine them where a real bone shows more; a range the mesh was never made for goes back to Game mesh. Name what never moves.
2. **Choose the skeleton.** A project with a skeleton of its own uses that one, with its names, order and directions. Otherwise people get Unreal's names and order (`root`, `pelvis`, `spine_01`, `thigh_l`, `upperarm_r`), which other programs know too. Animals and machines get bones and names of their own, just as plain. There is always one root bone that carries all others.
3. **Use as many bones as move something you can see.** There is no right number: small creatures in shipped games have around 50, and heroes seen close have more, mostly in the face. Something small on screen needs few.

## Build

4. **Put every pivot where the real joint turns,** from the front and from the side, and a hinge exactly on its pin. A wrong pivot looks like bad weights and no weights can hide it.
5. **Give every point its bones.** Four bones for one point is the safe limit; use up to eight only for a close face in an engine that takes them.
   - Hard things such as armor, teeth and buckles follow exactly one bone.
   - Cloth that lies on skin copies the weights of the skin right beneath it, from that body part only, never from the other arm or leg.
   - Things that rest on each other move together. Hair cards follow the skin at their root.
   - Count the points no bone holds; there should be none, and the weights of each point add up to one.
6. **Add helper bones where one bone is not enough.** A forearm turned by a single bone wrings like a wet towel. One or two twist bones along it spread the turn. Upper arms and legs can need the same.
7. **Give loose things a chain:** a scarf, tail, long lock or skirt gets a short row of bones for the game to swing. Real cloth simulation is the game's own.
8. **Give the face what the user asked for:** bones for jaw, eyes and lids, and shapes stored in the file for the rest. Do not promise a talking face.
9. **Add attachment points:** a bone without weights wherever something is held, worn or ridden, such as a hand, back, saddle or hook, with a plain name.

## Pose it to its limits

10. **Cover the whole range,** not a walk or standing pose, which hide most faults. Pose each joint to the end of every direction, then several together as they really move (such as an arm reaching up while the back turns, or a hand closing around what it holds), hardest first. Put a real picture of the same movement beside each extreme pose in `glopper tool poses` (from Reference or found now, using `"picture"`, `"angle"`, and `"crop"` for a small figure in a wide photo) before judging it, and mend the pose if it does not read like the picture. A picture only needs the same joint at that end (two can serve a combined pose; the nearest real animal or person serves an invented creature). Pictures set no limits and are no list to copy.
11. **Look at the way there too.** A joint can be fine at both ends and jump or collapse halfway. `glopper tool poses --show limits` turns one joint step by step.
12. **Repair in this order:** the pivot, then the weights, then a helper bone. A shape that corrects one pose comes last, since the game has to switch it on. Then pose again.
13. **Find what no pose has shown yet.** Go through the ranges joint by joint and add poses for the gaps (`glopper tool poses --show coverage` maps them and suggests poses). Covering everything is no pass mark: every pose still has to look right. What never moves needs no pose.

Save every pose as a plain still model of its own, named for what it shows, so every tool and reviewer can look at it (`glopper tool poses --stills FOLDER`). Then `glopper tool part-contacts MODEL.glb --posed FOLDER --out contacts.png` lists where layers or parts come through others.

## Techniques

- **Organic:** shoulders and hips are the hardest and take several rounds. An animal needs a shoulder blade that slides, a back that bends in several places, and more than one bone in neck and tail.
- **Hard surface:** one bone for each rigid part, no soft weights. Turn it as far as the measured limits and watch the gaps.
- **Cloth:** look for skin coming through at elbows, knees, seat and shoulders. A long coat or skirt has to clear the legs at their widest step.
- **Cards:** short hair follows the head and nothing else. Give chains only to long locks.

## Where agents are weak today

Weights from a script hold up well for legs, necks, tails and machines. They tear where an arm or leg meets the body, so plan several rounds there. A talking face that keeps its likeness is out of reach. Tell the user what still falls short.

## Write the rig note

End `rig-notes.md` with what the file cannot carry, for whoever animates the model or brings it into a game:

- **Ranges:** how far each joint turns in each direction, and what never moves.
- **Helper bones:** which bone drives each one and how much, and when each correcting shape goes on.
- **Chains:** which ones swing, how stiff they are, and what they must not pass through.
- **Attachment points:** what each one is for.
- **More than four bones for a point,** if any.

## Before the review

Put the model back in its rest pose and inspect the exported file, never only the working file. Compare it with approved Materials in one frame: shape in clay (`glopper tool turnaround-sheet --earlier`) so nothing moved, and materials with `glopper tool textured-views --earlier`. Run `glopper validate NAME` to check rest shape and shading against the approved model, one root bone, broken weights and points without a bone, then check the remaining validations `glopper show` lists. Attach one GLB, plus `--supporting` for the posed models, `rig-notes.md` and the working file or script. Say in your note how each passed-on note was settled.

## Review Rigging

Keep the order and the way to write findings from `reviewing.md`. Then add:

1. **The rest pose beside the approved model** in one frame, in clay and with textures (`glopper tool textured-views --earlier`). Has anything moved or lost its material?
2. **The gaps first.** Hold the ranges against the user's request and the body: is one missing or too small? Then which directions and combinations does no posed model show? Pose those yourself (`glopper tool poses`).
3. **The posed models beside a real picture and the rest pose,** from several sides, plus below and behind. Hold each extreme pose beside a real picture of the same movement (from Reference or of your own choice) before judging it—look first where arms and legs meet the body, then at elbows, knees, wrists and clothes over skin. Does it read like the real movement and keep its thickness?
4. **At least two poses the maker did not show,** one with everything moving at once.
5. **Hard parts and what rests on something:** turned to the end of their range, do they stay whole, on their pivot and in place?
6. **Skeleton and note:** plain names, pivots, attachment points, chains, and whether the note tells what the file cannot (`glopper validate NAME` already checked rest shape, one root bone, weights and loose points).
7. **Every passed-on note by name:** settled, half settled or still there.

Fail when a fault shows anywhere inside the ranges, or when an extreme pose does not read like the real movement beside its picture. Never fail a rig for its number of bones, for a pose beyond its ranges, or because the body type or exact pose differs from the picture. Say whether pivot, weights or a missing helper bone causes the fault, or name the stage it goes back to.
