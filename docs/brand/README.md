# Brand images

`logo.svg` and `mark.svg` are Dockhand's own logo and ship, copied unchanged from [Finsys/dockhand](https://github.com/Finsys/dockhand) (`static/logo.svg` and `static/dockhand-mark.svg`). The Dockhand name and logo are trademarks of Finsys and aren't covered by this repository's licence.

Home Assistant reads only PNGs from an integration's `brand/` folder, so `scripts/brand.py` renders `custom_components/dockhand/brand/` from these files: the icons from the ship alone, the logos from the full logo. When Dockhand changes its logo, copy the new files here and run `python3 scripts/brand.py` (needs `rsvg-convert` and Pillow).
