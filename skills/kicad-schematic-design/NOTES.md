# Notes: generating KiCad 10 pages by script (learned on a CM5 carrier project, 12-2026)

Tools in `tools/` next to this file:

| File | What it does |
|---|---|
| `schgen.py` | Generator library: place stock / family symbols, wire, labels, power symbols, family group boxes, notes, PWR_FLAG frame, page-based references; on write: wire split at pins, short guard, auto junctions, overlap check |
| `example_page.py` | A full page script (peripheral 3V3 buck, LEDs, buttons, fan switch + connector, RTC, test points) |
| `make_check_example.py` | Check package of one board: ERC, PDF text overlaps, requirements trace with netlist PASS / FAIL, rails, signals, diff (skill `kicad-system-design`) |
| `collinear_check.py` | Finds wires of different nets drawn on the same line with overlapping spans (note 25) |
| `clearance_check.py` | Whole project: text overlaps, text on wires, items in the box margin or across a border, wires crossing borders, two nets on one wire line; 0 in every column before done |

Use: copy `schgen.py` into the project's `tools/`, write one script per page (`tools/pages/pNN_name.py`), run it,
then run the check package. Set `KICAD10_SYMBOL_DIR`, `KICAD_3RD_PARTY` and `FAMILY_LIB` if the paths differ.

## KiCad 10 file and check pitfalls (each one cost a broken page or a false result)

1. **Newlines in strings must be escaped** (`\n`). A raw line break inside a quoted text makes the whole sheet fail to load.
2. **kicad-cli skips a sheet it cannot load, silently.** The project still exports and ERC "passes" with that page empty.
   Load every sheet on its own after writing it (`kicad-cli sch export netlist <sheet>`), or check the part count.
3. **A pin connects only at a wire end.** A wire that runs across a pin does not connect. Split wires at every pin
   on them (schgen does it) and put a junction there.
4. **Rotated 2-pin parts: pin 1 is on the left at 90°.** Device R / C / L / FerriteBead have pin 1 on top (library y up).
   Getting this backwards wires across the part and, after the split, shorts it. schgen refuses to write a sheet
   where one wire joins two pins of the same part.
5. **Field text turns with the symbol.** For a symbol at 90° or 270°, write the field angle equal to the symbol angle
   (the text then reads horizontally) and mirror the justification (left ↔ right).
6. **`extends` symbols cannot be embedded as they are.** Flatten them: the parent's body with the child's properties
   and the unit names renamed (schgen `Library.symbol`).
7. **Round coordinates to 0.01 mm** before comparing wire ends and pins; computed values like 63.50000001 break
   connections without any visible sign.
8. **A rectangle border with no colour is drawn in the default blue.** That is the family group border; a border in the
   fill colour vanishes.
9. **PWR_FLAG only on rails without a power output.** A flag on a net that a regulator / switch output (power_out pin)
   already drives is an ERC pin-to-pin error.
10. **Embedded images**: PNG data in `(image (at x y) (scale s) (data "base64..." ...))`; width on the page ≈ pixels /
    96 dpi × 25.4 mm × scale.

11. **Net names can contain `/`** (auto names take the pin name: `Net-(CN401-PETn0/SATA-A-)`). Strip only the
    sheet path, never split the whole name on `/`.
12. **Match references by prefix + digit** (`C\d`, `R\d`): `startswith("C")` also catches connectors (`CN401`).
13. **Text over wires and pins is not caught by the text checks** (generator boxes and PDF spans compare text with
    text). Put connector Reference / Value where no pins or buses are (above the body on dense connectors) and look
    at the rendered page.
14. **Calibri titles are narrow**: about 0.7 × size per character (the default font is about 1.1 × size).

15. **Flow-through ESD arrays** (TPD4E05U06_FT): the line is a wire across the body from pin 1 to 10 (2-9, 4-7, 5-6);
    mark the part `through=True` so the short guard accepts it. GND row 3-8 the same way, GND connected on one side.
    Several lines into one connector: lowest line jogs first (leftmost column), all lines moving the same way.
16. **Sideways power symbols** for socket / module pins at 2.54 mm pitch: `power(rail, x, y, side="left")`.

17. **Never rewrite a shared library file whole.** A generator that writes the global import library from scratch drops
    every symbol other scripts imported. Parse it and replace only your own symbols.
18. **Library symbols may keep pins in the shared unit-0 section** (`<name>_0_1`), not `<name>_1_1`. When adding pins
    (for example MP pins), add them to the section that holds the pins; then check the netlist that they exist.
19. **PWR_FLAG depends on what is between the driver and the rail:** a rail right at a switch / regulator output needs
    none; a rail behind a ferrite or inductor needs one (the passive part breaks the power-output link).
20. **Trace and finding IDs stay unique**; check for duplicates after adding rows.

21. **KiCad 10 ignores a per-pin name hide** and prints `~` literally; a blank pin name is the empty string `""`.
22. **Never hide a power pin**: KiCad joins hidden power_in pins to a global net named after the pin. Move a stacked
    twin pin to its own spot and wire it instead.
23. **Mirrored symbols** (`mirror=True`, KiCad `(mirror y)`): use them for right-facing connectors (USB-C); field
    justification flips like on turned parts. Same-name pins (USB-C D+ A6 / B6) may be joined by a wire.
24. **Family symbols with overlapping texts**: fix them in the copy used by the project (pin positions / names),
    leave the family library alone, and say so in progress.md.
25. **Two nets on one wire line ("pin shift").** Never draw wires of different nets on the same straight line with
    overlapping spans, even when their ends do not touch. KiCad connects only at wire ends, so ERC and the netlist look
    right at first. As soon as KiCad cleans the sheet (a save, a drag, "cleanup wires"), it merges the segments into
    one wire: the nets join or slide to the next pin, and the designer sees a "moved" connector they never touched.
    - **Example** (`examples/11_collinear-wires.png`): on a header page, the 5 V riser (y 43.18 -> 58.42) and the
      TXD riser (55.88 -> 60.96) of three 6-pin UART connectors, and the 5 V and PWM2 risers of a PWM connector,
      each shared one vertical line. After the designer saved the file, 5 V landed on pin 2, TXD lost its pin
      and pin 1 was open (4 ERC errors).
    - **Detect:** `tools/collinear_check.py <sheets>` lists every overlapping collinear pair (exit 1). Run it with ERC
      and the netlist diff after every scripted edit; it found exactly these 4 pairs and 0 after the fix.
    - **Fix / prevent:** give each net its own riser (here 5 V moved 2.54 mm away from the TXD riser), keep
      at least one grid step between parallel wires of different nets, and end a riser at the pin row it serves.
      Then compare the affected nets with the last good netlist.

## Workflow notes

- Render pages for a visual check with pymupdf (`page.get_pixmap(dpi=70)`); poppler may not be installed.
- The overlap check of the generator works on estimated text boxes; always also run the PDF text-overlap check
  (spans of the exported PDF). Both must be 0.
- After a page: netlist check of every new net (parts on it), "no 2-pin part with both pins on one net", ERC
  (only isolated-label warnings for pages not drawn yet), then render and look at the page.
- A patch that adds `# comment` to the middle of a line can comment out the statements after it; keep one
  statement per line in page scripts.
- Datasheet values go on the page as a framed note (formula + datasheet section) and into the check package as an
  automatic check (for example VOUT computed from the divider in the netlist).
- Project library: when the designer checks the design in KiCad from the repo, copy symbols, footprints and 3D
  models into `hardware/lib`, add `sym-lib-table` / `fp-lib-table` next to the .kicad_pro with `${KIPRJMOD}` paths,
  rewrite each footprint's `(model ...)` path, and point the generators at that copy. A project table entry wins over
  a global one with the same nickname. Check: regenerate every page and compare without UUIDs.
- Fan-outs: place flow-through array rows 1.27 mm off the source and connector rows. A row that lands on the same y
  as another net's wire (with only a gap between them) reads as one line on the plot.
