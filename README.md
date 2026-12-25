# glop-models

An extension of [glop](https://github.com/porrijjj/glop) for making and changing 3D game assets.

**Early work, no release yet.** Reference, Blockout and Refinement have guides, validations and tools, including tools to shape, brush and crease plain clay. Reference and Blockout have been tried on several assets; later stages (Game mesh through LODs) have no guides or tools yet.

## Install

First install [glop](https://github.com/porrijjj/glop) (its README says how). Then, in your project's folder, run:

~~~sh
glop init
glop install https://github.com/porrijjj/glop-models
~~~

Leave out `glop init` when the folder is a glop project already. `glop install` also gets everything the tools need. Then run `glop guide models` for an agent, or `glop open` to see the project's page.

## Extend it

To add a guide of your own (such as house rules), put a short `extension.json` and the guide file in a folder and run `glop install ../house`; it works beside Models (`glop guide extending` explains the rest). A mistake or a missing tool is best proposed to this repo; a project with needs of its own uses its own copy.

## What's inside

- `extension.json` lists the asset types, tags, stages, validations and tools.
- `guides/` holds the guides, starting at [start.md](guides/start.md) (`glop guide models`).
- `explained/` holds a short page with pictures for each validation and tool.
- `tools/` holds the tools, run with `glop tool ID`.

## License

[MIT](LICENSE)
