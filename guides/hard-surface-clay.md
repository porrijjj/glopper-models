# Hard surface: clay

Covers rigid, manufactured and mechanical assets—machines, weapons, props, vehicles, buildings and worn hardware—across References, Blockout and Refinement, where exact sizes, flat planes, crisp edges and clean clearances govern. Small props of wood, iron and leather and hinged props have been tried so far; weapons, vehicles and buildings follow these rules but have not been tried yet.

See [Bending: neutral pose and movement](bending-clay.md) for moving joints, and [Cloth: clay](cloth-clay.md) for straps and worn cloth.

## References

- Walk mechanical features—hinges, handles, wheels, mounts and clasps—and gather **Study** pictures for missing sides and how fittings join.
- On pictures with straight edges (boxes, buildings, furniture, machines), add `"directions"` along two or three directions in the marks file to find the camera angle before clay exists.
- Mark firm corners (such as a handle corner) and casing seams as inner lines.

**Check:** Confirm hinges, handles, mounts and hidden joins show clearly, and add `"directions"` wherever straight edges exist.

## Blockout

Build only the main rigid masses: body, moving parts, mounts, pivots and load-bearing clasps or loops. Hold exact sizes, flat planes and crisp edges:

- **Openings and hollows:** cut through-openings like handles all the way through and carve hollows like joint sockets, never surface marks. Check wall thickness and silhouette after each cut.
- **Glass and clear shells:** shape them hollow in opaque clay with real thickness; check inside with `--only` and `glopper tool cross-sections`.
- **Gaps and pivots:** keep gaps clear so clay never fuses, support loose parts, and leave room around pivots. Check turns with `glopper tool turned-part` over the requested range, or note the obvious one (such as a lid opening to see inside).

**Check:** Inspect exact sizes, flat planes, crisp edges and solid fit. Turn moving parts with `glopper tool turned-part` over the stated or noted range (and the maker's range if different); fail anything that jams or cuts a neighbor.

## Refinement

Sculpt close manufactured forms: rounded edges, surface seams, steps, grooves, screws and rivets. A background prop may need only rounded edges; say so and skip extra detail. Wood grain and scratches wait for Materials.

- **Even detail:** keep bevels, seams and screws uniform; matching edges hold one width everywhere, following size and use.
- **Crisp panel lines:** cut them with `glopper tool clay-from-shapes`, as brushed seams turn soft and heavy.
- **Hidden supports:** give hidden pins, posts and supports real holding thickness; a paper-thin one shows as a loose blade up close with no tool warning.

**Check:** Confirm bevels, seams and screws stay even, hidden pins have real thickness, and openings like pipes have lengthwise depth (`glopper tool cross-sections`). Judge plain forms by edges, joins and openings, never triangle count.
