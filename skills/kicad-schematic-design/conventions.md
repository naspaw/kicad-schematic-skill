# Project conventions (fill in once per project)

Copy this file to the project root as `conventions.md` and fill it in with the designer. Every skill
reads it first; where a value is empty, Claude asks the designer and writes the answer here. Values
below are the defaults the skill uses until the project says otherwise.

## Page
| Setting | Value |
|---|---|
| Page size | A3 (never changed afterwards; the worksheet / .wks is never edited) |
| Worksheet file | `<project>.kicad_wks` |
| Grid | 1.27 mm (50 mil) |
| First page shows | system block diagram + system design parameters (rails, currents, interfaces) |

## Text
| Item | Size | Style |
|---|---|---|
| Group title | 2.54 mm | bold, underlined (graphic line 0.25 mm, 0.6 mm under the baseline) |
| Group one-line note | 1.905 mm | bold italic |
| Note / parameter box text | 1.27 mm | normal |
| Warning box text | 1.27 mm | bold, `WARNING:` prefix, red |
| Reference / Value / Spec | 1.27 mm | normal |

## Group boxes and colours
| Function type | Fill (RGB, light) | Stroke |
|---|---|---|
| Power | 255 200 200 | 200 60 60 |
| USB / high speed | 200 220 255 | 60 100 200 |
| Ethernet | 210 245 210 | 60 150 60 |
| GPIO / low speed | 255 240 160 | 190 150 0 |
| Other | 255 229 191 | 150 120 80 |

Fill alpha 0.3 (semi-transparent). Stroke width 0.25 mm. Title = GROUP NAME (function) in the stroke
colour. Box margin around its content: 2.54 mm. Indicator LEDs, buttons and small parts: "Other".

## Component text
| Part kind | Visible fields | MPN |
|---|---|---|
| Plain R / C | Reference, Value with unit (`10kΩ`, `100nF`) | not on the sheet |
| Inductor, ferrite, IC, module, connector, transistor | Reference, Value (= MPN for ICs / connectors / modules) | required |
| Spec lines (tolerance, voltage, dielectric, power, size, Isat) | **ask the designer per project / group; record the answer below** | |

Spec lines shown in this project: `<to be answered>`

## Net naming
| Item | Pattern | Example |
|---|---|---|
| Net | `<V>_<type>_<name>_<detail>` | `3V3_I2C_SENSOR_SDA` |
| Power rail (power symbol value) | `<V>_<consumer>` or project style | `3V3_IO`, `5V_PERIPH` |
| Active low | lowercase `n` | `nRST` |
| Connector side after series part / ESD | `CN_` prefix or `_OUT` suffix | `UART2_TX_OUT` |
| Two names on one net | net-tie / short symbol where they meet | |

## Parts
| Rule | Value |
|---|---|
| ESD | 1-2 lines: single-channel bidirectional diodes; ≥ 3 lines: one 4-channel array type per board |
| FET voltage rating | Vds ≥ 2.2 × Vin max |
| Level shifters | multi-channel (8 ch) type, direction marked; fixed-direction buffers for one-way signals |
| External connector logic level | 3.3 V (no 1.8 V buses on connectors) |
| Connector designator | `CN` (or `J`) - one letter for the whole project |
| Preferred vendors (passives) | `<fill in>` |
| Distributors for BOM prices | `<three, e.g. LCSC / DigiKey / Mouser>` at 1 / 10 / 100 / 200 / 1000 |
| Third-party import library | one global library: `<path>` |

## Template pages
List the pages the designer drew by hand; they override the skill's defaults:
- `<sheet file>` - what it is the template for
