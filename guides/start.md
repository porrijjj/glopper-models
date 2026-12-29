# 3D models

3D game assets go through stages with independent reviews and visual evidence.

**Current coverage:** **Reference**, **Blockout**, **Refinement**, **Game mesh**, **Materials**, **Rigging** and the optional **LODs**. Models does not make animations; tell the user if asked for one.

## Work on a stage

`glopper guide making` and `glopper guide reviewing` cover files, statuses, results and reviews; this guide adds only what 3D models require. In these guides, **approved** means a reviewer set the step to Done.

- **Create the asset once:** run `glopper add asset "Name" --asset-type TYPE --folder FOLDER --description "..."` (`glopper choices asset-type`). Open the description with the user's request in their own words, with no real names or other personal details. Then note what the asset is for and how close the camera comes in play and cutscenes (ask the user if unknown).
- **Keep later wishes and corrections in the description,** in the user's own words. Because `glopper set NAME --description "..."` replaces the whole text, repeat everything that stays. Reviewers do not see comments at first, and a new wish leaves Done steps Done, so work out which steps it touches and reopen them to In progress.
- **Set Reference set, Body and tags:** pass them on `glopper add asset` or `glopper set NAME`. Pick one **Reference set** (`--models/reference-set CHOICE`) and one **Body** (`--models/body CHOICE`), both required before Blockout can be Done (`glopper choices models/reference-set`, `glopper choices models/body`). Add optional **tags** with `--tags TAG` for techniques and features, plus `multi-part` once you add parts so neighbor fit is validated (`glopper choices tags`). Because `--tags` replaces the whole tag list, repeat every tag you want to keep (`--tags organic --tags cloth --tags multi-part`). Tags pick rules and suggested tools; they are suggestions, never bans.
- **Check steps and tools:** `glopper show NAME` lists open steps, required validations, fitting tools and previous completed steps; `glopper show NAME --stage reference` lists all reference pictures (add `--fresh` while reviewing). Run `glopper validation ID`, `glopper tools ID` or `glopper tool ID --help` for details. Tools are optional aids, and any 3D program is fine; stage rules, required validations and independent review are mandatory.
- **Attach early and replace cleanly:** attach your first rough export (or first Reference pictures), then each better revision. Pass `--part PART` for a single part; without `--part`, files belong to the whole asset. A new model replaces the old one (only Reference and LODs hold several main files at once). Add supporting files with `--supporting` (repeated for each file), and remove outdated pictures or supporting files with `glopper detach`.
- **"Changed" in `glopper show`:** whenever a Done step or something it depends on (references, a part of the whole, or an inner part) changes, that step shows as Changed and needs every required result again, even if its own files did not change.
  - **The maker goes first** when the step's own files changed, and always on the whole asset after a part changes: join the parts, attach the new whole and ask for its review, even though Glopper assigns the reviewer.
  - **Otherwise the reviewer goes first:** inspect what changed and set Done or Needs changes.
- **Validate before asking for a review:** run `glopper validate NAME` first (`--part PART` for a single part) so the tools decide the automatic validations, which nobody can record by hand. Record the rest yourself, naming the file, pictures and views you checked; use `open` only when no picture settles a check, never for a visible miss.

## Review a stage

Never review files you made, gathered, edited or helped shape. Start with `glopper show NAME --stage STAGE --fresh` (which hides maker notes and comments while keeping the user's request visible), and **read the user's request at the top of the description before anything else.** Work that matches its references but misses the request fails; state in one plain sentence what was asked and what is there. `references.md` says what wins when sources disagree, and each stage's guide gives the look order and fault line.

**After a revision,** inspect everything that changed first, in both files and notes, including places that may have lost something; checking only the requested fixes misses new faults. Then go through every earlier finding: gone, half fixed or still there. Re-check untouched areas only where a change meets them.
