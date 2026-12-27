# glopper-models

An extension of [Glopper](https://github.com/porrijjj/glopper) for making and changing 3D game assets.

**Early work, no release yet.** Reference, Blockout and Refinement have guides, validations and tools, including tools to shape, brush and crease plain clay. Reference and Blockout have been tried on several assets; later stages (Game mesh through LODs) have no guides or tools yet.

## Install

First install [Glopper](https://github.com/porrijjj/glopper) (its README says how). Then, in your project's folder, run:

~~~sh
glopper init
glopper install https://github.com/porrijjj/glopper-models/archive/refs/heads/main.zip
~~~

Leave out `glopper init` when the folder is a Glopper project already. Until there is a release, install from the ZIP address above (the bare repo address is refused); `glopper install` also gets everything the tools need. To update once `main` moves on, run that `glopper install` command again with `--replace` at the end (without `--replace` it is refused). Then run `glopper guide models` for an agent, or `glopper open` to see the project's page.

## Extend it

To add a guide of your own (such as house rules), put a short `extension.json` and the guide file in a folder and run `glopper install ../house`; it works beside Models (`glopper guide extending` explains the rest). A mistake or a missing tool is best proposed to this repo; a project with needs of its own uses its own copy.

## What's inside

- `extension.json` lists the asset types, tags, stages, validations and tools.
- `guides/` holds the guides, starting at [start.md](guides/start.md) (`glopper guide models`).
- `explained/` holds a short page with pictures for each validation and tool.
- `tools/` holds the tools, run with `glopper tool ID`.

## License

[MIT](LICENSE)
