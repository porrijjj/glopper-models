Games do not draw hairs one by one. Instead they layer narrow strips painted with strands, called cards, over the hair's shape. This tool builds those cards from a head and closed hair clay you already have, leaving both untouched.

![A woman's head from front and back with smooth hair clay, then plain clay cards along the flow with one drawn forelock, then the finished textured cards.](hair-cards-steps.png)

## From plain clay to layered cards

- **The clay sets only the shape and hairline:** it tells the tool the overall outline, thickness and where hair begins on the skin. Sculpted clumps are not needed.
- **Set the flow:** say where loose hair starts (a crown point or a parting) or where tied hair gathers into a tie, trace every stretch of hairline that hair grows away from (not only the front; anywhere without a hairline line is treated as where hair ends), and add guide lines where hair turns another way. Straight hair gets longer, flatter cards; wavy hair follows the wave size you give (on tied hair, the tail gets the full wave and the head hair a gentler one). Cards near the hairline are narrower and vary in length, with staggered, pointed starts and ends.
- **Draw the locks that define the style:** a forelock, big curls, or a ponytail with a band come from lines you draw on your pictures or around the head. Each drawn lock rests on the hair even when drawn in a flat view (unless marked free to stand off), sinks up to 12 mm into the hair at its root by itself, and becomes a round bundle of cards with stray hairs around it; changing one lock changes only the cards near it, while a new seed rearranges everything. Loose cards take a lock's tint only when they run beside it for more than 40% of their length. When a lock lifts slightly off the hair and returns, dark backing cards fill small gaps behind it (up to about 8 mm); wider gaps stay open. Tied hair also grows fine short hairs along the hairline.
- **Inner cover, auto-fill and matte texture:** a dark inner layer sits inside the hair (open at the hairline) so gaps do not show empty space, a row of short dark cards runs where loose hair ends, and the tool fills bare spots itself (leaving bald spots, shaved sides and partings bare). One strand texture covers every card, darkened where other hair shadows it. Cards in the saved file are matte; hair shine comes from the hair material in your game engine.

![The same head from front and back with short straight hair with a parting, short wavy hair with two drawn forehead locks, and hair tied into a ponytail with a band.](hair-cards-kinds.png)

You can also save a plain-clay copy without color or texture for Game mesh, and a sheet comparing the cards beside your reference pictures. While tuning drawn locks, you can run a quick look instead: it draws a rough picture of only the drawn locks on the dark inner layer in about half a minute (or all hair if none is drawn), from chosen angles or a close-up area. It saves no model and checks no holes, so run the full tool once the locks sit right.

## What it tells you

The tool stops without saving if the hair clay is too thin (under about 1.1 mm in most places on a grown head) or hangs free as long loose hair (more than about 6 cm from the skin).

Otherwise, even when a warning appears, the file is saved. Because the tool fills bare spots itself, warnings list only what is left; small gaps right beside an ear can still stay open without a warning, so look around the ears. Look-through and bare-skin warnings list up to six spots with their place, size and viewing angle; curl and card warnings give a count, one place, and the curl name (marking mirrored copies); extra closed pieces give only a count:

- **Cards fold over themselves:** a drawn curl bends tighter than its width. Widen the bend or make that curl narrower.
- **You can look through the hair:** open space shows behind closed clay or under a lifted curl (checked over small gaps that get dark backing). Lay a lifted curl closer or draw another curl behind it; otherwise (for loose hair) draw a curl over the spot.
- **Bare skin shows through the hair:** scalp shows past the dark inner layer more than 4 mm from where loose hair ends on the skin (not the clay's outer edge, such as a fringe over the forehead), or more than 12 mm from an ear or the edge of tied hair. Skin behind the tips of a flat cut, such as the neck under a bob, is ignored only up to about 1.5 cm above where the hair ends on the skin; higher up it is reported. Sizes are for a grown head and scale with head size. For loose hair, draw a curl over the spot.
- **Cards over an ear or bare skin:** a drawn curl crosses an ear or face when it was not marked free. Move the curl away, or mark it free if it should hang there.
- **Drawn curls / cards laid by the tool start in the open:** a root sits outside both the skin and the hair. Start a drawn curl deeper inside the hair; for cards laid by the tool itself, smooth the hair clay there.
- **Extra closed pieces:** if the hair clay has more than one closed piece, only the largest gets cards. Join the pieces first if the rest should be covered too.

## When to use another way

Straight, short and tied hair come out best (bobs, thick short hair and hair down to the nape work). Long loose hair hanging more than about 6 cm from the skin is refused (use a tied style with a ponytail instead), and hair lying solidly from the neck down to the shoulders runs but its tips come out messy. Small tight curls still look rough up close, and the tool cannot spot curls on its own; prominent loose curls must be drawn one by one. It has been tried on a mane too, makes no fur or plaits, and has not been tried on buns. You can always place hair cards by hand in any 3D app instead.
