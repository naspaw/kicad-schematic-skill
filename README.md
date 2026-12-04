# KiCad design skills for Claude Code

Five Claude Code skills for working on KiCad hardware projects with Claude: reviewing system diagrams,
designing and reviewing schematics, checking the PCB, and preparing a board README and public release —
with a review workflow that keeps the designer in control of every change.

**Design flow:** diagram review → schematic → PCB → README, with the ask-answer workflow at every step.

## Install

Copy the skill folders you want from `skills/` into your Claude Code skills folder and start a new session:

```
skills/<skill-name>/  →  ~/.claude/skills/<skill-name>/
```

Claude loads a skill when the task matches its description, or when you name it in your request.

**First use in a project:** copy `skills/kicad-schematic-design/conventions.md` to your project root and
fill it in (page size, colours, text sizes, net naming, which spec lines to show). Claude reads it first
and asks you for anything still empty.

## Rules and how to use them

### 1. diagram-review

**What it does:** reads a block diagram, power tree or hand sketch and checks it against the schematic,
netlist and datasheets.
**When it triggers:** you share a system drawing or ask whether a diagram matches the design.
**Example:** "Here is my power-tree drawing — does it match the schematic? What is the start-up state of each output?"
**Key rules:**
- Explain back what the diagram shows first, then judge.
- Trace every block and arrow in a fresh netlist; check values against datasheets.
- Report mismatches with sheet / ref / net; propose text fixes, never redraw the designer's diagram.

### 2. kicad-schematic-design

**What it does:** designs, edits and reviews schematics in a consistent style, on a copy, with every change checked.
**When it triggers:** a new sheet, a redraw, a review, applying notes.
**Examples:**
- "Add test points to the USB sheet and show me the plotted page."
- "Place the regulator and its passives using the placement methods."
- "Merge the two LED pages into one page — show me a sample first."
- "Check the component fields on the power sheet."

**Key rules:**
- **Drawing procedure:** main part → passives within 3-5 grid steps of their pins → series parts in line
  (rows 12.7 mm apart) → ESD at the connector → label column on the left → power symbols with visible text
  → group box with underlined title → notes / truth tables / timing graphs → overlap check, ERC, netlist diff, plot.
- Edits on a copy; ERC and a netlist diff before anything is applied; never rewrite a file KiCad has open;
  never change the page size or worksheet.
- **Component placement:** flow left to right, passives at their pins, series parts in line, ESD as
  shunts at the connector, IC and passives wired as one group, labels on short stubs.
- **No overlaps:** no symbol, wire or text overlaps — checked with an overlap script after every edit.
- **Page merging:** fill the page, keep groups whole, labels and hierarchy intact, ERC + netlist diff after, sample page first.
- **Group boxes:** one framed, titled, colour-filled box per function group; nothing straddles two boxes.
- **Component text:** R / C as value with unit, no MPN; MPN for inductors, ICs and connectors; spec lines
  (tolerance, voltage, size) only where the project says — Claude asks you; DNP as an attribute.
- **Power symbols:** symbol plus net-name text, always (GND included); power flags in one corner block.
- **Notes and warnings:** note box inside the group, framed `WARNING:` box at the part, parameter box per
  group, bordered truth tables and timing graphs next to the circuit.
- **Connectors:** labels in a column on the left, none on connector pins; filter + TVS on supply pins, ESD on data lines.

| Avoid / preferred examples | |
|---|---|
| ![Labels on pins](skills/kicad-schematic-design/examples/01_label-over-pin.png) | ![Passives at pins](skills/kicad-schematic-design/examples/02_passives-at-pins.png) |
| ![Series parts in line](skills/kicad-schematic-design/examples/03_series-in-line.png) | ![ESD shunt column](skills/kicad-schematic-design/examples/04_esd-shunt-column.png) |
| ![Wire the group](skills/kicad-schematic-design/examples/05_wire-the-group.png) | ![No overlaps](skills/kicad-schematic-design/examples/06_no-overlaps.png) |
| ![Group boxes](skills/kicad-schematic-design/examples/07_group-boxes.png) | ![Merge pages](skills/kicad-schematic-design/examples/08_merge-pages.png) |
| ![Notes and warnings](skills/kicad-schematic-design/examples/09_notes-and-warnings.png) | ![Property fields](skills/kicad-schematic-design/examples/10_property-fields.png) |

**Generating pages by script:** `skills/kicad-schematic-design/tools/schgen.py` builds KiCad 10 pages in the family style (wire split at pins, short guard, auto junctions, overlap check); `NOTES.md` lists the file pitfalls found on the way.

### 3. kicad-pcb-check

**What it does:** step-by-step PCB checks before ordering, on a copy of the board, plus board images for documentation.
**When it triggers:** "check the PCB", DRC questions, preparing board images.
**Example:** "Run the PCB checks on the board and list what needs fixing before I order."
**Key rules:**
- Never edit the designer's PCB without a command; one board file is the PCB, variants archived.
- DRC by type; clearances; vias, test points and texts aligned on common rows / columns; equal edge distances.
- Current paths, Kelvin sense routing, hot loops; 3D render check; board images with designators hidden.

### 4. kicad-readme-release

**What it does:** writes the board README and prepares a clean public release.
**When it triggers:** preparing a README, publishing a design.
**Example:** "Prepare the board README for publishing and run the privacy scan."
**Key rules:**
- Function names, nominal values, one date format; every claim checked against the netlist.
- Table patterns for jumpers, test points, connector voltages, builds and BOM cost.
- Privacy scan of text, PDF text and metadata, image metadata; push only on the designer's typed word.

### 5. design-review-workflow (used by every step)

**What it does:** how Claude asks, waits and applies changes.
**When it triggers:** every design decision or file change in the steps above.
**Example:** "Give me the options for the input protection with your recommendation."
**Key rules:**
- Questions as option cards: now → alternative → risks in numbers → (a) / (b), one recommended, with a marked page.
- Show first; apply, commit or publish only on the designer's own typed OK.
- Back up before every change; report mistakes honestly.
- Long runs: a short status at least every 5 minutes (done / running / blockers), timeouts on long commands, a notification when you are needed.

### 6. kicad-system-design (system and board level)

**What it does:** the rules above the single page: system documents, board partition and links, and a generated check package.
**When it triggers:** starting a board or system, and before a schematic review is called done.
**Example:** "Is everything I asked for in the design?"
**Key rules:**
- The designer's diagram quoted verbatim in `system_spec.md`; `SYSTEM_DESIGN.md` with decision log and open risks.
- `tools/make_check.py` writes the requirements trace (netlist PASS / FAIL per instruction), rails, signals and parts diff.
- Board reviews by severity (🔴 / 🟠 / 🟡), datasheet checks that pass, worst-case thermal, questions.
- Module net naming, diff-pair net classes, PX4 connector order, per-pin 5 V filters, Ioff buffers against back-powering.
- The house drawing preset (validated board) is at the end of `kicad-schematic-design/conventions.md`.

## How to check it works

[validation/](validation/) has a fixed test prompt, the reference result a session with these skills
should produce (KiCad files, PDF, ERC report), a checklist to compare against, and how the skill text was
tuned from the first test run to the second.

## Notes

Built and used with KiCad 10 on Windows; adapt paths to your setup. These are process guides for
Claude Code, not KiCad plugins — they don't change KiCad itself.

> [!NOTE]
> **Design and AI use**
> The process was written by naspaw from real KiCad design sessions with Claude (Claude Opus and Claude
> Fable); every rule was checked in practice by naspaw. The example images are generic circuits drawn for
> this repository.

## License

Copyright © 2026 naspaw. Released under **CC BY-SA 3.0** ([LICENSE](LICENSE)).
