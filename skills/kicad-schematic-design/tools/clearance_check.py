"""Clearance check for a KiCad 10 schematic project. Must report 0 in every column before a page is called done.

Columns per page:
  text_overlap   two texts on top of each other (span boxes overlap > 25 % of the smaller)
  text_on_wire   a text box crosses a wire (wire = KiCad default green in the plot)
  box_edge       a text or wire closer than EDGE mm to a group-box border, or crossing it
  wire_cross     a wire that crosses a group-box border (connect groups with labels instead)
  collinear      wires of different nets drawn on the same line with overlapping spans (sheet file check)

Usage: python clearance_check.py <root .kicad_sch> [--pdf out.pdf] [--list] [--edge 1.0]
Needs kicad-cli (KiCad 10) and pymupdf. Group boxes are the dashed default-blue rectangles (see conventions.md).
"""
import os, re, subprocess, sys, tempfile
import pymupdf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collinear_check import segments, overlaps as collinear_pairs

MM = 72 / 25.4
KICAD = os.environ.get('KICAD_CLI') or os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'KiCad', '10.0', 'bin', 'kicad-cli.exe')
WIRE = (0.0, 0.59, 0.0)
BOX = (0.0, 0.0, 0.76)


def near(c, ref, tol=0.04):
    return c and len(c) >= 3 and all(abs(a - b) <= tol for a, b in zip(c, ref))


def spans(page):
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for sp in l['spans']:
                if sp['text'].strip():
                    out.append((pymupdf.Rect(sp['bbox']), sp['text'].strip()))
    return out


def page_items(page):
    wires, boxes = [], []
    for d in page.get_drawings():
        col = d.get('color')
        if near(col, WIRE):
            wires += [(it[1], it[2]) for it in d['items'] if it[0] == 'l']
        elif near(col, BOX) and d.get('dashes') not in (None, '[] 0') and any(it[0] == 're' for it in d['items']):
            for it in d['items']:
                if it[0] == 're' and it[1].width > 20 * MM and it[1].height > 15 * MM:
                    boxes.append(pymupdf.Rect(it[1]))
    return wires, boxes


def seg_hits_rect(p, q, r):
    """does segment pq intersect rect r (axis-aligned wires only, which is all KiCad draws)"""
    lo = pymupdf.Rect(min(p.x, q.x), min(p.y, q.y), max(p.x, q.x) + 1e-3, max(p.y, q.y) + 1e-3)
    return not (lo & r).is_empty


def check_page(page, edge_mm):
    sp = spans(page)
    wires, boxes = page_items(page)
    res = {'text_overlap': [], 'text_on_wire': [], 'box_edge': [], 'wire_cross': []}
    for i in range(len(sp)):
        a, ta = sp[i]
        for b, tb in sp[i + 1:]:
            r = a & b
            if r.is_empty:
                continue
            if ta == tb and r.get_area() / max(a.get_area(), b.get_area(), 1e-6) > 0.6:
                continue
            if r.get_area() / (min(a.get_area(), b.get_area()) or 1) > 0.25:
                res['text_overlap'].append((ta, tb, a))
    shrink = 0.25 * MM
    for r, t in sp:
        core = pymupdf.Rect(r.x0 + shrink, r.y0 + shrink, r.x1 - shrink, r.y1 - shrink)
        if core.is_empty:
            continue
        if any(seg_hits_rect(p, q, core) for p, q in wires):
            res['text_on_wire'].append((t, r))
    e = edge_mm * MM
    for bx in boxes:
        inner = pymupdf.Rect(bx.x0 + e, bx.y0 + e, bx.x1 - e, bx.y1 - e)
        for r, t in sp:
            if not (r & bx).is_empty and not (r.x0 >= inner.x0 and r.x1 <= inner.x1 and r.y0 >= inner.y0 and r.y1 <= inner.y1):
                # text touches the margin band or crosses the border
                res['box_edge'].append((t, r))
        for p, q in wires:
            inside_p, inside_q = bx.contains(p), bx.contains(q)
            if inside_p != inside_q:
                res['wire_cross'].append(((round(p.x / MM, 2), round(p.y / MM, 2)), (round(q.x / MM, 2), round(q.y / MM, 2))))
            elif inside_p and not (inner.contains(p) and inner.contains(q)):
                res['box_edge'].append(('wire', pymupdf.Rect(p, q)))
    return res


def sheet_files(root):
    d = os.path.dirname(os.path.abspath(root))
    names = re.findall(r'\(property "Sheetfile" "([^"]+)"', open(root, encoding='utf-8').read())
    return [os.path.join(d, n) for n in names]


def page_names(root):
    """PDF page index -> sheet name, from the page numbers in the root sheet (the PDF is in page order)."""
    s = open(root, encoding='utf-8').read()
    out = {0: 'root'}
    for m in re.finditer(r'\(property "Sheetfile" "([^"]+)\.kicad_sch".*?\(page "(\d+)"\)', s, re.S):
        out[int(m.group(2)) - 1] = m.group(1)
    return out


def main():
    args = sys.argv[1:]
    root = args[0]
    lst = '--list' in args
    edge = float(args[args.index('--edge') + 1]) if '--edge' in args else 1.0
    pdf = args[args.index('--pdf') + 1] if '--pdf' in args else os.path.join(tempfile.gettempdir(), 'clearance_check.pdf')
    subprocess.run([KICAD, 'sch', 'export', 'pdf', '-o', pdf, root], capture_output=True, timeout=300, check=True)
    doc = pymupdf.open(pdf)
    sheets = {os.path.splitext(os.path.basename(f))[0]: f for f in sheet_files(root)}
    total = {}
    print('%-40s %6s %6s %6s %6s %6s' % ('page', 'ovlp', 'onwire', 'edge', 'xbox', 'colin'))
    names = page_names(root)
    for n, page in enumerate(doc):
        title = names.get(n, 'page%d' % n)
        r = check_page(page, edge)
        col = len(collinear_pairs(segments(open(sheets[title], encoding='utf-8').read()))) if title in sheets else 0
        row = [len(r['text_overlap']), len(r['text_on_wire']), len(r['box_edge']), len(r['wire_cross']), col]
        for k, v in zip(('ovlp', 'onwire', 'edge', 'xbox', 'colin'), row):
            total[k] = total.get(k, 0) + v
        print('%-40s %6d %6d %6d %6d %6d' % ((title,) + tuple(row)))
        if lst:
            for k, items in r.items():
                for it in items:
                    print('    %s: %s' % (k, it[:2] if isinstance(it, tuple) else it))
    print('%-40s %6d %6d %6d %6d %6d' % ('TOTAL', total.get('ovlp', 0), total.get('onwire', 0), total.get('edge', 0), total.get('xbox', 0), total.get('colin', 0)))
    sys.exit(1 if any(total.values()) else 0)


if __name__ == '__main__':
    main()
