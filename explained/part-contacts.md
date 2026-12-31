Think of holding a magnifying glass up to the tightest spot where two parts meet, then cutting that spot open so nothing hides inside. The spots most worth a look come first, so start with page one.

![Each pair shows the blue body and orange scarf up close and cut open, with red rings marking the narrowest gap or deepest overlap. The short tail touches nothing, so it comes first.](contacts-penguin.png)

## Reading each pair on the page

- **Two views per pair:** every contact shows the two parts isolated up close, then sliced straight down on a uniform square grid.
- **Colors and overlap:** the first named part is blue, the second is orange, and dark shading marks where clay overlaps.
- **Red rings:** circle the narrowest gap, deepest overlap or open end so your eye lands right on the tightest spot.
- **Every important page is drawn:** a short summary at the top shows how many pairs are close, which parts meet most, and which pages hold the rest. Spots worth a look come first, up to eight large pairs per page, and every page with those spots is drawn automatically.
- **The ordinary rest is listed:** the remaining pairs fit smaller, 24 to a page. By default they are not drawn, only listed, and the output says how many pages were not drawn and how to draw them. When more than eight remain, the printed list groups them by part (one line for each two parts, with how many there are, the smallest and largest gap or depth, and how many meet each shape), and a text file beside the picture (`contacts-pairs.txt`) lists every pair on its own line.
- **Speed and focus:** you can draw several pages in one run so the tool measures only once, or focus on specific parts to see only their pairs. A whole character, or a model with hundreds of shapes (such as hair), takes a few minutes—and up to a quarter of an hour to draw all pages of a model with hundreds of shapes in one run—so naming only the parts you need makes it quick. Re-running with the same output name after changing the model clears the old pages and pairs list so stale pages never mix with new ones; while the model stays the same, pages drawn a few at a time stay together.

![The turnaround sheet's per-part color view makes spots where the body pokes through the scarf stand out at a glance.](contacts-colors.png)

## What comes first

1. **Open ends that stop short:** a flat cut end (such as the root of a hair lock, the end of a strap, or the cut end of a scarf's tail) is usually buried inside another part, pressed flat against it, or hanging free. When one stops just short of another part with a gap you can see into, it appears first, and a red line at the top says how many were found.
2. **Parts touching nothing:** a floating part, like a short scarf tail sitting off the back, is named at the top and shown beside its nearest neighbor. "Not touching any other part" is right for what is meant to hang or turn free, and a fault where the reference or notes show contact, or where the part should rest on something. The summary also names shapes that are not near what the rest of their part meets (such as one lifted roof shingle); treat that as a hint to look, never a fault by itself, since it often names shapes that are right (such as a sole sitting on its boot and not on the leg). It stays quiet when more than a quarter of the shapes or more than eight are far away, or when one part's shapes are spread over several others.
3. **What is unlike the rest between every two parts:** closest to touching first. Contacts float near, touch, overlap or sit wholly inside; what only a few of them do comes first as a whole (such as one buried rivet of sixteen), and of what many do, the narrowest and widest gap and the shallowest and deepest overlap come first, along with any few that stand clearly apart, even in the middle. Any pair where one part comes out on the other side of another (such as a knee through cloth or a pin through a plate) comes first too; each pair is shown once where the two parts meet, and the printed text gives where it comes out.
4. **All other pairs between the same parts:** nothing is left out; the rest (such as the remaining locks of hair on one head) come after that, drawn small and many to a page with pairs of the same parts doing the same thing side by side so an odd one stands out, and the page says which pages hold them and how many float near, touch, overlap or sit wholly inside. To see one pair large, look at only those two parts.

## What changes when the model moves

A contact that is right at rest can break in a pose. Save each pose as a still model with the same part names, and give all of them to the tool at once. It compares each one with the model at rest and lists only what changed, each pair once, with the pose where it is worst:

1. **Hidden ends that show:** an end that sits inside other parts at rest and can be seen in a pose, like the top of a leg that comes out from under a coat.
2. **Parts that come out through others:** what lies under a part at rest is in front of it in a pose, like a shin that bulges through the front of a boot. How deep the two overlap can stay the same, so the depth alone would not show it.
3. **Lost contacts:** parts that touch or overlap at rest and stand apart in a pose, like a button that floats off a folded coat.
4. **Parts that vanish inside another:** like a button that sinks into the coat.
5. **Overlaps that are new or deeper:** elbows, knees and loose cloth do this on purpose, so these come last.

![A leg end that shows below a coat, a shin that comes out through a boot, a button that floats off the coat and one that sinks into it, each drawn and cut open at rest and in the pose.](contacts-poses.png)

Each one is drawn at rest and in its worst pose, from the same side and cut at the same place. Parts that move together are left out, and so is any change smaller than a thousandth of the model. The tool gives no verdict: a sleeve should slide into a coat, and a button should not.

For the first two, the pose must keep the same triangles. The order of its points does not matter, and if the triangles differ, the page says so. Small openings are closed with a flat lid for measuring, while an open sheet, like a cape with one layer, cannot be measured. A rounded end that comes out is not found, so look at each pose from low angles too.

## Good for hidden gaps and subtle collisions

Outside views easily hide a tiny floating gap behind a collar or two parts quietly sinking into each other. Part contacts finds hidden gaps and overlaps that no outside angle shows.

To inspect separate layers inside one part, such as two wraps of a scarf, run the tool on that part alone. Its shapes are then compared with each other, and shapes without names of their own get numbers, largest first.

## What part contacts cannot decide for you

- **Numbers only:** the tool reports distances and overlap depths, while the reviewer decides against the reference whether two parts should touch, overlap or leave air between them.
- **One spot per pair:** the tool shows only one spot for each pair: the deepest overlap if they overlap anywhere, or the narrowest gap if they do not. A collar pushed sideways can sink in on one side and float loose on the other, and only the sunken side appears.
- **Not every loose end is found:** seeing no open ends on page one does not mean all contacts are right. Clay that shows as a separate patch on the other side of cloth does come first, while clay that only bulges through (still joined at the side) counts as an ordinary overlap; a rounded tip that stops short, a wide flat end that leaves only a thin slit, or cloth standing off the body all around will not appear first. Inspect the clay from all sides, and use the turnaround sheet's per-part color view to spot clay poking through.
- **What the order and depth miss:** the order cannot spot a shape sitting in the wrong place (such as a misplaced rivet), so skim the rest too for any that sit wrong, or that float, sink or vanish inside while others like them do not. Even skimming contacts cannot spot a shape slid along a plain, even surface (such as a rivet four centimeters off its row, which looks the same as its neighbors because each picture shows only the two parts that meet) or small shifts among shapes that naturally differ (such as one of forty locks moved by a centimeter): inspect rows and small shifts on a turnaround sheet beside the reference, or read the printed places. In a thin plate, overlap depth stops at half the thickness, since it is measured to the nearest surface.
- **Broken parts stay unmeasured:** if a part has an open or broken surface, the page names it in red and skips measuring it until the surface is sealed.
