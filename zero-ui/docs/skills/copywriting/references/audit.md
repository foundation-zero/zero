# Audit report

## The table

One row per finding, ordered by app, then module, then file:

| # | Where | Current | Proposed | Rule | Reader |
|---|---|---|---|---|---|
| 1 | `thrapp/i18n/en.json:412` `thrapp.mimics.modeBadge.modes.dhw.filling.idle` | Not Filling | Not filling | copy-case | engineer |
| 2 | `thrsim/i18n/en.json:88` `thrs.labels.failedToSubmit` | Failed to submit | Values not sent. The simulation keeps its last values. Try again. | copy-error | engineer |
| 3 | `zero-thrs-control/…/dhw/control.py:1069` alarm | Tank 1 high temperature warning | *(backend)* … | copy-term | engineer |

- **#** is the row number the user approves by ("apply 1–12, not 7").
- **Where** is file:line plus the i18n key, or `hard-coded` / `generated` / `alarm` /
  `description`.
- **Proposed** stays empty with a question in its place when the right text depends on a fact
  only the user or the code owner knows; never guess one (`copy-fact`).
- Backend and generated rows are marked *(backend)*; they are never applied, only handed off.
- After the table: terms the glossary lacks or that conflict, as proposed glossary entries, and a
  coverage line: `Read 668 strings (604 i18n, 51 hard-coded, 13 generated); 41 findings; 9 backend.`

## The file

For a whole app, or more than about 30 findings, also write the report to
`zero-ui/.copy-review/<YYYY-MM-DD>-<scope>.md` (gitignored) with the same table, the coverage line
and the `strings.mjs --json` output beside it as `<YYYY-MM-DD>-<scope>.json`. Mark applied rows
*applied* and handed-off rows *handed off* in that file as the user approves them.
