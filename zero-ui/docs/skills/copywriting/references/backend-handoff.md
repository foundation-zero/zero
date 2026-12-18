# Backend hand-off

Alarm texts (`@alarm("…")` in `zero-thrs-control/src/thrs/control/modules/*/control.py`) and
parameter descriptions (`description="…"` in `…/state.py`, copied into zero-ui's
`*.generated.ts`) belong to the backend developer. Tests, the alert forwarder and the AMCS may
match the text, so the developer decides which proposals to take. Agents never edit them.

1. **Collect** the backend rows of an audit (or of a write, when the new UI text sits beside a
   backend string that breaks a rule).
2. **Write a Claude Doc** with the Claude Docs connector, titled
   `Heat copy proposals for zero-thrs-control, <YYYY-MM-DD>`:
   - two lines on why: the crew reads these texts in the UI; [COPY.md](../../../../../COPY.md)
     holds the rules;
   - one table: file:line, kind (alarm / description), current, proposed, rule, why in one
     sentence;
   - a closing line asking the developer to comment *take* or *skip* per row.

   Without the connector, write the same content to
   `zero-ui/.copy-review/<YYYY-MM-DD>-backend.md` and say so.
3. **Offer a Jira issue.** Ask the user whether to create one in ZERO (see
   `docs/agents/issue-tracker.md`): title `Review copy proposals for Heat alarms and parameter
   descriptions`, body = one line plus the doc's link. Create it only after the user says yes,
   and give them both links.

Where the UI shows a backend parameter, its label comes from zero-ui's `en.json` and follows the
glossary; the backend name stays as it is and appears in the tooltip (`copy-explain`). Rewording
that UI label is a normal zero-ui change, not a hand-off.
