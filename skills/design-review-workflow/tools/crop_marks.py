"""Schematic crops for question and review cards: cut a region of a plotted schematic PDF to PNG and mark the spot.

Usage:
  python crop_marks.py SCHEMATIC.pdf PAGE X0 Y0 X1 Y1 OUT.png [--mark X0,Y0,X1,Y1[,red|green|blue]] ... [--dpi 200] [--where OUT_where.png]

- PAGE counts from 1 as in the PDF. Coordinates are sheet millimetres, as KiCad shows them (origin top left);
  kicad-cli plots sheets at 1:1, so a sheet mm is 72 / 25.4 PDF points.
- Marks are outlines, 0.5 mm wide and drawn 1 mm outside the given box, so they never cover a reference or value.
  Colours: red = the schematic now, green = proposed change, blue = datasheet / reference.
- --where also writes the whole page, scaled down, with the crop area outlined: where on the sheet the crop is.
Needs pymupdf (pip install pymupdf).
"""
import argparse
import pymupdf

MM = 72 / 25.4
COLOURS = {"red": (0.85, 0.1, 0.1), "green": (0.1, 0.6, 0.2), "blue": (0.1, 0.3, 0.9)}


def rect(x0, y0, x1, y1, pad=0.0):
    return pymupdf.Rect((x0 - pad) * MM, (y0 - pad) * MM, (x1 + pad) * MM, (y1 + pad) * MM)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf"); ap.add_argument("page", type=int)
    ap.add_argument("box", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("out")
    ap.add_argument("--mark", action="append", default=[], help="X0,Y0,X1,Y1[,colour] in sheet mm")
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--where", help="also write the whole page with the crop area outlined")
    a = ap.parse_args()
    doc = pymupdf.open(a.pdf)
    page = doc[a.page - 1]
    for m in a.mark:
        v = m.split(",")
        colour = COLOURS[v[4]] if len(v) > 4 else COLOURS["red"]
        page.draw_rect(rect(*map(float, v[:4]), pad=1.0), color=colour, width=0.5 * MM)
    clip = rect(*a.box) & page.rect
    page.get_pixmap(dpi=a.dpi, clip=clip).save(a.out)
    if a.where:
        page.draw_rect(clip, color=COLOURS["red"], width=1.2 * MM)
        page.get_pixmap(dpi=40).save(a.where)
    print(a.out)


if __name__ == "__main__":
    main()
