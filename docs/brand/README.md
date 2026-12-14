# Brand images

`logo.svg` and `mark.svg` are Dockhand's own logo and ship, copied unchanged from [Finsys/dockhand](https://github.com/Finsys/dockhand) (`static/logo.svg` and `static/dockhand-mark.svg`). The Dockhand name and logo are trademarks of Finsys and aren't covered by this repository's licence.

Home Assistant reads only PNGs from an integration's `brand/` folder, so `scripts/brand.py` renders `custom_components/dockhand/brand/` from these files: the icons from the ship alone, the logos from the full logo. When Dockhand changes its logo, copy the new files here and run `python3 scripts/brand.py` (needs `rsvg-convert` and Pillow).

`icon.svg` redraws the ship in one color with fewer, bolder shapes, so it still reads at the 18 to 24 pixels Home Assistant shows icons at. `python3 scripts/icon.py` traces it onto Material Design's 24 by 24 grid (`icon-24.svg`) and into the icon set the integration loads on every page, `dockhand:logo` (`custom_components/dockhand/static/dockhand-icons.js`, registered by `frontend.py`); it needs `rsvg-convert`, Pillow, numpy and potracer. Both carry the same trademark as the logo.
