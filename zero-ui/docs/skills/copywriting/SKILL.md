---
name: copywriting
description: >-
  Write or audit the copy users read in zero-ui: labels, buttons, states, tooltips, descriptions,
  empty states, errors and confirmations, in i18n/en.json or hard-coded in components. Use whenever
  you add or change user-facing text in zero-ui, when asked to write, review or audit copy or
  microcopy for an app, module or screen, when the Heat system UX review hands over copy findings, or
  when asked to build or extend the UI glossary. Also reviews (never edits) the alarm texts and
  parameter descriptions zero-thrs-control shows in the UI.
---

# Copywriting

Read [COPY.md](../../../../COPY.md) (the rules, each with a `copy-*` ID),
[zero-ui/GLOSSARY.md](../../../GLOSSARY.md) (the words) and the reader list in
[PRODUCT.md](../../../../PRODUCT.md) plus the app's own product description it links to (for the
Heat system, [thrapp/PRODUCT.md](../../../src/modules/thrapp/PRODUCT.md)) before writing a word. Commands run from `zero-ui/`.

Three branches; take the one that fits the request:

- **Write**: new or changed text for a feature you are building or were asked to word.
- **Audit**: review the copy of an app, module or screen and propose rewrites.
- **Glossary**: start or extend `zero-ui/GLOSSARY.md`, following
  [references/glossary.md](references/glossary.md). Run it first when the glossary does not exist
  yet and the task is an audit.

**Backend text** (alarm texts, parameter descriptions, and their copies in `*.generated.ts`) is
read and judged like any other string, but never edited: proposals for it go to the backend
developer through [references/backend-handoff.md](references/backend-handoff.md).

## Write

1. **Place it.** Find the module's `i18n/en.json` and the keys beside the new text; reuse their
   key layout. Grep the module for the same thing already worded elsewhere, so one thing keeps
   one name.
2. **Know the facts.** Read the code behind the text: what the button sends, when the state
   applies, what really happens on an error (`copy-fact`). Ask when the code does not settle it.
3. **Word it.** For each string, decide its reader (`copy-reader`), then write it from the
   glossary's terms. A term the glossary lacks: propose a glossary entry in the same change.
4. **Check it.** Every string passes every rule in COPY.md and DESIGN.md's *Data values*; a
   string that cannot pass one is named in your reply with the rule it breaks.
5. **Wire it.** Text goes into `en.json` with a stable key and is used through `t()`; a
   hard-coded string you reword moves into `en.json` too (`copy-i18n`), one you leave alone stays.
   Run `pnpm lint` and `pnpm typecheck`.

Done when every new or changed string is in `en.json`, passes every rule, and your reply lists
the strings with their keys.

## Audit

1. **List the strings.** `node docs/skills/copywriting/scripts/strings.mjs <path…> --backend <module|all>`
   lists every i18n string, hard-coded candidate, generated and backend string in scope with
   file:line. Save its output with `--json` into the report folder (step 4) when the scope is a
   whole app.
2. **Read each one in context.** Open the component that renders it: who sees it, next to what,
   in which state. Drop hard-coded candidates that are not user-facing.
3. **Judge each one** against every `copy-*` rule, DESIGN.md's *Data values* and the glossary.
   One finding per string, citing the first rule it breaks and naming the others; also flag the
   same thing worded two ways across the scope.
4. **Report** as [references/audit.md](references/audit.md) describes: the table in the chat, and
   for a whole app also the file in `zero-ui/.copy-review/`.
5. **Apply** only the rows the user approves, as in *Write* step 5. Backend rows go to the
   hand-off instead.

Done when every string the script listed has been read and either has a finding or passed, and
the report's coverage line says so in numbers.
