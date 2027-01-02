# 3D models

3D game assets go through stages with independent reviews and visual evidence.

**Current coverage:** **Reference**, **Blockout**, **Refinement**, **Game mesh**, **Materials**, **Rigging** and the optional **LODs**. Models does not make animations; tell the user if asked for one.

## Work on a stage

`glopper guide essentials/making` and `glopper guide essentials/reviewing` cover files, statuses, results and reviews; this guide adds only what 3D models require. In these guides, **approved** means a reviewer set the step to Done.

- **Create the asset once:** run `glopper add asset "Name" --asset-type TYPE --folder FOLDER --requested-by NAME --description "..."` (`glopper choices asset-type`). Open the description with the user's request in their own words, with no real names or other personal details. Then note what the asset is for and how close the camera comes in play and cutscenes (ask the user if unknown).
- **Reuse finished work (never copy folders):** `glopper fork NAME STAGE FOLDER --requested-by NAME` starts a new asset using NAME's stages before STAGE and making the rest. `glopper plan NAME STAGE --uses OTHER/STAGE` reuses another asset's stage (`--uses none` stops it).
- **Keep later wishes and corrections in the description,** in the user's own words. Because `glopper set NAME --description "..."` replaces the whole text, repeat everything that stays. Reviewers do not see comments at first, and a new wish leaves Done steps Done, so work out which steps it touches and reopen them to In progress.
- **Set Reference set, Body and tags:** pass them on `glopper add asset` or `glopper set NAME`. Pick one **Reference set** with `--models/reference-set CHOICE` and one **Body** with `--models/body CHOICE`, both required before Blockout can be Done (`glopper choices models/reference-set`, `glopper choices models/body`). Add optional **tags** with `--tags TAG` for techniques and features (`glopper choices tags`), plus `multi-part` once you split parts ([Models in parts: clay](parts-clay.md)). Because `--tags` replaces the whole tag list, repeat every tag you want to keep (`--tags organic --tags cloth --tags multi-part`). Tags pick rules and suggested tools; they are suggestions, never bans.
- **Check steps and tools:** `glopper show NAME` lists open steps, validations, tools and previous completed steps (`--stage reference` lists reference pictures). Run `glopper validation ID`, `glopper tools ID` or `glopper tool ID --help` for details. Tools are optional and any 3D program works; stage rules, required validations and independent review are mandatory.
- **Inspect the exported file, never only the working file.** Attach your first rough export or Reference pictures, then each better revision (`--part PART` for a single part; without `--part` for the whole asset). A new model replaces the old one (only Reference and LODs hold several main files at once). Add supporting files with `--supporting`, and remove outdated files with `glopper detach`. Say in your note how each passed-on note was settled.
- **"Changed" in `glopper show`:** whenever a Done step or something it depends on (references, a part, or an inner part) changes, that step shows as Changed and needs every required result again, even if its own files did not change. The maker goes first when the step's own files changed—and on the whole asset after a part changes ([Models in parts: clay](parts-clay.md) or [Models in parts: Game mesh and Materials](parts-later.md)); otherwise the reviewer goes first.
- **Validate before asking for a review:** run `glopper validate NAME` first (`--part PART` for a single part) so tools decide automatic validations, which nobody can record by hand. Record the rest yourself, naming the file, pictures and views you checked; use `open` only when no picture settles a check, never for a visible miss.

## Review a stage

Never review files you made, gathered, edited or helped shape. Run `glopper show NAME --stage STAGE` (what others wrote since the last review stays hidden until `--all`), **read the user's request first,** and inspect the files before running `--all`. Matching references while missing the request fails; state in one plain sentence what was asked and what is there. Check every passed-on note by name (settled, half settled or still there). [References](references.md) says what wins when sources disagree; stage guides give look order and fault lines.

**After a revision,** inspect everything that changed first, in both files and notes, including places that may have lost something; checking only requested fixes misses new faults. Then go through every earlier finding: gone, half fixed or still there. Re-check untouched areas only where a change meets them.
