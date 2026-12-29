Putting strings on a puppet must not change the puppet. Once the bones go in, the model must stand just as it was approved, with no piece left behind.

![The penguin leans over and its scarf comes along, but where the scarf's ends have no bone they stay behind and pull it crooked.](skeleton-left-behind.png)

## What the tool checks

- **Nothing moved:** at rest, every point sits where the approved model had it, with light falling on it the same way.
- **Nothing is left behind:** every point follows a bone. At rest, an unattached point looks fine and only breaks when the model moves.
- **Weights add up:** each bone pulls a point by a share, and those shares add up to one whole.
- **One root:** a single root bone carries all the others.

## What the reviewer judges

The tool only checks the rest shape, shading, root bone and weights. Whether pivots sit where real joints turn, materials still match, hard parts follow one bone, names and notes are clear, and the body bends well is judged by the reviewer under **Skeleton is ready** and **Bends and moves**.
