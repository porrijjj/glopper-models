# 3D models

3D game assets go through stages with independent reviews and visual evidence.

**Current coverage:** Only the **Reference**, **Blockout** and **Refinement** stages are covered so far. Later stages (Game mesh through LODs) do not have guides or tools yet; tell the user and stop if asked to run them.

## Pick your guide

Read only the guide for your current task:

- **Gathering, matching or reviewing references:** [references.md](references.md)
- **Making a Blockout or changing an existing model:** [making.md](making.md)
- **Making a Refinement after Blockout approval:** [refining.md](refining.md)
- **Reviewing a Blockout or Refinement handoff:** [reviewing.md](reviewing.md)

## Work on a stage

- **Create the asset once:** run `glop add asset "Name" --asset-type TYPE --folder FOLDER --description "..."` (`glop choices asset-type` says which type to choose). Write in the description what the asset is for and how close the camera comes in play and in cutscenes (ask the user if unknown).
- **Set tags:** use `--reference-set TAG` for the required **Reference set** tag, and `--tags TAG` for optional technique tags and `multi-part`, on `glop add asset` or later with `glop set NAME`. `glop choices reference-set` and `glop choices tags` say when to choose which. Because `--tags` replaces every tag outside **Reference set**, repeat `--tags` for every tag you want to keep each time (for example, `glop set NAME --tags organic --tags cloth --tags multi-part`). Tags pick the matching rules and suggested tools (suggestions, never bans).
- **Say which step you mean:** on `glop hand-in`, always pass `--stage STAGE`, and pass `--part PART` whenever handing in a single part (without `--part`, the files count as the whole asset).
- **Find tools:** `glop show NAME` lists those that fit the asset. Tools are optional aids. The stage rules, required validations and an independent review are mandatory.

## Review a stage

Inspect the handed-in files before you read notes or earlier reviews: start with `glop show NAME --stage STAGE --fresh` (and `--part PART` for a part), and run it without `--fresh` only after your own look. Your guide says in which order to look and what counts as a fault.
