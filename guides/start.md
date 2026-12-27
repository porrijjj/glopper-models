# 3D models

3D game assets go through stages with independent reviews and visual evidence.

**Current coverage:** Only **Reference**, **Blockout** and **Refinement** are covered so far. Later stages (Game mesh through LODs) have no guides or tools yet; tell the user and stop if asked to run them.

## Pick your guide

Read only the guide for your current task:

- **Gathering, matching or reviewing references:** [references.md](references.md)
- **Making a Blockout or changing an existing model:** [making.md](making.md)
- **Making a Refinement after Blockout approval:** [refining.md](refining.md)
- **Reviewing a Blockout or Refinement handoff:** [reviewing.md](reviewing.md)

## Work on a stage

- **Create the asset once:** `glopper add asset "Name" --asset-type TYPE --folder FOLDER --description "..."` (`glopper choices asset-type`). Put in the description what the asset is for and how close the camera comes in play and cutscenes (ask the user if unknown).
- **Set tags:** pass `--reference-set TAG` (required before Blockout approval) and optional `--tags TAG` (techniques and `multi-part`) on `glopper add asset` or `glopper set NAME` (`glopper choices reference-set`, `glopper choices tags`). `--tags` replaces every tag outside **Reference set**, so repeat it for every tag to keep (such as `--tags organic --tags cloth --tags multi-part`). Tags pick rules and suggested tools (suggestions, never bans).
- **Inspect and use tools:** `glopper show NAME` lists open steps, required validations, fitting tools and approved steps before; `glopper show NAME --stage reference` lists all reference pictures (add `--fresh` while reviewing). Run `glopper validation ID`, `glopper tools ID` or `glopper tool ID --help` for details. Tools are optional aids; stage rules, required validations and independent review are mandatory.
- **Live files and hand-in:** while you work, put one file with `glopper live` (the newest export of the part, or of the whole; for Reference, your local image files) so it shows on the page. On `glopper hand-in`, always pass `--stage STAGE`, and `--part PART` for a single part (without `--part`, files count as the whole asset).

## Review a stage

Never review files you made, edited or helped shape. Start with `glopper show NAME --stage STAGE --fresh` (add `--part PART` for a part), which hides maker notes, results, comments and earlier reviews; run it without `--fresh` only after your own look. Read earlier reviews with `glopper find --tab NAME/activity --kind review`, then save findings with `glopper result` and your verdict with `glopper review` for the revision you looked at (`glopper help result`, `glopper help review`). Your guide gives the look order and fault line.
