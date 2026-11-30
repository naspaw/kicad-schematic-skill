---
name: diagram-review
description: Read a block diagram, power tree, current-flow drawing or hand sketch of a KiCad project and validate it against the schematic, netlist and datasheets - explain back what it shows first, then report every mismatch with sheet, reference and net. Use when the designer shares a system diagram or asks whether a drawing matches the design.
---

# Diagram review

Step 1 of the design flow (**diagram review** → schematic → PCB → README). How to ask and wait for
approval is in `design-review-workflow`.

## 1. Explain back first

- Describe the diagram in your own words: blocks, power path, control signals, what each arrow means,
  colour legend. Ask the designer to confirm before judging anything.
- Note what the diagram does not show (missing blocks, unlabelled arrows) as questions, not errors.

## 2. Validate against the design

- Export a fresh netlist (`kicad-cli sch export netlist`) from the current schematic; never trust an old one.
- For every block: find the parts (sheet / ref) and check the part type matches the label
  (a block called "buck" must be a switching regulator, not an LDO).
- For every arrow: trace the net in the netlist - source pin, destination pin, anything in between
  (series parts, switches, jumpers, DNP parts).
- Enables and defaults: follow each enable / control net to its pull-up or pull-down and to whatever
  drives it at power-up (e.g. an I/O expander's pins start as inputs). State the start-up state of every
  output: on by itself, or waiting for a command.
- Values: check thresholds, voltages and timings against datasheets and divider values (turn-on / turn-off
  levels with tolerance, comparator windows, RC timers). Use nominal values in the report, ranges where they matter.
- Protection claims: check what a block really does (a voltage-window switch is not a current limit).

## 3. Report

- One finding per mismatch: what the diagram says → what the schematic has (sheet / ref / net / pin)
  → proposed text fix. Severity: won't work · differs · check · optional.
- Propose text or label fixes only; never redraw the designer's diagram.
- Issue diagrams you draw yourself use one style: input → controller group → output; red = power path,
  black = control, yellow = solder point / jumper; a legend on every drawing.

## 4. Checks before "done"

- [ ] Every block and arrow traced to sheet / ref / net.
- [ ] Start-up state given for every output.
- [ ] Every number checked against a datasheet or the netlist.
- [ ] Findings sent; nothing edited without the typed OK.
