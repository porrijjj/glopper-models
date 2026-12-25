# glop-models

An extension of [glop](https://github.com/porrijjj/glop) for making and changing 3D game assets.

**Early work, no release yet.** Reference, Blockout and Refinement have guides, validations and tools, including tools to shape, brush and crease plain clay. Reference and Blockout have been tried on several assets; later stages (Game mesh through LODs) have no guides or tools yet.

## Install

In your project's folder, run:

~~~sh
glop init
glop install https://github.com/porrijjj/glop-models
~~~

Leave out `glop init` when the folder is a glop project already. `glop install` also gets everything the tools need. Then run `glop guide models` for an agent, or `glop open` to see the project's page.

## What's inside

- `extension.json` lists the asset types, tags, stages, validations and tools.
- `guides/` holds five guides: `start.md` (`glop guide models`) and one each for references, Blockout, Refinement and reviewing.
- `explained/` holds a short page with pictures for each validation and tool: what it shows and what to look for.
- `tools/` holds the tools. Run them with `glop tool ID`.

## License

[MIT](LICENSE)
