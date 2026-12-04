---
name: kicad-schematic-design
description: Draw, edit and review KiCad schematics in one fixed, checkable style - a step-by-step drawing procedure with exact spacings, component placement, ESD and connector patterns, page merging, group boxes, component text, notes / tables / warnings, nets and power rails - always on a copy, checked with ERC, a netlist diff and an overlap check. Use for any KiCad schematic work - a new sheet, a redraw, a review, or applying the designer's notes.
---

# KiCad schematic design

Step 2 of the design flow (diagram review → **schematic** → PCB → README). Ask and apply the way
`design-review-workflow` says: drafts first, the designer's typed OK before any change.

**Read first, every session:**
1. `conventions.md` in the project root (template: `conventions.md` next to this file). Missing → copy the
   template, ask the designer the open items, write the answers in.
2. The designer's template pages listed there. Pages the designer drew by hand win over this skill.
3. The designer's notes file (hand notes, issue list). Explain back each new note before acting on it.

Visual reference: `examples/01…10_*.png` (Avoid | Preferred). Compare every page you draw with them.

Script generation: `tools/schgen.py` (generator library), `tools/example_page.py`, and `NOTES.md` - the KiCad 10
file pitfalls found while generating pages (escaped newlines, silent sheet skips, wire split at pins, rotated
2-pin pin order, field justification on turned parts). Read `NOTES.md` before generating a page.

---

## 1. Drawing procedure (follow in this order for every group)

Units: G = grid step = 1.27 mm. Every coordinate is a multiple of G.

1. **Group and place the main part.** One function = one group (regulator stage, USB port, LED driver).
   Main IC / connector in the middle of the group area, inputs left, outputs right, supply top, GND bottom.
2. **Passives at their pins.** Each passive within 3-5 G (3.81-6.35 mm) of the pin it serves (close, but its texts must clear the IC body), on a
   short wire. Dividers, pull-ups and pull-downs vertical, hanging from the pin's row. Decoupling caps
   beside their power pins, smallest value closest, each to its own GND symbol. Input and output caps
   form a row on their rail wire: first cap 3-5 G from the pin, the next ones 8-9 G (10.16-11.43 mm)
   apart, input caps left of the IC, output caps right of it.
3. **Series parts in line.** Series R, AC-coupling C, ferrites, inductors horizontal on their signal row:
   source → series part → shunt tap → ESD → connector pin. Rows carrying series parts sit 10 G
   (12.7 mm) apart so Reference / Value / Spec texts fit above each part; neighbouring series parts are
   staggered so texts never touch. The wire from the label to the first series part is at least 4 G.
4. **ESD / TVS at the connector.** Shunt from the line to GND right next to the connector pin, one per
   line (1-2 lines: single-channel bidirectional diodes; ≥ 3 lines: a 4-channel array with the
   flow-through symbol, the line drawn straight through the body, arrays stacked in one column 16 G
   (20.32 mm) apart, all array GND pins on one vertical GND bus). Never in series, never parked on a
   copy of the net label elsewhere.
   - A symbol with two pins per line (in / out on one net): draw the line as one straight wire through
     the body, so both sides stay one net with one name.
   - A symbol with one pin per line (e.g. USB arrays with I/O pins and a VBUS pin): tap each line with a
     junction right before the connector; the VBUS pin taps the VBUS line the same way.
   - References: `D` for single diodes, `U` for arrays.
   - USB ports: a USB ESD array with two data lines and a VBUS pin counts as the "3 lines → array" case.
5. **Fan into the connector.** Near the connector the rows close from 10 G to the 2 G pin pitch with one
   vertical jog per line, each jog in its own column (lines moving up jog top line first, lines moving
   down bottom line first). No line may end on another line. With an in-line (flow-through) ESD array,
   the jogs go before the array, so the rows through the array already sit at the connector pitch.
6. **Label column.** Net labels stand in one aligned column at the far left edge of the group, one per
   row, horizontal, at the end of a wire stub ≥ 2 G. Straight wire from each label to its pin. **No labels
   on connector pins; no labels on IC pins that are wired inside the group.** Labels for nets that go to
   another sheet are global labels (arrow shape by direction); on a single test sheet they give
   `isolated_pin_label` ERC warnings, which are expected.
7. **Power symbols.** On a vertical stub of 2 G above the pin or junction they feed (GND: below), never
   on a pin end. A power symbol may also sit on a junction along a rail wire (junction dot, 2 G stub).
   Every power symbol shows its symbol **and** its net-name text (`GND`, `+3V3`).
8. **Group box.** Rectangle around the group with a 2 G margin to the outermost symbol or text; fill
   colour by function type from `conventions.md`, **semi-transparent** (KiCad colour alpha 0.3) so the
   page stays light; title = GROUP NAME, bold, underlined (graphic line under the text), in the box's
   stroke colour, its baseline 1 G right and (text height + 1 G) down from the box's top-left corner, so
   it never touches the box line; the 2 G box margin is measured below the title; optional one-line
   note beside it. Indicator LEDs, buttons and other small parts use the "Other" colour.
   - **Never squeeze (hard rule).** If a group does not fit its box with the clearances below, make the box
     bigger, move the group to free space on the page, or move it to another page. Never shorten stubs,
     stack texts, hide a value or put two nets on one wire line to make it fit.
   - **Minimum clearances:** wire to parallel wire of another net 2 G; wire to a pin it does not connect to
     2 G; text to any symbol body, wire or other text 1 G (no touching); symbol, text or wire to the group-box
     border 2 G (1 G for the title); never two nets on one straight wire line (`NOTES.md` 25); wires do not
     cross group borders - groups connect through labels.
9. **Notes, tables, graphs.** Inside the box, beside the circuit they explain (section 8). A note sits in a
   white framed box (grey 0.15 mm stroke) placed on grid; KiCad's own line pitch for multi-line text is fine.
10. **Checks.**
    - **Overlap check (0):** with a script, take the bounding box of every symbol body (from its lib
      graphics), every visible text (width ≈ characters × size × 1.1 - KiCad text is wider than it looks), pin names and numbers and every wire, and report any two
      that intersect (a wire ending on a pin is not an overlap). Without a script, render the plot at
      150 dpi and inspect every group.
    - ERC (no new errors), netlist diff for edits (only intended changes), plot to PDF.
    - Compare the page with the examples, then show the designer the full page.
11. **Out-of-scope items.** If a rule asks for parts the request didn't include (e.g. a supply filter on a
    connector), don't add them: put a `REVIEW PENDING:` line in the group and ask.

## 2. How edits are made

1. **Never edit the open project.** Work on a copy in a scratch folder (by script or by hand).
2. On the copy: ERC + **netlist diff** against the original; report it as a table (net, pin added / removed).
3. Plot the changed sheet(s); show the designer the full page; wait for the typed OK.
4. Ask the designer to close KiCad, back up, then copy the files in. **Never rewrite a file KiCad has open.**
5. Re-plot, keep the previous plot with its date, log the change (date, what, why).
6. Old / replaced files are zipped into `archive/` and removed from the board folder.
7. After every hand edit by the designer: export the netlist, diff it against the last version, report
   every changed connection (hand moves break nets).

## 3. Pages

- One page size for the whole project (A3 default). **Never change the page size, page settings or the
  worksheet (.wks).**
- Fewer, fuller pages: fill each page with groups; many near-empty pages is a finding.
- **No empty pages.** Never keep placeholder sheets: a sheet is added when its first group is drawn. When a page
  is removed, renumber the pages, the page-based references (U301 ...) and the sheet tree, then re-run the checks.
- **Group borders must be visible**: dashed 0.254 mm in the default colour (blue) over the solid fill; a border
  drawn in the fill colour vanishes (house preset in `conventions.md`).
- In a multi-page project the first page shows the system block diagram and the system design parameters
  (rails, currents, interfaces, voltage levels) before any circuit page.
- Page order follows the system: power input → regulators → main processor / module → onboard
  peripherals → interfaces / connectors.
- Keep a page-numbered sheet tree in the project README.

## 4. Page merging methods

- Merge when pages are half empty; split when a function no longer fits or the page gets hard to read.
- Move whole groups with their boxes, related groups next to each other, shifted by multiples of G,
  clear of the title block.
- Hierarchy and labels stay intact: no global label becomes local, no net is renamed by the merge.
- After a merge: ERC + netlist diff, renumber pages, update the sheet tree.
- Show one merged sample page first; batch-merge only after the OK.

## 5. Symbols

- Prefer stock library symbols. Imported third-party parts go into **one import library**: global by default;
  **in the project** (`hardware/lib`, project lib tables with `${KIPRJMOD}`, 3D paths rewritten) when the designer
  reviews from the KiCad project files or a fresh clone must open complete; check each import (pin numbers vs datasheet, footprint pads, designator letter).
- Large symbols (module sockets, M.2, DIMM) split by pin range (1-2…99-100, 101-102…199-200, …) into
  units that fit the page at a readable size; connector symbols with odd / even pins side by side, like the
  real part.
- Hard-to-read parts (transistors, switches, special ICs) get symbols that show what they are, with pin names.
- The symbol's mounting-pad (MP) pin count matches the footprint; MP pins to GND unless the datasheet says otherwise.
- Every IC pin is connected, labelled or marked no-connect (X); datasheet NC pins get X. Ask before
  leaving a usable MCU pin unconnected.

## 6. Group boxes and colours

- One framed box per function group (rectangle, light fill, 0.25 mm stroke, colours from `conventions.md`).
- Same colours on every sheet; colour coding may also be used on symbol pin groups (e.g. a module socket).
- Everything of the group (IC, passives, ESD, test points, notes, parameter box) inside its box; nothing
  straddles two boxes; boxes never overlap. Resize the box after every edit (2 G margin).
- The group's to-do status, sub-BOM and change record use the group name.

## 7. Component text and fields

- **Plain R / C:** Reference + Value **with unit** (`10kΩ`, `4.7kΩ`, `100nF`, `10µF`). No MPN on the sheet.
- **Inductors, ferrites, ICs, modules, connectors, transistors:** MPN required; for ICs, connectors and
  modules the Value is the MPN; the function goes in Description.
- **Spec lines** (tolerance, voltage, dielectric, power, size, Isat): shown only where the use needs them.
  **Ask the designer per project / group and record the answer in `conventions.md`; never decide alone.**
  Each spec on its own line under the value, never on the value line.
- **Diodes and LEDs:** Reference + Value (colour for LEDs, e.g. `GRN`; part type for diodes); MPN hidden.
- Texts stacked at 2 G pitch, starting 1 G from the body edge: right of a vertical part (left-justified),
  above a horizontal part (centred). Other fields hidden and placed off the symbol. Spec lines are visible
  fields named `Spec` (`Spec2` for a second line); KiCad may plot them in its field colour, that is fine.
- Note and table text uses KiCad's default text colour (blue); warnings red; titles in the box stroke colour.
- Required fields (hidden): Footprint, Datasheet (link + a local copy for every IC), MPN, Manufacturer,
  distributor part number. No rating fields that don't fit the part (no "1%" on an ESD diode).
- DNP via KiCad's DNP / exclude-from-BOM attributes, never "DNP" in a field.
- Jumpers show their role in the text (`JP4` + `SYS_5V2`), so references are never confused.
- BOM / price fields go into the schematic only after the designer approves it.

## 8. Notes, tables, timing graphs and warnings

- A note sits beside the circuit it explains, inside its group box, never over symbols, wires or pins.
- **Truth table** for every logic / window / selection circuit: a bordered table next to it, inputs →
  outputs per state (e.g. input voltage | comparator A | comparator B | enable).
- **Timing graph** for every timer, reset or pulse circuit, beside it, with the time scale; say why each
  part (e.g. a clamp diode) is there.
- **Parameter box** per group for design parameters and calculations (thresholds, dividers, power).
- **Warning:** framed box, `WARNING:` prefix, at the part it concerns, naming the ref / net.
- **Change record:** one record box per sheet: reviewed at | reason | was | changed to.
- **Open question:** one `REVIEW PENDING:` line under the group (part, problem, alternative); removed when decided.
- Mark differential pairs and Kelvin sense lines visibly (pair marker or a small coloured box).
- Text sizes from `conventions.md`; all text on grid; overlap check after adding text.

## 9. Nets, labels, power rails

- **Global label** for a net that leaves the sheet; **local label** for one that stays. Never turn a
  cross-sheet signal into a local label. After every edit: each global name on ≥ 2 sheets, no local label
  with a global name, no dangling labels.
- Net names follow `conventions.md` (default `<V>_<type>_<name>_<detail>`); where two names meet on one
  net, use a net-tie / short symbol, not two labels on one wire.
- Power rails are power symbols with the rail name as value, never labels. One spelling per rail - grep
  existing names before adding one.
- Too many labels is a finding: wire inside groups, label only where a net leaves the group.
- Power flags (ERC only) in one small block in a corner of the page, never scattered over the circuit.

## 10. Connectors and interfaces

- One designator letter for all connectors (`CN` or `J`, from `conventions.md`).
- For each connector confirm: function and pinout standard, pin 1, entry (top / right angle; at the board
  edge usually right angle), mating part, current per power pin.
- Supply pins of external connectors: line filter (ferrite + cap) + TVS. Data lines: ESD.
- One-way signals through a fixed-direction buffer; level shifters show their direction; prefer
  multi-channel shifters over many 1-channel parts.
- No 1.8 V buses on external connectors; expose UART / SPI / I2C at 3.3 V.
- Connector GND pins join one vertical GND bus ending in one GND symbol.

## 11. Test points, jumpers, DNP

- Test points: every rail after its regulator, GND (≥ 2), reset, boot, debug UART, enables / power-good,
  key sense nodes. Every TP connected. Ask before adding TPs on high-speed lines.
- Jumpers / solder bridges only for a real bench choice; ask first (what it selects, default, bridge vs 0 Ω
  vs header, or a GPIO instead).
- DNP parts stay in the schematic with the DNP attribute and a note why.

## 12. Part selection rules

- FET voltage rating: Vds ≥ 2.2 × Vin max.
- Size every part to the real calculation (current, power, voltage); no piled-up margins. When the
  designer picks an option, apply it as written; calculations are notes, not reasons to change the pick.
- Every IC block checked against its datasheet typical application and a reference design.

## 13. Script edits on KiCad files

- Remove `(fields_autoplaced yes)` from symbols whose texts you place, or KiCad re-places them.
- Rotated symbols: fields take the symbol's angle (90 for a 90° symbol, so text reads horizontally), and
  justification flips: write `right` to get text that runs to the right of the anchor. Mirrored symbols
  flip justification too.
- Graphic underline for titles: a 0.25 mm polyline under the text (KiCad text has no underline).
- Compare netlist pin groups with the original after every page; list the intended changes.

## 14. Checks before "done"

- [ ] Overlap check: 0 overlaps (symbols, wires, texts).
- [ ] ERC: no new errors; netlist diff: only intended changes.
- [ ] Clearance: `tools/clearance_check.py <root.kicad_sch>` reports 0 in every column (text overlaps, text on
      wires, items in the 2 G box margin or across a border, wires crossing borders, two nets on one wire line).
- [ ] Labels: global on ≥ 2 sheets, none dangling, none on connector pins; one spelling per rail.
- [ ] Every power symbol shows its text; power flags in one corner block.
- [ ] Every IC pin connected, labelled or X; every TP connected; MP pins match footprints.
- [ ] Component text per section 7; spec lines as recorded in `conventions.md`.
- [ ] Page size and worksheet unchanged; plot re-made, previous plot kept; change log updated.
- [ ] No empty pages; every group box has a visible border.
- [ ] Page compared with `examples/`; full page shown to the designer.
