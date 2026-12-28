A rigged model is a puppet. Hanging still, every puppet looks fine. This tool pulls the strings: it bends the model into poses, shows where the skin suffers, and keeps a map of what has been pulled so far.

It needs a small file next to the model. In it, the maker writes how far each joint can go and which poses to make. A pose is written in plain words, such as "upper arm 90 degrees up, forearm 15 to the front". A joint that points at an angle has its own four ways to go, and each word means the nearest one, in the limits and in the poses.

## The poses

Every pose is drawn from the front and the back, all at one scale. Beside it come close-ups of the places that suffer most, with a blue ring where each one is:

- **Stretched:** the skin is pulled long, like a sleeve when you raise your arm.
- **Thin:** the body gets flat, like a garden hose when you fold it.
- **Passes through itself:** one side of a fold went into the other.

A ring only means "look here". An armpit always stretches, and the inside of an elbow always folds. Whether it looks right is up to the reviewer, and so is everything without a ring.

![A lizard with a lantern at rest, with its arms up and in a crouch, with close-ups of the armpits and the hips.](poses-sheet.png)

Some mistakes can't be seen at all until something moves. Here a patch of skin on the hip hangs on the wrong arm. At rest nobody would notice. Raise the arm, and the patch goes with it.

![The same lizard raises one arm, and a patch of its hip is pulled out along with it.](poses-wrong-joint.png)

A photo or drawing can stand beside a pose, to see whether it reads like the real movement. It is an extra. A pose without one is just as good.

## All the way to the limit

One joint alone, bent step by step as far as it goes, then twisted both ways. The pale shape is the model at rest. Where it lies on top of the bent one, the surface sank in or moved away. That shows an elbow losing its point, or a wrist getting thin like a candy wrapper.

![A forearm bent to the front in four steps and twisted both ways, with the pale rest pose.](poses-limits.png)

## The map

Ten poses can still all bend an arm to the front and never to the back. The map shows that.

Think of a joystick. Let go, and it stands in the middle: that is the rest pose. Push it to the left, and the arm goes left. Push it farther, and the arm goes farther. Each round map shows everywhere one joystick can go.

- **The colored shape** is how far this joint can go. An elbow only bends one way, so its shape is a thin line.
- **Black dots** are the poses, with their numbers. A thin black line is a clip, with all its moments.
- **Blue** has been shown. **Orange** has not.
- **Striped gray** is where the body itself is in the way. The maker names these places, and they don't count as missing.
- **The bar below** is the twist, like turning a key.

![Maps for the waist, an upper arm, a forearm and a thigh, and four suggested poses below.](poses-coverage.png)

The tool also suggests poses that go where nothing has been. They bend many joints at once, because trouble often hides where two bends meet. On the map they are letters, and what they would add is green. They look odd, like a puppet that fell down the stairs, and that is fine: they are there to put the skin through its paces.

The map says what was looked at. It doesn't say that it looks good, and a map without any orange is no prize.

## Poses as plain models

Every pose can be saved as a plain model that stands still, with its textures. All the other tools can open it, so a bent knee can be sliced, measured or drawn with its textures like any other model.

To find a knee that comes out through its trousers, give the model and its saved poses to Part contacts.

## What it misses

- It moves the skin exactly as the file says. Extra features a game adds while it runs, such as muscles, cloth or a foot that finds the ground, are not there.
- A fold that belongs there gets a ring like one that doesn't.
- The map shows each joint by itself, with its twist apart. Two joints together only come up in the suggestions.
- A suggested pose can push a hand through the head. Name the places a body can't reach, or leave that pose out.
- Left and right each need their own limits in the file.
