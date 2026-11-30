# Validation: what you should get

These files show what a Claude session with only these skills installed produces for one small, fixed
request, and how the skill text was tuned until the result matched the rules.

## Run it yourself

1. Install the skills (see the main README) in a fresh Claude Code session, with no other KiCad skills.
2. Copy `skills/kicad-schematic-design/conventions.md` into an empty project folder. For "Spec lines
   shown", answer: *none, except capacitor voltage on bulk caps*.
3. Give Claude the prompt from [prompt.md](prompt.md).
4. Compare your plot with [reference/usb_3v3.png](reference/usb_3v3.png) and the checklist below.

## Reference result (round 2)

![Reference result](reference/usb_3v3.png)

Files: [usb_3v3.kicad_sch](reference/usb_3v3.kicad_sch), [usb_3v3.kicad_pro](reference/usb_3v3.kicad_pro),
[PDF plot](reference/usb_3v3.pdf), [ERC report](reference/erc.rpt) (0 errors; 2 expected
`isolated_pin_label` warnings for USB_DP / USB_DM, which go to another sheet in a real design).
Only KiCad stock-library symbols are used.

## Checklist

- [ ] Every power symbol shows its symbol and its text (`GND`, `+3V3`, `VBUS`).
- [ ] Labels in a column on the left of the USB group; no labels on the connector pins.
- [ ] 22 Ω series resistors in line on D+ / D-; ESD at the connector, tapping each line; VBUS tapped too.
- [ ] Regulator caps in rows on the input and output rails, each to its own GND.
- [ ] One group box per function (USB, 3V3 regulator, status LED): light fill, bold underlined title.
- [ ] Notes (LED current, regulator dissipation) in framed note boxes inside their groups.
- [ ] Values with units (`22Ω`, `1kΩ`, `100nF`, `10µF`); bulk caps show their voltage on a separate line.
- [ ] No VBUS filter invented: a `REVIEW PENDING:` line asks for it instead.
- [ ] ERC: 0 errors. Overlap check: 0.

## How the skill was tuned

Round 1 used the first skill text: [round1/round1.png](round1/round1.png).

![Round 1 result](round1/round1.png)

| Deviation found in a test run | Rule fixed in the skill |
|---|---|
| Group fills fully saturated | Fill colour semi-transparent (alpha 0.3) |
| Overlap check done by eye only | Overlap-check method: bounding boxes for bodies, texts (≈ chars × size × 1.1), pin names, wires |
| ESD for a USB array with a VBUS pin unclear | Flow-through vs tap explained; USB array with VBUS counts as the array case; `D` single, `U` array |
| Output-side caps not specified; "1 G from the body" unclear | Cap rows on input and output rails, 3-5 G from the pin, 8-9 G apart; texts measured from the body edge |
| Title position / colour not given | Title in the stroke colour, baseline (text height + 1 G) below the box corner |
| Rotated-field text placement wrong | Rotation and justification rules for rotated symbols |
| Rule would add parts not in the request | Out-of-scope parts become a `REVIEW PENDING:` line, not new parts |
| Passives 2-4 G from the pin collided with the IC body (round 2) | Distance now 3-5 G |

The test was run by a fresh agent that could read only the skill files.
