A photo album is only right when it holds the latest picture of everyone. The joined model is the same: every part in it must be the one that was approved last.

![Separate files for the body, scarf and scarf tail on the left come together into one joined penguin on the right.](join-penguin.png)

## What the tool checks

It takes each part's approved file and looks for every point in the joined model—in the same place, with light falling on it the same way. All parts may have shifted together by the same straight move (for instance, raising a whole figure so new boots stand on the ground); it passes then and says how far and which way everything moved. If a part moved differently from the rest, or anything was turned, scaled, reshaped, left out or shaded differently, it fails and names the part and the first spot.

A piece with no part file of its own at this stage—such as hair kept from Blockout—must move along with the rest. The tool checks whether it sits where an earlier approved part or whole placed it, shifted by the same amount; if it stayed behind, the check fails and names it. If no approved file holds that piece while the other parts shifted, the check also fails because it cannot tell whether the piece moved with them.

## What the reviewer judges

The tool only checks that the latest approved parts are inside the file; part names, order and colors do not matter, and neither does extra geometry while nothing moved. Whether neighboring parts touch, overlap or leave the right gap is judged by the reviewer under **Fits neighboring parts**.

## When it fails

Join the newest parts again and attach the new file. If someone edited the joined model directly, its parts are outdated: extract them from the joined file with `--only` in Join parts, and attach those.
