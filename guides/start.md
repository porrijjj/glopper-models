# 3D models

3D game assets go through stages with independent reviews and visual evidence.

**Current coverage:** **Reference**, **Blockout**, **Refinement**, **Game mesh**, **Materials**, **Rigging** and the optional **LODs**. Models does not make animations; tell the user if asked for one.

## Pick your guide

Read only the guide for your current task:

- **Gathering, matching or reviewing references:** [references.md](references.md)
- **Making a Blockout or changing an existing model:** [making.md](making.md)
- **Making a Refinement after Blockout approval:** [refining.md](refining.md)
- **Making or reviewing a Game mesh after Refinement approval:** [game-mesh.md](game-mesh.md)
- **Making or reviewing Materials after Game mesh approval:** [materials.md](materials.md)
- **Making or reviewing Rigging after Materials approval:** [rigging.md](rigging.md)
- **Making or reviewing LODs, lighter copies for far away:** [lods.md](lods.md)
- **Reviewing a Blockout or Refinement handoff:** [reviewing.md](reviewing.md)

## Work on a stage

- **Create the asset once:** `glopper add asset "Name" --asset-type TYPE --folder FOLDER --description "..."` (`glopper choices asset-type`). The description opens with the user's request in their own words, with no real names or other personal details. Then add what the asset is for and how close the camera comes in play and cutscenes (ask the user if unknown).
- **Add later wishes and corrections to the description too,** in the user's words (`glopper set NAME --description "..."` replaces the whole text, so repeat what stays). Reviewers do not see comments at first. A new wish leaves approved steps approved, so work out which ones it touches and hand those in again.
- **Choose Reference set, Body and tags:** set them on `glopper add asset` or `glopper set NAME`. Pick one **Reference set** (`--models/reference-set CHOICE`) and one **Body** (`--models/body CHOICE`), both required before Blockout approval (`glopper choices models/reference-set`, `glopper choices models/body`). Add optional **tags** with `--tags TAG` for techniques and features, plus `multi-part` once you add a part so neighbor fit is validated (`glopper choices tags`). `--tags` replaces every tag, so repeat every tag to keep (`--tags organic --tags cloth --tags multi-part`). They pick rules and suggested tools (suggestions, never bans).
- **Inspect and use tools:** `glopper show NAME` lists open steps, required validations, fitting tools and previous completed steps; `glopper show NAME --stage reference` lists all reference pictures (add `--fresh` while reviewing). Run `glopper validation ID`, `glopper tools ID` or `glopper tool ID --help` for details. Tools are optional aids; stage rules, required validations and independent review are mandatory.
- **Live files and hand-in:** while you work, put one file with `glopper live` (the newest export of the part, or of the whole; for Reference, your local image files) so it shows on the page. On `glopper hand-in`, always pass `--stage STAGE`, and `--part PART` for a single part (without `--part`, files count as the whole asset). List all files of the step every time, since they replace the earlier ones.
- **"Changed" in `glopper show`:** one of the step's own files, or something it depends on (the references, a part of the whole, or a part inside it), changed after approval. The step needs approval again, later steps wait, and every required result must be recorded again even when the step's files stay the same (old results stay under "Before this change").
  - **The maker goes first** when the step says "Hand in the current files first", and always on the whole asset after a part changes: join the parts and hand in the whole again, even though Glopper does not ask.
  - **Otherwise a reviewer goes first:** inspect what changed and whether the step still fits.
- **Record your own results after handing in:** read the new revision in `glopper show`, record a `glopper result` for each required validation, and leave the verdict to an independent reviewer. Use `open` only if no picture settles it, never for a visible miss. A result counts for the exact files it was recorded on, whoever recorded it, until the step shows "Changed". Say how you confirmed it so others can weigh it without repeating the work: which file, pictures and views, and what you saw or measured, shown with `--evidence`.

## Review a stage

Never review files you made, gathered, edited or helped shape. Start with `glopper show NAME --stage STAGE --fresh` (add `--part PART` for a part), which hides maker notes, results, comments and earlier reviews; run it without `--fresh` only after your own look. **Read the user's request at the top of the description before anything else.** Work that matches its references but misses the request fails; say in one plain sentence what was asked and what is there. `references.md` says what wins when things disagree. Read earlier reviews with `glopper find --tab NAME/activity --kind review`. Weigh how each recorded result was done and whether it holds; run a validation yourself only where you doubt the result or none is recorded. Save what you find with `glopper result` and your verdict with `glopper review` for the revision you looked at (`glopper help result`, `glopper help review`). Your guide gives the look order and fault line.

**After a revision,** look first at everything that changed, in the files and notes, including places that lost something; looking only at the fixes misses new faults. Then go through every earlier finding: gone, half fixed or still there. Look at the rest again only where a change touches it.
