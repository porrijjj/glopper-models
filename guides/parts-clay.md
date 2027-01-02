# Models in parts: clay

Covers splitting any asset—a clothed character, a machine or a building—into parts, ordering inner-before-outer work, joining parts and reviewing them beside the whole across References, Blockout and Refinement.

## Setup and References

- Set `--tags multi-part` so neighbor fit is validated (repeat existing tags).
- Split whatever moves or comes off separately, plus high-round parts (like a head, detailed facade or moving assembly) so Done parts stay untouched.
- Keep only whole-asset notes in `notes.md`, with passing remarks in comments. To add pictures for one part later without marking unrelated parts Changed, give it a Reference stage and notes file, then run `glopper plan NAME blockout --part PART --after reference` so its Blockout still lists whole-asset pictures.

## Blockout

Register each part with `glopper add-part NAME PART blockout refine` (add `--inside OTHER` for an inner part approved first, or `blockout` only for hair, a mane or tufts becoming cards; see [Hair and fur: clay](hair-clay.md)). Each part's Refinement waits for whole Blockout automatically.

- Put riding details (cuff, handle) in their moving part, let one part own each visible surface, and hide cut ends under another part.
- Keep one source and export file per part, reusing names across round folders (`blockout-1/`, `blockout-2/`); `glopper tool join-parts --only` extracts parts from a joined file.
- Attach and validate parts with `--part PART` (`glopper validate NAME --part PART`). Once all parts are Done, join in `glopper show` order with `glopper tool join-parts` (add `--ground` to stand on height 0; omit otherwise), attach without `--part`, and run `glopper validate NAME`. After any part changes, the maker goes first on the whole: join, attach and ask for review.

**Check:** Check contacts with `glopper tool part-contacts` (`--only` for shapes inside one part; `--page 6-12` to skim ordinary pairs) and inspect all parts together with `glopper tool turnaround-sheet --colors` so no inner-part color shows through.

## Refinement

Refinement waits until whole Blockout is Done. If the approved whole shifted as one, extract every part with `glopper tool join-parts --only`. Reopening one part's Blockout puts every Refinement on the asset at Waiting until that part and whole Blockout are Done again; Done Refinements then show Changed and need review again.

**Check:** Even when a part fails, inspect the whole so fixes happen in one round; review the whole once every part is Done. Check `newest-parts` first (if failing, set whole to Needs changes with a note like `Join the new lid`). To reopen a Done part, set the whole to Needs changes first, then reopen that part to In progress with the fault and `--assignee`—the reverse order is refused. Note any old note on a Done part that no longer counts, and flag when a fix requires changing a Done neighbor.
