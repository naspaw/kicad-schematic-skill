---
name: kicad-system-design
description: System- and board-level design rules and checks for multi-sheet / multi-board KiCad projects - system spec from the designer's diagram, system design document, board partition and board-to-board links, a generated check package (requirements trace with netlist PASS/FAIL, rails, signals, parts diff), board reviews by severity, power budget, thermal, safety and net classes. Use when starting a board or system, before a schematic review is called done, and whenever the designer asks "is everything I asked for in the design".
---

# KiCad system and board design

Sits above `kicad-schematic-design` (pages) and `kicad-pcb-check` (layout). Learned on a
multi-board system (carrier baseboard, power board, Ethernet and GPIO boards); the power board is the
designer's validated reference. Ask and apply the way `design-review-workflow` says.

## 1. System documents (one set per project)

| File | Content |
|---|---|
| `docs/architecture/system_spec.md` | The designer's system diagram **quoted verbatim** (typos included), then a table "item / finding / action" answering each point. |
| `docs/SYSTEM_DESIGN.md` | 1 Overview · 2 Requirements and design rules (each rule with where it came from) · 3 Boards (role, size, BOM lines / parts / cost) · 4 Power architecture (input chain, rails, build options) · 5 Board-to-board links (pin tables) · 6 Interfaces and buses (I2C address map, MCU / module pin map) · 7 Calculations · 8 Firmware requirements · 9 Decision log · 10 Open items and known risks · 11 Revision history. |
| `docs/net_names.md` | Every module net: schematic label / module pin name (pin) / explanation / old name. |
| `docs/CALCULATIONS.md` | Every divider, limit, filter and thermal estimate with the formula and the datasheet page. |
| `conventions.md` | Drawing and naming conventions (template in `kicad-schematic-design`). |

Rules:
- Requirements are traced to the designer's own words ("the designer said"), never paraphrased into something new.
- Every change gets a change record: reviewed at / reason / was / changed to.
- Decisions keep their ID and option letter (P4 = B) in the decision log and in the docs that quote them.

## 2. Partition and board-to-board links

- When a design is split into boards, write the partition table (which function lives on which board, why)
  and the nets that cross each boundary, taken from the netlist.
- Every link is described once in a machine-readable file (`docs/architecture/links.json`: connector refs on
  both boards, pin → net) and checked by a script after every change: same net on both sides of every pin,
  power pins carry the expected current per pin (state it: "10 A / 6 = 1.67 A per pin, 3 A rated").
- 1.8 V signals may cross a board-to-board link; never a user connector.

## 3. Check package (generated, read-only on the schematics)

One script (`tools/make_check.py`) re-run after every change writes `review/check/`:

| Output | What |
|---|---|
| `schematics/<board>.pdf` + `<board>_erc.rpt` | kicad-cli export and ERC per board |
| `requirements_trace.md` | One row per designer instruction: ID / designer said / what was built / where (board, sheet, PDF page) / **auto check from the netlist (PASS / FAIL with the values found)** / status. Ends with "N PASS, N FAIL, N manual". |
| `rails.md` | Every power net per board: nominal voltage, source part, number of parts, ICs / connectors on it. |
| `signals.md` | Module pin → series parts / level shifters / ESD → connector pin, across board links, grouped by bus (I2C, UART, SPI, CAN, GPIO, ...). |
| `diff_since_<commit>.md` | Parts added / removed / changed value against the last commit. |

Auto checks read the exported netlist (kicad-cli `sch export netlist`, KiCad XML): a part exists with the
right MPN, a pin sits on the right net, a divider gives the right voltage, a DNP flag is set. A check that
cannot be automated is marked `manual` with the reason.

## 4. Board review (one file per review round)

`docs/reviews/<board>_review_<date>.md`:
0. What the designer changed since the last version (netlist diff, per net).
1. ERC and link check, as they are.
2. Findings by severity: 🔴 does not work · 🟠 works but out of spec or risky · 🟡 cleanup / documentation.
   Each with ref / pin / net, cause, fix.
3. Datasheet checks that pass (absolute max, recommended operating range, typical application) - listed,
   so the designer sees what was checked, not only what failed.
4. Thermal, worst case (loss per part, ΔT estimate, copper assumption).
5. Questions for the designer (option cards per `design-review-workflow`).

## 5. Power and safety rules

- Power budget per rail, worst case, with the source of each number; regulators sized to it, not to piled-up margins.
- Switching FETs: Vds ≥ 2.2 × Vin max (not applied to TVS stand-off).
- Every connector 5 V pin: its own filter (ferrite + 10 µF + TVS); port groups behind a current-limited switch
  with a fault flag the processor can read. A short on one cable must not reset the processor.
- A module must never be back-powered: signals to externally powered devices go through buffers with
  power-off protection (Ioff), powered from a rail that is off when the module is off.
- Rail sequencing rules from the module datasheet are written on the page that makes the rail.
- Every input: TVS, reverse protection, and the inrush / hot-plug behaviour stated (even "none, P4").
- Build options (solder jumpers) in one table: reference, group name, default, bridged effect, side of board.

## 6. Nets, net classes, connectors

- Module nets: `<MODULE>_<level>_<signal>[_<function>]`, level = `1V8` / `3V3` / `5V` / `VIN` / `HS` (differential
  pair). `_P` / `_N` stay last. Internal nodes: `N_<REF>_<PIN>`. One table of all module nets in `docs/net_names.md`.
- Differential pairs get net classes in the project file: `DP_USB90`, `DP_PCIE85`, `DP_HDMI100`, `DP_ETH100`,
  `DP_CSI100` (±10 mil in-pair skew), and a red dashed **IMPEDANCE CONTROLLED** zone on the page. Current
  shunts get a purple **KELVIN SENSE** box.
- I/O connectors: JST GH 1.25 mm, PX4 pin order (5 V first, GND last), one connector per bus, pinout table with
  current per pin in the README.
- Test points: one table - TP / task / how to use or trigger.

## 7. Before "done"

- [ ] `make_check.py` run: ERC per board, 0 FAIL in the trace (or each FAIL explained), rails and signals reviewed.
- [ ] Link check OK on every board-to-board connector.
- [ ] No empty pages in any board (check script: every referenced sheet has at least one symbol).
- [ ] Overlap check 0 on every page (PDF-based: text spans of the exported PDF, `tools/sch/overlap_check.py`).
- [ ] SYSTEM_DESIGN.md, net_names.md and CALCULATIONS.md match the schematic; decision log updated.
- [ ] Stock re-checked for every IC and connector (LCSC / JLC, DigiKey, Mouser) with the date.
