# GenPic

GenPic makes SVG pictures from shapes, structures and colours chosen at
random. You steer the chance with a control panel, no programming needed.

![The control panel with nine variants](docs/panel.png)

## Try it in the browser

[![Start GenPic](https://img.shields.io/badge/start-GenPic-1976d2)](https://mybinder.org/v2/gh/djw4u/GenPic-01/main?urlpath=voila%2Frender%2Fgenpic-app.ipynb)

Nothing to install, no account. The free service [mybinder.org](https://mybinder.org)
starts GenPic for you; this takes a minute or more. Download your pictures before
you close the page: nothing is kept there.

To see the code as well, [start the notebooks](https://mybinder.org/v2/gh/djw4u/GenPic-01/main?urlpath=lab%2Ftree%2Fgenerate-SVG-01.ipynb) instead.

## Start on your computer

You need [git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/). uv gets everything else.

```sh
git clone https://github.com/djw4u/GenPic-01.git
cd GenPic-01
uv run jupyter lab generate-SVG-01.ipynb
```

The notebook opens in your browser. Click into its first code cell and press
**Shift + Enter**. For the page without code use
`uv run voila genpic-app.ipynb`.

## What you can do

- choose from eight structures (grid, spiral, honeycomb, sunflower, …) and
  eight shapes, and change them with sliders
- look at nine variants at once and go on with the best one
- keep what you like, such as the colours, while the rest changes
- use one of 776 colour palettes or collect your own
- save as SVG or PNG, and open a saved SVG again to go on with it

| Read on | |
|---|---|
| [MANUAL-generate-SVG-01.md](MANUAL-generate-SVG-01.md) | the control panel |
| [MANUAL.md](MANUAL.md) | all settings, and how to use GenPic in Python |
| [ROADMAP.md](ROADMAP.md), [specs/](specs/) | ideas and how it is built |

## License

[MIT](LICENSE). The pictures you make are yours: enter your name in the tab
*Save & open*. It starts with the name of the author of GenPic.
