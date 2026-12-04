"""Find wire segments that lie on the same line and overlap (a hidden short / pin shift waiting to happen).

KiCad connects wires only at their ends, so two overlapping collinear segments of different nets can look fine in
ERC and the netlist. As soon as KiCad cleans the sheet (save, drag, "cleanup wires") it merges them into one wire,
and the nets join or move to the next pin. Run this on every sheet you edit by script.

Usage: python collinear_check.py <sheet.kicad_sch> [...]   (exit code 1 when something is found)
"""
import re
import sys


def segments(text):
    out = []
    for m in re.finditer(r'\(wire\s*\(pts\s*\(xy ([\d.\-]+) ([\d.\-]+)\) \(xy ([\d.\-]+) ([\d.\-]+)\)', text):
        x1, y1, x2, y2 = (round(float(v), 2) for v in m.groups())
        out.append((x1, y1, x2, y2))
    return out


def overlaps(segs):
    found = []
    vert = {}
    hor = {}
    for s in segs:
        x1, y1, x2, y2 = s
        if x1 == x2:
            vert.setdefault(x1, []).append((min(y1, y2), max(y1, y2), s))
        elif y1 == y2:
            hor.setdefault(y1, []).append((min(x1, x2), max(x1, x2), s))
    for groups in (vert, hor):
        for line, spans in groups.items():
            spans.sort()
            for i, (a0, a1, sa) in enumerate(spans):
                for b0, b1, sb in spans[i + 1:]:
                    if b0 >= a1:
                        break
                    found.append((sa, sb))          # spans share more than an end point
    return found


if __name__ == '__main__':
    bad = 0
    for path in sys.argv[1:]:
        for sa, sb in overlaps(segments(open(path, encoding='utf-8').read())):
            bad += 1
            print('%s: overlapping wires %s and %s' % (path, sa, sb))
    print('collinear overlaps:', bad)
    sys.exit(1 if bad else 0)
