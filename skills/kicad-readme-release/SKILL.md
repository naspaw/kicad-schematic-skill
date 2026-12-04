---
name: kicad-readme-release
description: Write a hardware board README and prepare a clean public release of a KiCad project - wording rules, table patterns for jumpers, test points, connectors, builds and BOM cost, and a privacy scan of every file (text, PDF and image metadata) before anything is pushed. Use when preparing a board README or publishing a design.
---

# Board README and public release

Step 4 of the design flow (diagram review → schematic → PCB → **README**). Every wording change follows
`design-review-workflow`: show the exact text first, apply only after the designer's typed OK.

## 1. What gets published

- Decide with the designer what is public. A safe default: the board README, the schematic PDF,
  diagrams and board images. Not the KiCad sources, backups, notes or review files, unless asked.

## 2. Wording rules

- Function names, not designators ("input FET", "I/O expander pin 2"); keep only jumper and test-point
  silkscreen labels and short connector names.
- Nominal values (400 kHz, "about 9 V"); tolerance ranges only where they matter (voltage windows).
- One date format across the README (e.g. DD-MM-YYYY); history in a separate file, not the README.
- One "not a product / education only" statement inside the warning box, with the board warnings.
- Every claim checked against the netlist and datasheets: start-up state of each output, under-voltage
  start / stop, which parts are not fitted, real current limits.
- No private names, nicknames, emails, local paths or other-project names unless the designer asks.
- Written in the third person; no PCB / layout status in a public README.

## 3. Table patterns

- **Solder jumpers:** `Reference | Group | Where | Default | Bridged`; Reference with the board side on
  its own line (`JP3<br>(top)`), Group = the jumper's name, Where = a locator image only.
- **Test points:** `Test point | Task | How to use / trigger`; trigger points as actions
  ("pull to GND to switch the output off").
- **Connectors:** a "Voltage:" line under each connector heading (input range, bus level, output defaults).
- **Build options:** a small table `Build | Jumpers | Supplied by`, not bullets.
- **BOM cost:** grouped by function, part count per group, columns at a few quantities
  (e.g. @1 / @100 / @500 / @1000), board total, price source and date,
  "only placed components are included in the price". No stock remarks.

## 3b. Comparison page for release choices

When a release choice needs the designer's pick (what to publish, wording variants, image choices),
show one page with: the choice, the options side by side (before / after text or image), what changes in
the published files, and the risk (e.g. private data exposed, a claim that isn't verified). Recommended
option first; nothing published until the designer picks. Use `design-review-workflow`'s decision page
template.

## 4. Privacy scan before any publish (stop and report if anything is found)

- Grep every text file for emails, personal names (other than the license line), nicknames, local paths,
  user names, tokens / keys, private repo or project names, order / account information.
- No KiCad source, lock, backup or note files in the release folder unless intended.
- PDFs: extract the text and check it the same way; check the metadata (author, paths). Re-export the PDF
  from the current schematic if the schematic is newer - a stale PDF can carry old notes.
- Images: check PNG / JPEG metadata (XMP, EXIF); design tools may embed account IDs. Remove what the
  designer wants removed (keep e.g. an Author field if asked); verify the pixels are unchanged.
- Commit with the designer's no-reply address. Create the repository and push only after the designer
  has seen the README and the scan result and typed the agreed word (e.g. "push").

## 5. Checks before "done"

- [ ] README wording approved line by line.
- [ ] Scan clean (text, PDF text and metadata, image metadata).
- [ ] Repository created / pushed only on the typed word; links and images load on the hosting site.
