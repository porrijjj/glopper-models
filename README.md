# glop-models

An extension of [glop](https://github.com/porrijjj/glop) for making and changing 3D game assets.

**Early work, no release yet.** Reference, Blockout and Refinement have guides, validations and tools, including tools to shape, brush and crease plain clay. Reference and Blockout have been tried on several assets; later stages (Game mesh through LODs) have no guides or tools yet.

## Install

Type this in the folder of your project:

~~~sh
glop init
glop install https://github.com/porrijjj/glop-models
~~~

Leave out `glop init` when the folder is a glop project already. The second command also gets everything the tools need. There is no release yet.

## What's inside

- `extension.json` lists the asset types, tags, stages, validations and tools.
- `guides/` holds five short guides: `start.md` is where the agent starts, `references.md` for gathering and reviewing references, `making.md` for making a Blockout, `refining.md` for making a Refinement and `reviewing.md` for reviewing Blockout or Refinement.
- `explained/` holds a short page with pictures for each validation and tool: what it shows and what to look for.
- `tools/` holds the tools. Run them with `glop tool ID`.

## License

[MIT](LICENSE)
