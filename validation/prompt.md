# Test prompt

Use with only these skills installed and a filled-in `conventions.md` (spec lines: none, except capacitor
voltage on bulk caps).

> Draw one small schematic sheet in a new KiCad project: a 3V3 linear regulator (e.g. AMS1117-3.3) from
> VBUS with input/output decoupling; a USB connector (generic or stock USB Micro/Type-C receptacle) with
> ESD protection on VBUS, D- and D+ and 22 ohm series resistors on D-/D+ toward an MCU (labels USB_DM /
> USB_DP at the left); and a status LED with its resistor on +3V3, with a short note about the LED
> current. Follow the kicad-schematic-design procedure, then plot it, run ERC and the overlap check.
