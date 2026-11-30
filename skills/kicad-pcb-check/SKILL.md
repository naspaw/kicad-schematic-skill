---
name: kicad-pcb-check
description: Step-by-step KiCad PCB checks before ordering or publishing - DRC by type, clearances, alignment of vias, test points and texts, edge distances, current paths, copper, 3D renders and board images - always on a copy of the board. Use when asked to check, review or prepare a PCB, or to make board images.
---

# KiCad PCB check

Step 3 of the design flow (diagram review → schematic → **PCB** → README). How to ask and wait for
approval is in `design-review-workflow`.

## 1. Ground rules

- **Never edit the designer's PCB without a command.** Work on a copy; propose changes with images.
- One board file is THE PCB (e.g. the routed one). Placement / routing variants go zipped into
  `archive/`; renaming or replacing a board file needs the designer's typed OK and KiCad closed.
- Back up the board before any change you were asked to make.

## 2. Check steps

1. **DRC** with `kicad-cli pcb drc` (JSON output). Report by type: unconnected items, clearance,
   courtyard, edge clearance, silk, mask bridges, vias in pads. Unconnected items first.
2. **Clearances** for high-voltage nets against the board's voltage (IPC-2221 for the layer and coating);
   edge and mounting-hole keep-outs; courtyard spacing for assembly.
3. **Alignment:** vias, test points and texts on common rows and columns across the board;
   mounting holes and edge parts at equal distances from the edges; connectors inside the outline.
4. **Current paths:** copper width and weight per net class, shunt resistors with Kelvin sense routing,
   switching hot loops short, stitching vias that don't touch inner-layer tracks, no isolated copper islands.
5. **Fine pitch:** every pin of fine-pitch ICs actually connected on the final layout.
6. **3D render** top and bottom (`kicad-cli pcb render`); check models present and parts on the right side.
   Use exact manufacturer 3D models, never self-drawn ones. When the designer reselects parts, compare
   the new footprints with the old ones; never overwrite the designer's footprints.
7. **Copper:** parallel pours on outer layers are allowed to share current, but not on the inner GND plane.
   Differential-pair impedance from the design guide and the fab's stack-up.

## 2b. Reporting PCB issues

- One topic per issue page: 2D layer crops + 3D close-ups, before / after, the measured value and the rule.

## 3. Board images for documentation

- Exported board images hide reference designators unless the designer wants them.
- Jumper / test-point locator images: crop a board-side render to roughly a third to half of the board,
  clamped so a board edge and landmarks (holes, connectors) show, with a red ring on the item; same
  size for all crops.
- Strip image metadata before anything is published (see `kicad-readme-release`).

## 4. 3D viewer troubleshooting (KiCad on Windows)

- Window opens off-screen or behind the editor: bring it forward from the taskbar; reset its position in
  `%APPDATA%\kicad\<version>\3d_viewer.json` (back the file up first).
- Blank or slow view: set the KiCad executables to the high-performance GPU in Windows graphics
  settings, lower anti-aliasing, clear the 3D cache.

## 5. Checks before "done"

- [ ] DRC run on the current board; results by type.
- [ ] Clearance, alignment, edge-distance and current-path findings listed with images.
- [ ] No change made to the designer's board without a command.
