# glopper-models

An extension of [Glopper](https://github.com/porrijjj/glopper) for making and changing 3D game assets.

**Not finished game models yet.** It covers **Reference**, **Blockout**, **Refinement**, **Game mesh**, **Materials** and **Rigging**, from gathering pictures to a light game mesh with textures and a skeleton, with [guides](guides/start.md), validations and tools (including tools to shape, brush and crease plain clay). The first three stages have been tried on several assets; Game mesh, Materials and Rigging have not been tried yet. **LODs** is a planned stage with no guide or tools yet. Making the animations themselves is not part of it.

It works without any other 3D program or paid service. The tools are suggestions, and an agent may make a model with any program.

## Install

First install [Glopper](https://github.com/porrijjj/glopper) (its README says how). Then, in your project's folder, run:

~~~sh
glopper init
glopper install https://github.com/porrijjj/glopper-models
~~~

Leave out `glopper init` when the folder is a Glopper project already. `glopper install` installs the newest version and gets everything the tools need: about 60 MB on Windows, or about 85 MB if Python 3.12 to 3.14 is not installed yet. Glopper shows updates in Settings. Run `glopper guide models` for an agent, or `glopper open` to see the project's page.

Only tried on Windows so far. The tools should install on Linux and Macs, though nobody has tried them there yet. Macs with Apple chips need macOS 14 or newer, or installation stops. Estimating a depth map does not work on Macs with an Intel processor.

## Extend it

To add a guide of your own (such as house rules) beside Models, see `glopper guide extending`. Propose fixes or missing tools to this repo; a project with needs of its own uses its own copy.

## License

[MIT](LICENSE)
