"""Example check package (skill kicad-system-design s3): export, ERC, text overlaps, a requirements trace read from
the netlist, a rails table and a parts / pin diff against a commit. The two trace rows show the pattern; replace them
with one row per instruction of your designer. Copy into the project tools/ folder, set SCH, run after every change:
    python tools/make_check.py [commit]
Writes review/check/: schematic.pdf, erc.json, requirements_trace.md, rails.md, diff_since_<commit>.md.
Read-only on the schematics.
"""
import collections, json, os, re, subprocess, sys, tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CLI = os.environ.get("KICAD_CLI", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0", "bin", "kicad-cli.exe"))
SCH = os.path.join(REPO, "hardware", "my-board.kicad_sch")
OUT = os.path.join(REPO, "review", "check")
BASE = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
RAILS = {  # net: (nominal, source)
    "5V_IN": ("5.0 V", "input connector"),
    "3V3": ("3.3 V, 2 A", "buck from 5V_IN"),
    "GND": ("0 V", ""),
}


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


class Net:
    """KiCad XML netlist: components and pin -> net."""
    def __init__(self, path):
        t = open(path, encoding="utf-8").read()
        self.comp = {r: dict(value=v, sheet=s) for r, v, s in
                     re.findall(r'<comp ref="([^"]+)">\s*<value>([^<]*)</value>.*?<sheetpath names="([^"]*)"', t, re.S)}
        self.nets, self.pinnet = {}, {}
        for name, body in re.findall(r'<net code="\d+" name="([^"]*)"[^>]*>(.*?)</net>', t, re.S):
            # drop the sheet path; auto names keep their "/" (Net-(CN401-PETn0/SATA-A-))
            name = name[name.index("Net-("):] if "Net-(" in name else name.split("/")[-1]
            nodes = re.findall(r'<node ref="([^"]+)" pin="([^"]+)"', body)
            self.nets[name] = nodes
            for r, p in nodes:
                self.pinnet[(r, p)] = name

    def net(self, ref, pin):
        return self.pinnet.get((ref, str(pin)), "")


def export(sch, tag):
    path = os.path.join(tempfile.gettempdir(), f"carrier_{tag}.xml")
    r = run([CLI, "sch", "export", "netlist", "--format", "kicadxml", "-o", path, sch])
    if r.returncode:
        raise SystemExit(r.stderr or r.stdout)
    return Net(path)


def pdf_overlaps(pdf):
    """Text spans that overlap by more than 25 % of the smaller one (same rule as clearance_check.py)."""
    import pymupdf
    total, pages = 0, []
    for n, page in enumerate(pymupdf.open(pdf)):
        sp = [(pymupdf.Rect(s["bbox"]), s["text"].strip()) for b in page.get_text("dict")["blocks"]
              for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
        c = 0
        for i in range(len(sp)):
            for j in range(i + 1, len(sp)):
                a, ta = sp[i]; b, tb = sp[j]; r = a & b
                if r.is_empty: continue
                if ta == tb and r.get_area() / max(a.get_area(), b.get_area(), 1e-6) > 0.6: continue
                if r.get_area() / (min(a.get_area(), b.get_area()) or 1) > 0.25: c += 1
        total += c
        if c: pages.append((n + 1, c))
    return total, pages


def main():
    os.makedirs(OUT, exist_ok=True)
    pdf = os.path.join(OUT, "schematic.pdf")
    run([CLI, "sch", "export", "pdf", "-o", pdf, SCH])
    run([CLI, "sch", "erc", "--format", "json", "-o", os.path.join(OUT, "erc.json"), SCH])
    erc = json.load(open(os.path.join(OUT, "erc.json"), encoding="utf-8"))
    viol = collections.Counter((v["severity"], v["type"]) for s in erc["sheets"] for v in s["violations"])
    errors = sum(n for (sev, _), n in viol.items() if sev == "error")
    ovl, ovl_pages = pdf_overlaps(pdf)
    N = export(SCH, "now")

    def P(sheet, value, i=0):
        """i-th part (reference order) with this value on the sheet whose name starts with `sheet`: no fixed references."""
        refs = sorted((r for r, c in N.comp.items() if c["value"] == value and c["sheet"].strip("/").startswith(sheet)),
                      key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0)))
        return refs[i] if i < len(refs) else ""

    # ---- requirements trace: one row per instruction, checked on the netlist where possible
    rows = []
    def row(i, said, built, where, ok, good, bad, status="done"):
        rows.append((i, said, built, where, ("PASS: " + good) if ok else ("FAIL: " + bad), status if ok else "open"))
    def manual(i, said, built, where, why, status):
        rows.append((i, said, built, where, "manual: " + why, status))
    buck = P("Power", "TLV62569DBVR")
    row("R1", "3.3 V rail from the 5 V input, on only when enabled", f"{buck} buck, EN on the enable net", "Power page",
        N.net(buck, 4) == "5V_IN" and N.net(buck, 1) == "PWR_EN", "VIN on 5V_IN, EN on PWR_EN", f"VIN {N.net(buck, 4)}, EN {N.net(buck, 1)}")
    leds = [r for r, c in N.comp.items() if r.startswith("D") and c["value"] in ("GRN", "RED")]
    bare = [d for d in leds if not any(r.startswith("R") for p in ("1", "2") for r, _ in N.nets.get(N.net(d, p), []))]
    row("R2", "every LED has a series resistor", "LED + resistor pairs", "all pages", not bare, f"{len(leds)} LEDs, all with a resistor", f"no resistor: {bare}")
    manual("R3", "board outline as small as the reference board", "outline proposal", "review page", "not drawn yet", "open")
    row("E1", "schematic checks", "ERC without errors, PDF text overlaps 0", "review/check/", errors == 0 and ovl == 0,
        "ERC errors 0, overlaps 0", f"ERC errors {errors}, overlaps {ovl} {ovl_pages}")
    md = ["# Requirements trace (generated by tools/make_check.py)", "",
          f"ERC: {dict(viol)}. PDF text overlaps: {ovl}.", "",
          "| ID | Designer said | What I built | Where | Auto check (netlist) | Status |", "|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    np_, nf = sum(r[4].startswith("PASS") for r in rows), sum(r[4].startswith("FAIL") for r in rows)
    md += ["", f"Auto checks: {np_} PASS, {nf} FAIL, {len(rows) - np_ - nf} manual."]
    open(os.path.join(OUT, "requirements_trace.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")

    # ---- rails
    md = ["# Power rails (generated by tools/make_check.py)", "", "| Net | Nominal | Source | Parts | Parts on the net |", "|---|---|---|---|---|"]
    for n, (nom, src) in RAILS.items():
        refs = sorted({r for r, _ in N.nets.get(n, [])})
        md.append(f"| {n} | {nom} | {src} | {len(refs)} | {' '.join(refs)} |")
    open(os.path.join(OUT, "rails.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")

    # ---- diff against a commit
    tmp = tempfile.mkdtemp(prefix="carrier_base_")
    arch = run(["git", "-C", REPO, "archive", "--format=tar", BASE, "hardware"], cwd=REPO)
    if arch.returncode == 0:
        subprocess.run(["git", "-C", REPO, "archive", "--format=tar", "-o", os.path.join(tmp, "h.tar"), BASE, "hardware"])
        subprocess.run(["tar", "-xf", os.path.join(tmp, "h.tar"), "-C", tmp])
        O = export(os.path.join(tmp, "hardware", "my-board.kicad_sch"), "base")
        added = sorted(set(N.comp) - set(O.comp)); removed = sorted(set(O.comp) - set(N.comp))
        changed = sorted(r for r in set(N.comp) & set(O.comp) if N.comp[r]["value"] != O.comp[r]["value"])
        pinch = sorted(k for k in set(N.pinnet) | set(O.pinnet) if N.pinnet.get(k) != O.pinnet.get(k))
        sha = run(["git", "-C", REPO, "rev-parse", "--short", BASE]).stdout.strip()
        md = [f"# Diff against {sha} (generated by tools/make_check.py)", "",
              f"Parts added: {added or 'none'}", "", f"Parts removed: {removed or 'none'}", "",
              f"Value changed: {[(r, O.comp[r]['value'], N.comp[r]['value']) for r in changed] or 'none'}", "",
              f"Pin net changes: {len(pinch)}", "", "| Pin | Was | Now |", "|---|---|---|"]
        md += [f"| {r}.{p} | {O.pinnet.get((r, p), '-')} | {N.pinnet.get((r, p), '-')} |" for r, p in pinch[:400]]
        for f in os.listdir(OUT):
            if f.startswith("diff_since_"): os.remove(os.path.join(OUT, f))
        open(os.path.join(OUT, f"diff_since_{sha}.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
    print(f"ERC {dict(viol)} | overlaps {ovl} | trace {np_} PASS {nf} FAIL | outputs in review/check/")


if __name__ == "__main__":
    main()
