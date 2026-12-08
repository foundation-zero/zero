# The UI glossary

`zero-ui/GLOSSARY.md` holds the words users read: things, modes, states, actions and the apps'
names. It follows the repo's glossary format (see `zero-mqtt-graphql/GLOSSARY.md`) and is listed in
`GLOSSARY-MAP.md`. What a term means in the control domain is in `zero-thrs-control/GLOSSARY.md`;
link to it rather than repeat it.

## An entry

```markdown
**Switch valve**:
A valve that sends the flow one way or the other (positions A and B).
_Source_: <yard document and page, the zero-thrs-control glossary, or this glossary>
_Avoid_: 3-way valve, diverter valve
```

A deliberately chosen name adds a `_Decided_` line, and replaces the `_Source_`:

```markdown
_Decided_: replaces "<the other name>" (<its source>); <why>; agreed by <who>, <YYYY-MM>.
```

## Which source wins

When sources name one thing differently, the higher one wins:

1. **Decided**: a name chosen after debate with stakeholders. It beats every document, and only a
   reviewed PR to the glossary changes it. Never propose rewording it.
2. **`zero-thrs-control/GLOSSARY.md`**: modes and states (Automation mode, AMCS mode, Advisory
   mode, Control mode, Setpoint, Target).
3. **MQTT topic naming**: the functional names of devices. The `kind` and `name` columns of
   `zero-data/dbt/macros/marpower_device_metadata.csv` give each MQTT topic its functional name
   (`inverter`, `shore-converter`, `dc-dc-converter`); a brand (ESI, Brightloop) is not a function
   and appears only beside it, in a tooltip.
4. **Yard documents, P&IDs and tags**, through the zero-docs MCP tools: hardware the topics do not
   name.
5. **`zero-ui/GLOSSARY.md`** itself: everything else.

## Bootstrap or extend

1. **Collect candidates from the code.** Run `scripts/strings.mjs` over the apps in scope; gather
   the nouns for things, the mode and state words, and the action verbs, with every variant
   spelling of each (`Heat Exchanger` / `Heat exchanger` / `HEX`). Add the terms in
   `zero-thrs-control/GLOSSARY.md` and the vocabulary in
   `zero-thrs-control/docs/skills/thrs-module-manual`.
2. **Propose the list** to the user as a table: preferred term, *Avoid* variants, where each
   occurs, source. Every current UI name that differs from a higher source is a question, never a
   correction: *deliberate (Decided) or not?* Wait for the user's answers.
3. **Write the approved entries** into `zero-ui/GLOSSARY.md` (and its line in
   `GLOSSARY-MAP.md` when new).
4. **Check against the yard documents.** Search the zero-docs MCP tools for each hardware term and
   its tag (`search`, `find_devices`, `read_page`); some documents are in Dutch. Report each
   conflict with both names and the page citation, and ask again: Decided, or follow the document.
   Write the answers in.

Done when every term in the approved list has an entry with a source or a `_Decided_` line, and
every conflict found has the user's answer.
