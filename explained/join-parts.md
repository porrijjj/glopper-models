Think of placing finished toy parts together in one box without reshaping a single curve or shifting one against another. Every part keeps its own place and name.

![Separate files for the body, scarf and scarf tail on the left come together into one joined penguin on the right.](join-penguin.png)

## What stays intact

- **Named after each file:** every part takes its file's name, so the joined model still knows its parts apart in part contacts, per-part turnaround colors and the file summary.
- **Nothing moves by itself:** the tool never scales or reshapes clay or moves one part against another, so every part must already sit in its right place before joining.
- **Nothing is silently dropped:** credits and notes in each file are kept, and if a file holds something the tool cannot carry over, such as an animation or a skeleton, it stops with a clear message.

## What can change for the whole

- **Onto the ground:** with `--ground`, everything lifts or lowers as one until the lowest point sits at height 0, and the tool reports how far. Leave it out for anything that does not stand, such as a head alone or a flying bird. Without `--ground`, the tool simply notes if a joined model sits slightly off the ground.
- **One clay:** if every part is plain clay but they do not match, all take the clay most parts share, and the tool names which parts changed. Colors, textures, differently named materials, and black beside white stay as they are.

## Taking parts out again

It works in reverse too. Pass one file and name the parts you want with `--only` to save just those as their own file—like lifting one toy out of the box. For example, a person is fitted as a whole, while the head is reviewed alone. The source file stays untouched, the saved part keeps its position, name and shading, and marks from the whole person keep working on it.

## Is the joined file still the newest?

When a part changes later, the joined file does not update on its own. This tool also compares the joined file with the latest approved parts and decides **Holds the newest parts** automatically.

## What joining does not tell you

Joining only packs separate parts into one file. It does not inspect whether neighboring parts touch, overlap or leave the right gap; part contacts and the reviewer handle that.
