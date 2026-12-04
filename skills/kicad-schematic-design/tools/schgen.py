"""Small KiCad 10 schematic generator for carrier-board pages (family style, kicad-schematic-design).

A page script builds a Sheet: place symbols from stock / family libraries, wire them, add labels, power
symbols, group boxes and notes, then write() the .kicad_sch. write() adds junctions at every T, runs an
overlap check on bodies and texts, and prints the result. Pin positions come from the library symbols, so
wires end exactly on pins.
"""
import math, os, re, uuid

G = 1.27
KICAD = os.environ.get("KICAD10_SYMBOL_DIR", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0", "share", "kicad", "symbols"))
LIBS = {  # global import library (conventions) and the family library the verified symbols come from
    "family-import": os.path.join(os.environ.get("KICAD_3RD_PARTY", os.path.expanduser("~/KiCad")), "family-import", "family-import.kicad_sym"),
    "Family": os.environ.get("FAMILY_LIB", os.path.expanduser("~/KiCad/family/Family.kicad_sym"))}
FILL, STROKE = (255, 229, 191), (255, 229, 191)   # validated power-board group colours
FILL2 = (255, 255, 194)
U = lambda: str(uuid.uuid4())
snap = lambda v: round(v / G) * G


# ---------------------------------------------------------------- s-expressions
def parse(text):
    tok = re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()"]+', text)
    stack, cur = [], []
    for t in tok:
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t)
    return cur[0]

def dump(e):
    return "(" + " ".join(dump(x) if isinstance(x, list) else x for x in e) + ")" if isinstance(e, list) else e

q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'  # KiCad needs \n escaped
uq = lambda s: s[1:-1].replace('\\"', '"').replace("\\\\", "\\") if s.startswith('"') else s
find = lambda e, key: next((x for x in e if isinstance(x, list) and x and x[0] == key), None)


class Library:
    _cache = {}

    @classmethod
    def symbol(cls, nick, name):
        path = LIBS.get(nick, f"{KICAD}/{nick}.kicad_sym")
        if path not in cls._cache:
            cls._cache[path] = {uq(s[1]): s for s in parse(open(path, encoding="utf-8").read()) if isinstance(s, list) and s[0] == "symbol"}
        syms = cls._cache[path]
        s = syms[name]
        ext = find(s, "extends")
        if ext:  # flatten: parent body, child properties
            parent = cls.symbol(nick, uq(ext[1]))
            pname = uq(parent[1])
            body = [x for x in parent if not (isinstance(x, list) and x[0] == "property")]
            props = {uq(p[1]): p for p in parent if isinstance(p, list) and p[0] == "property"}
            props.update({uq(p[1]): p for p in s if isinstance(p, list) and p[0] == "property"})
            s = [body[0], q(name)] + [x for x in body[2:3]] + list(props.values()) + body[3:]
            s = [[x[0], q(uq(x[1]).replace(pname, name, 1))] + x[2:] if isinstance(x, list) and x[0] == "symbol" else x for x in s]
        return s


    @classmethod
    def import_family(cls, name, sym):
        path = LIBS["family-import"]
        text = open(path, encoding="utf-8").read()
        if f'(symbol "{name}"' in text: return
        i = text.rstrip().rfind(")")
        open(path, "w", encoding="utf-8", newline="\n").write(text[:i] + "\t" + dump(sym) + "\n)\n")
        cls._cache.pop(path, None)


class Part:
    """A placed symbol: pin positions, body box and field placement."""
    def __init__(self, sheet, nick, name, ref, value, x, y, rot=0, unit=1, fields=None, spec=None, hide_value=False, text_side=None,
                 through=False, mirror=False):
        self.through = through  # flow-through part (ESD array): the line is meant to run across the body
        self.mirror = mirror    # mirrored left-right (KiCad 'mirror y'): pins of a right-facing connector face left
        self.sym = Library.symbol(nick, name)
        if nick == "Family":  # family symbols live in the one global import library (conventions)
            Library.import_family(name, self.sym)
            nick = "family-import"
        self.lib_id, self.ref, self.unit, self.x, self.y, self.rot = f"{nick}:{name}", ref, unit, x, y, rot
        self.pins, self.box, self.pin_name = {}, [1e9, 1e9, -1e9, -1e9], {}
        c, s_ = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
        mx = -1 if mirror else 1
        tf = lambda px, py: (x + mx * (px * c - py * s_), y - (px * s_ + py * c))
        allpins = []
        for sub in self.sym:
            if not (isinstance(sub, list) and sub[0] == "symbol"): continue
            m = re.search(r"_(\d+)_(\d+)$", uq(sub[1]))
            if not m or int(m.group(1)) not in (0, unit): continue
            for g in sub:
                if not isinstance(g, list): continue
                if g[0] == "pin":
                    at = find(g, "at"); ln = float(find(g, "length")[1])
                    px, py, pa = float(at[1]), float(at[2]), float(at[3])
                    num = uq(find(g, "number")[1]); nm = uq(find(g, "name")[1])
                    self.pins[num] = tf(px, py)
                    self.pin_name[num] = nm
                    self.pins.setdefault(nm, tf(px, py))
                    allpins.append(num)
                    ex, ey = px + ln * round(math.cos(math.radians(pa))), py + ln * round(math.sin(math.radians(pa)))
                    for a, b in ((px, py), (ex, ey)): self._grow(*tf(a, b))
                elif g[0] in ("rectangle", "polyline", "circle", "arc"):
                    for sub2 in g:
                        if isinstance(sub2, list) and sub2[0] in ("start", "end", "xy", "center", "mid"):
                            self._grow(*tf(float(sub2[1]), float(sub2[2])))
                        if isinstance(sub2, list) and sub2[0] == "pts":
                            for p in sub2[1:]: self._grow(*tf(float(p[1]), float(p[2])))
                    if g[0] == "circle":
                        cx, cy = (float(v) for v in find(g, "center")[1:3]); r = float(find(g, "radius")[1])
                        for a, b in ((cx - r, cy - r), (cx + r, cy + r)): self._grow(*tf(a, b))
        self.pin_numbers = allpins
        self.power = any(isinstance(x, list) and x[0] == "power" for x in self.sym)
        self.fields = dict(fields or {})
        self.value, self.spec, self.hide_value = value, spec, hide_value
        self.text_side = text_side
        sheet.parts.append(self)
        sheet.embed(self.lib_id, self.sym)

    def _grow(self, x, y):
        b = self.box; b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)

    def __getitem__(self, pin):
        return self.pins[str(pin)]


class Sheet:
    def __init__(self, path, root, title, page, company="My company", comment="board design"):
        self.path, self.root, self.title, self.page = path, root, title, page
        self.company, self.comment = company, comment
        self.project = os.path.splitext(os.path.basename(root))[0]  # instance paths name the project
        self.parts, self.items, self.boxes, self.wires, self.lib = [], [], [], [], {}
        self.count, self.groups = {}, []
        rt = open(root, encoding="utf-8").read()
        self.root_uuid = re.search(r'\(kicad_sch.*?\(uuid "([^"]+)"', rt, re.S).group(1)
        fname = os.path.basename(path)
        blk = re.search(r'\(sheet\n(?:(?!\n\t\)).)*?\(uuid "([^"]+)"\)(?:(?!\n\t\)).)*?' + re.escape(fname), rt, re.S)
        self.sheet_path = f"/{self.root_uuid}/{blk.group(1)}"
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        m = re.search(r'\(uuid "([^"]+)"', old)
        self.uuid = m.group(1) if m else U()

    # -- references by page: U401, R401 ...
    def ref(self, prefix):
        n = self.count.get(prefix, 0) + 1; self.count[prefix] = n
        return f"{prefix}{self.page}{n:02d}"

    def embed(self, lib_id, sym):
        if lib_id not in self.lib:
            s = list(sym); s[1] = q(lib_id)
            self.lib[lib_id] = s

    def part(self, nick, name, prefix, value, x, y, rot=0, **kw):
        return Part(self, nick, name, self.ref(prefix) if not prefix.startswith("#") else prefix, value, x, y, rot, **kw)

    # -- drawing primitives
    def wire(self, *pts):
        pts = [(round(x, 2), round(y, 2)) for x, y in pts]  # exact match with pin points
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((a, b))

    def label(self, name, x, y, ang=0, glob=False, shape="bidirectional"):
        just = "right" if ang == 180 else "left"
        w = len(name) * 1.27 * 1.1 + (2.5 if glob else 0)
        self.boxes.append(((x - w, y - 1.1, x, y + 1.1) if ang == 180 else (x, y - 1.1, x + w, y + 1.1), "label " + name))
        if glob:
            self.items.append(f'(global_label {q(name)} (shape {shape}) (at {x:.2f} {y:.2f} {ang}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(U())}) '
                              f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes))))')
        else:
            self.items.append(f'(label {q(name)} (at {x:.2f} {y:.2f} {ang}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(U())}))')

    def power(self, rail, x, y, down=None, side=None):
        """Rail symbol (VCC, arrow up) or GND (down) on a 2 G vertical stub from (x, y).
        side="left" / "right": sideways on a horizontal stub, for pins at 2.54 mm pitch (module / socket pins)."""
        gnd = rail == "GND"
        if side:
            d = -1 if side == "left" else 1
            sx = x + d * 2 * G
            self.wire((x, y), (sx, y))
            rot = (270 if side == "left" else 90) if gnd else (90 if side == "left" else 270)  # graphic points away
            p = Part(self, "power", "GND" if gnd else "VCC", "#PWR", rail, sx, y, rot)
            p.ref = self.ref("#PWR")
            p.field_at = {"Value": (sx + d * 3 * G, y + 0.5, "right" if side == "left" else "left")}
            return p
        down = gnd if down is None else down
        sy = y + 2 * G if down else y - 2 * G
        self.wire((x, y), (x, sy))
        p = Part(self, "power", "GND" if gnd else "VCC", "#PWR", rail, x, sy)
        p.ref = self.ref("#PWR")
        p.field_at = {"Value": (x, sy + (3.81 if gnd else (2.54 if down else -3.3)), None)}
        return p

    def no_connect(self, x, y):
        self.items.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid {q(U())}))')

    def text(self, s, x, y, size=1.27, bold=False, italic=False, face=None, color=None):
        f = (f' (face {q(face)})' if face else "") + (" (bold yes)" if bold else "") + (" (italic yes)" if italic else "") + \
            (f" (color {color[0]} {color[1]} {color[2]} 1)" if color else "")
        self.items.append(f'(text {q(s)} (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size}){f}) (justify left bottom)) (uuid {q(U())}))')
        lines = s.split("\n")
        k = 0.7 if face == "Calibri" else 1.1  # Calibri is much narrower than the default font
        self.boxes.append(((x, y - size * 1.6 * len(lines), x + max(len(l) for l in lines) * size * k, y), "text " + lines[0][:24]))

    def rect(self, x0, y0, x1, y1, stroke, fill=None, width=0.254, dash=False):
        """stroke None = KiCad default colour (blue), as on the validated power board group borders."""
        f = f"(fill (type color) (color {fill[0]} {fill[1]} {fill[2]} 1))" if fill else "(fill (type none))"
        c = f" (color {stroke[0]} {stroke[1]} {stroke[2]} 1)" if stroke else ""
        self.items.append(f'(rectangle (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f}) (stroke (width {width}) (type {"dash" if dash else "solid"}){c}) '
                          f'{f} (uuid {q(U())}))')

    def note(self, lines, x, y, warn=False):
        """Framed note; returns its bottom y."""
        h = len(lines) * 1.27 * 1.6 + 2 * G
        w = max(len(l) for l in lines) * 1.27 * 1.1 + 2 * G
        self.rect(x, y, snap(x + w), snap(y + h), (200, 0, 0) if warn else (130, 130, 130), (255, 255, 255), width=0.15)
        self.text("\n".join(lines), x + G, y + G + 1.27 * 1.6 * len(lines) - 0.3, bold=warn, color=(200, 0, 0) if warn else None)
        return snap(y + h)

    def group(self, title, x0, y0, x1, y1, fill=FILL, note=None):
        """Family group box: dashed 0.254 border in the default colour, solid fill, Calibri 3.81 bold italic title,
        optional one-line note beside the title (1.905 bold italic)."""
        self.groups.append((x0, y0, x1, y1, title))
        self.rect(x0, y0, x1, y1, None, fill, dash=True)
        self.text(title, x0 + G, y0 + 3.81 + G, size=3.81, bold=True, italic=True, face="Calibri")
        if note:
            nx = snap(x0 + G + len(title) * 3.81 * 0.7 + 2 * G)  # after the Calibri title width
            self.text(note, nx, y0 + 3.81 + G, size=1.905, bold=True, italic=True)

    def flag_box(self, x0, y0, x1, y1):
        """Dashed frame for the PWR_FLAG block, worded as on the power board."""
        self.rect(x0, y0, x1, y1, None, None, width=0.2, dash=True)
        self.items.append(f'(text "PWR_FLAG (ERC drivers for the nets on this sheet)" (exclude_from_sim no) (at {x0 + 1.27:.2f} {y0 + 1.27:.2f} 0) '
                          f'(effects (font (size 1 1)) (justify left top)) (uuid {q(U())}))')

    # -- output
    def _fields(self, p):
        """Reference / Value / Spec stacked at 2 G: right of a vertical part, above a horizontal one."""
        b = p.box
        vertical = (b[3] - b[1]) >= (b[2] - b[0]) or p.text_side == "right"
        lines = [("Reference", p.ref)] + ([] if p.hide_value else [("Value", p.value)]) + ([("Spec", p.spec)] if p.spec else [])
        out = {}
        if isinstance(p.text_side, tuple):  # explicit (x, y, justify) for the first line, stacked down
            x, y, j = p.text_side
            for i, (k, v) in enumerate(lines):
                out[k] = (x, y + i * 2 * G, j)
        elif p.text_side == "left":
            for i, (k, v) in enumerate(lines):
                out[k] = (b[0] - G, (b[1] + b[3]) / 2 - (len(lines) - 1) * G + i * 2 * G + 0.6, "right")
        elif vertical:
            for i, (k, v) in enumerate(lines):
                out[k] = (b[2] + G, (b[1] + b[3]) / 2 - (len(lines) - 1) * G + i * 2 * G + 0.6, "left")
        else:
            for i, (k, v) in enumerate(lines):
                out[k] = ((b[0] + b[2]) / 2, b[1] - G - (len(lines) - 1 - i) * 2 * G, None)
        return out, lines

    def write(self, check=True):
        body = []
        for p in self.parts:
            pos, lines = self._fields(p) if not p.power else ({}, [("Reference", p.ref), ("Value", p.value)])
            if p.power: pos = dict(getattr(p, "field_at", {"Value": (p.x, p.y - 3.81, None)}))  # PWR_FLAG: value above
            props = []
            shown = {k for k, _ in lines} - ({"Reference"} if p.power else set())
            def prop(k, v, at=None, show=False, just=None):
                x, y = (at or (p.x, p.y))[:2]
                ang = p.rot if p.rot in (90, 270) else 0  # fields turn with the symbol (rule 13); text reads horizontal
                j = just
                if j and p.mirror: j = {"left": "right", "right": "left"}[j]  # mirrored symbols flip justification
                if j and ang in (90, 270) and not (p.lib_id == "power:GND" and p.rot == 270):  # KiCad mirrors it on turned
                    j = {"left": "right", "right": "left"}[j]                               # parts; GND at 270 is the exception
                js = f" (justify {j})" if j else ""
                hide = "" if show else " (hide yes)"
                props.append(f'(property {q(k)} {q(v)} (at {x:.2f} {y:.2f} {ang}){hide} (effects (font (size 1.27 1.27)){js}))')
                if show:
                    w = len(v) * 1.27 * 1.1
                    jj = just or "center"
                    x0 = x - w / 2 if jj == "center" else (x - w if jj == "right" else x)
                    self.boxes.append(((x0, y - 1.0, x0 + w, y + 0.2), f"field {p.ref} {v}"))
            vals = {"Reference": p.ref, "Value": p.value, "Spec": p.spec or ""}
            for k in ("Reference", "Value"):
                at = pos.get(k)
                prop(k, vals[k], at[:2] if at else None, show=k in shown, just=at[2] if at else None)
            if p.spec:
                at = pos["Spec"]; prop("Spec", p.spec, at[:2], show=True, just=at[2])
            defaults = {k: uq(x[2]) for x in p.sym if isinstance(x, list) and x[0] == "property" for k in [uq(x[1])]}
            for k in ("Footprint", "Datasheet", "Description"):
                prop(k, p.fields.get(k, defaults.get(k, "")))
            for k, v in p.fields.items():
                if k not in ("Footprint", "Datasheet", "Description"): prop(k, v)
            pins = "".join(f' (pin {q(n)} (uuid {q(U())}))' for n in p.pin_numbers)
            body.append(f'(symbol (lib_id {q(p.lib_id)}) (at {p.x:.2f} {p.y:.2f} {p.rot})' + (' (mirror y)' if p.mirror else '') + f' (unit {p.unit}) (exclude_from_sim no) (in_bom {"no" if p.power else "yes"}) '
                        f'(on_board {"no" if p.power else "yes"}) (dnp no) (uuid {q(U())}) ' + " ".join(props) + pins +
                        f' (instances (project {q(self.project)} (path {q(self.sheet_path)} (reference {q(p.ref)}) (unit {p.unit})))))')
            if not p.power:
                self.boxes.append((tuple(p.box), "body " + p.ref))
        # KiCad connects a pin only at a wire end: split every wire at the pins it passes through
        pinpts = {(round(x, 2), round(y, 2)) for p in self.parts for x, y in p.pins.values()}
        split = []
        for a, b in self.wires:
            pts = [a, b]
            for k in pinpts:
                if a[0] == b[0] == k[0] and min(a[1], b[1]) < k[1] < max(a[1], b[1]) or \
                   a[1] == b[1] == k[1] and min(a[0], b[0]) < k[0] < max(a[0], b[0]):
                    pts.append(k)
            pts.sort(key=lambda t: (t[0] - a[0]) ** 2 + (t[1] - a[1]) ** 2)
            split += list(zip(pts, pts[1:]))
        self.wires = split
        # guard: a wire that joins two pins of the same part shorts it (wrong pin order in a page script)
        for p in self.parts:
            if p.through: continue
            own = {}
            for n, xy in p.pins.items():
                if n.isdigit(): own.setdefault((round(xy[0], 2), round(xy[1], 2)), n)
            for a, b in self.wires:
                if a in own and b in own and own[a] != own[b] and p.pin_name.get(own[a]) != p.pin_name.get(own[b]):  # same-name pins (USB-C D+ A6 / B6) may join
                    raise SystemExit(f"wire {a}-{b} shorts {p.ref} pins {own[a]}-{own[b]}")
        # junctions: wire ends that land on another wire's middle, or 3+ ends at one point
        ends = {}
        for a, b in self.wires:
            for e in (a, b): ends[(round(e[0], 2), round(e[1], 2))] = ends.get((round(e[0], 2), round(e[1], 2)), 0) + 1
        for p in self.parts:
            for xy in p.pins.values():
                k = (round(xy[0], 2), round(xy[1], 2))
                if k in ends: ends[k] += 1
        junc = {k for k, n in ends.items() if n >= 3}
        for (a, b) in self.wires:
            for k in ends:
                if k in ((round(a[0], 2), round(a[1], 2)), (round(b[0], 2), round(b[1], 2))): continue
                if a[0] == b[0] == k[0] and min(a[1], b[1]) < k[1] < max(a[1], b[1]): junc.add(k)
                if a[1] == b[1] == k[1] and min(a[0], b[0]) < k[0] < max(a[0], b[0]): junc.add(k)
        wires = [f'(wire (pts (xy {a[0]:.2f} {a[1]:.2f}) (xy {b[0]:.2f} {b[1]:.2f})) (stroke (width 0) (type default)) (uuid {q(U())}))' for a, b in self.wires]
        juncs = [f'(junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0) (uuid {q(U())}))' for x, y in sorted(junc)]
        libsyms = "\n".join("\t\t" + dump(s) for s in self.lib.values())
        out = (f'(kicad_sch (version 20250610) (generator "eeschema") (generator_version "10.0") (uuid {q(self.uuid)}) (paper "A3")\n'
               f'\t(title_block (title {q(self.title)}) (company {q(self.company)}) (rev "0.1") (comment 1 {q(self.comment)}))\n'
               f'\t(lib_symbols\n{libsyms}\n\t)\n\t' + "\n\t".join(self.items + body + wires + juncs) + "\n)\n")
        open(self.path, "w", encoding="utf-8", newline="\n").write(out)
        if check: self.check()

    def check(self):
        hits = []
        bx = self.boxes
        for i in range(len(bx)):
            for j in range(i + 1, len(bx)):
                a, b = bx[i][0], bx[j][0]
                if a[0] < b[2] - 0.1 and b[0] < a[2] - 0.1 and a[1] < b[3] - 0.1 and b[1] < a[3] - 0.1:
                    hits.append((bx[i][1], bx[j][1]))
        inside = [n for (b, n) in bx if b[0] < 12 or b[2] > 408 or b[1] < 12 or b[3] > 285]
        tb = [n for (b, n) in bx if b[2] > 300 and b[3] > 252]  # title block corner
        print(f"{os.path.basename(self.path)}: {len(self.parts)} symbols, {len(self.wires)} wires, overlaps {len(hits)}, outside frame {len(inside)}, on title block {len(tb)}")
        for h in hits[:30]: print("  overlap:", h)
        for h in (inside + tb)[:10]: print("  placement:", h)
        return hits
