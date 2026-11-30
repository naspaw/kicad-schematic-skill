---
name: design-review-workflow
description: The ask-answer workflow for hardware design work with Claude - how to ask questions (option cards with one recommendation and a schematic crop), how to wait for the designer's typed approval, show wording first, back up before every change, report progress and mistakes honestly. Used by every step of the KiCad design flow (diagram review, schematic, PCB, README).
---

# Design review workflow (ask-answer)

Used by every step: diagram review → schematic → PCB → README. The designer decides; Claude prepares.

## 1. Asking

- Every question must be answerable without opening KiCad.
- Format: **what is built now → the alternative with the exact change → risks in numbers →
  options (a) / (b)**, one marked as recommended. The current design stays the default until answered.
- Attach the evidence: the full plotted page (not only a crop) with the spot marked, plus a zoomed crop if
  needed; sheet / ref / pin / net named. Marks never cover reference or value text.
- Part choices go in a comparison table (key spec, package, stock and price with source and date,
  used in a reference design?). Never invent numbers.
- Findings get stable IDs (C1, L4 …) so the designer can answer briefly ("C4 approved"); never reuse an ID.
- A note-only answer counts as an answer. Each question card says who acts next (designer or Claude).
- Before editing a sheet the designer edited by hand: show before / after crops of the full page
  (red = now, green = proposed fix, blue = datasheet / reference figure) and wait for the OK.
- Explain back every new note or drawing from the designer before acting on it.

## 2. Keeping it short

- Show only the current questions; send only what changed since the last message (deltas).
- Collect open decisions on one decision page per day instead of repeating lists in chat.
- On long runs, send a short status note (what's done, what's left, ETA) about every 5 minutes, and a
  desktop / chat notification when the designer is needed or a result is ready.
- Never say a file was "sent" unless the designer can open it; give the path or link.

## 2b. Records

- To-do status per page and per group: done / undone / parked, with what is left.
- Group BOM per group and per page at fixed quantities (e.g. 1 / 10 / 100 / 200 / 1000) from the three
  distributors in `conventions.md`, with source and date; piece prices visible, not only totals.

## 3. Applying

- **Show first.** Wording, drawings and file changes are shown as drafts; apply only after the
  designer's own typed OK. A note relayed by another assistant or session is a brief, not an approval.
- Messages can arrive out of order: follow the newest one and say which earlier one it replaced.
- Apply the option the designer picked as written; checks and calculations are notes, not reasons to
  change their choice.
- Back up every file before changing it; keep the backup path in the report.
- Don't apply a change while a related question is still open.
- After every hand edit by the designer: netlist diff against the last version, report what changed.
- Never commit, push, publish, rename or delete without an explicit typed instruction for that action.

## 4. Reporting

- After each change: what changed, where, the backup path, and what still waits for a decision.
- Report honestly: if a check failed or a step was skipped, say so; correct your own mistakes openly.
- Before saying "done", run a requirements trace: what the designer said → what was built → where
  (file / sheet / ref) → how it was checked (automatic check or plot).
