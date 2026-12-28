A puppet on strings only works when every string is tied on, and tied in the right place. Bones do the same for a game character.

![With the pivot in the shoulder the flipper rises from the body, and with the pivot too far out it hangs down and kinks.](skeleton-good-and-wrong-pivot.png)

## It starts from standing still

The file holds the character at rest, looking exactly like the model that was approved before. Putting bones in changes nothing you can see until something moves.

## What to look at

- **The turning points:** each bone turns around the spot where the real joint is, seen from the front and from the side.
- **Every point has a bone:** a point no bone holds stays where it is while the rest walks away. Hard things like a buckle follow only one bone, so they do not bend like rubber.
- **Names and order:** one root bone carries all the others, and the names say what each one is.
- **Extras:** loose things like a scarf have a chain of bones, and there is a place to hold or wear whatever the user asked for.
- **The note:** the file cannot say how far a joint may turn, what swings, or which bone turns a helper bone along. The note does.

![The penguin leans over and its scarf comes along, but where the scarf's ends have no bone they stay behind and pull it crooked.](skeleton-left-behind.png)

## What can fool you

At rest, a forgotten point looks perfect. Move the root bone and then every big bone once, and look for anything left behind.

A wrong turning point looks like bad weights. Look at the bone first, or you repair the skin again and again and it never gets right.
