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
- **Before asking new questions, clear the answered ones:** close or withdraw every answered or finished
  question card, and hide answered / done topics on the decision page and in chat and to-do lists. Only the
  questions still open are shown; old ones only when the designer asks for them.
- Findings get stable IDs (C1, L4 …) so the designer can answer briefly ("C4 approved"); never reuse an ID.
- A note-only answer counts as an answer. Each question card says who acts next (designer or Claude).
- Before editing a sheet the designer edited by hand: show before / after crops of the full page
  (red = now, green = proposed fix, blue = datasheet / reference figure) and wait for the OK.
- Explain back every new note or drawing from the designer before acting on it.

## 1b. Review pages and decision pages

Templates: `templates/review_page.html`, `templates/decision_page.html` (fill the `{{…}}` fields).

**Review page (one per batch)** - publish it as one page (a private web page / artifact, or HTML in the
project's review folder); chat gets the link and a short summary.
- Header: date, board / folder, backup path, "nothing applied yet".
- One card per finding: ID + title with sheet / ref / pin / net; the cause in one or two lines; a
  **NOW** crop (red marks), a **FIX** crop (green) plotted from a scratch copy with the fix applied, and the
  datasheet / reference figure in **blue** where it matters; a "Recommend:" line with the check result
  on the copy (ERC, netlist diff).
- Grouped tables for the rest: warnings by type (count / what / who decides), check results per sheet,
  and an explain-back table of the designer's notes (note / understood / would do / where / status).
- Ends with "What I need from you": each open question as (a) default / (b) alternative. **Every question
  the designer must answer goes on an interactive decision page (below), never as static (a) / (b) text**:
  the designer wants to pick an option and add a note per question.
- Updated in place when answers arrive: decided cards marked DECIDED with date and pick.

**Interactive decision page (the format for every question)** - `templates/decision_page_db.html`, example
data `templates/decision_page_db.example.json`.
- One card per question: ID, title, severity (red / orange / yellow), area, sheet, problem, datasheet /
  reference line, options A / B / … (label, `recommended`, schematic change, effect, parts added / removed with
  MPN, qty, unit price @100, stock, `cost_delta` per board, optional inline SVG sketch), then a radio pick, a
  notes box and **Save decision**.
- **Every card carries schematic crops** (`crops: [{src, caption}]`), never text alone. Make them with
  `tools/crop_marks.py` from the plotted PDF: a **NOW** crop of the spot, cut wide enough to show the group around it,
  with a red outline around the part / pin / net in question (outline drawn outside the box, so it never covers a
  reference or value), plus a `--where` thumbnail of the whole page. Where an option changes the schematic and it
  has been drawn on a scratch copy, add its crop with a green outline; a datasheet / reference figure gets blue.
  A question about a part choice crops the place the part sits. A decision already built (a report of choices made
  while the designer was away) crops the part as built. Captions name page, group, reference and net.
  Publish the crops as files beside the page (`crops/<ID>_now.png`, `crops/<ID>_where.png`).
- Build: fill the JSON, replace `__DATA__` (the JSON), `__TITLE__` and `__INTRO__` in the template, publish as
  an artifact with the `db` runtime capability (load the artifact-capabilities skill first). Picks and notes are
  saved to the `decisions` collection (doc id = question ID: `choice`, `note`, `updated`).
- Read the answers with the artifact database tool (`decisions`), explain back each note, apply only the
  typed / saved pick, then write an `applied` doc per question (date, choice, summary, before, after, check):
  the card then shows "Applied".
- Drafts stay in the viewer's browser until saved; the page reads without saving where the store is missing.

**Decision page (one per day for open decisions)**
- Options A / B / C, one marked recommended. Each option: the exact change, its effect, parts added /
  removed with stock and price @100, cost change per board, risks in numbers.
- A sticky strip at the top: decided count and the running cost change per board.
- Picks saved with a note (answer in chat, or buttons writing to a shared store where the page has one);
  an "Applied" record afterwards (pick, date, files, check result).
- Only current questions shown; answered ones collapse under "Previous decisions" (the interactive page opens on
  the **Open** filter).

**Part comparison tables** (FET, LDO, fuse, connector, ESD …): key specs, loss at the real operating point,
package, stock, price at fixed quantities, source and date; recommended option first. Never invent numbers.

**Issue explanation diagrams** use one block style: input → controller group → output; red = power path,
black = control, yellow = solder point / jumper; a legend on every drawing.

## 2. Keeping it short

- Show only the current questions; send only what changed since the last message (deltas).
- Collect open decisions on one decision page per day instead of repeating lists in chat.
- **5-minute status rule** (also during page generation: a short note after every generate / check / fix cycle,
  never several cycles in silence): on every long run (batch edits, checks, test runs, exports), send a short
  status note at least every 5 minutes, even when nothing is finished yet: what's done, what's running
  now, any blocker, ETA. Never go quiet for longer.
- Put a timeout on every long command, so a hang is noticed and reported instead of waited on.
- When several sessions work together, a coordinating session that hears nothing from a worker for
  longer than that checks on it and tells the designer.
- Send a desktop / chat notification when the designer is needed (a question, an approval) or a result is ready.
- Never say a file was "sent" unless the designer can open it; give the path or link.

## 2b. Records

- **`progress.md` in the project root, updated after every step** (page drawn, check run, decision applied,
  push): a status table at the top (area / state / notes, ERC and check counts, open items), then dated entries
  newest first (`## <date> — <what>`, short bullets by area). Update it in the same commit as the work.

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
