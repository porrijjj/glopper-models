A puppet on strings only works when every string is tied on, and tied in the right place. Bones do the same for a game character.

![With the pivot in the shoulder the flipper rises from the body, and with the pivot too far out it hangs down and kinks.](skeleton-good-and-wrong-pivot.png)

## What to look at

File summary already checks the rest shape, shading, root bone and weights under **Skeleton holds the model**. Here the reviewer checks what a tool cannot judge:

- **The turning points:** each bone turns around the spot where the real joint is, seen from the front and from the side.
- **The materials:** they look just as they did before the bones went in.
- **Hard things:** a buckle follows only one bone, so it does not bend like rubber.
- **Names:** they say what each bone is.
- **Extras:** loose things like a scarf have a chain of bones, and there is a place to hold or wear whatever the user asked for.
- **The note:** the file cannot say how far a joint may turn, what swings, or which bone turns a helper bone along. The note does.

## What can fool you

A wrong turning point looks like bad weights. Look at the bone first, or you repair the skin again and again and it never gets right.
