# Copy: Zero UI

Rules for every word a user reads in zero-ui: labels, buttons, states, tooltips, descriptions, empty
states, errors and confirmations, in every app (the Heat system first). Written for agents and for the team.
Who the readers are is in [PRODUCT.md](PRODUCT.md); how values, units and the "THRS" name are
shown is in [DESIGN.md](DESIGN.md) (*Data values*, *Do's and Don'ts*), and applies here unchanged.
The words themselves are in [zero-ui/GLOSSARY.md](zero-ui/GLOSSARY.md).

To write or audit copy, use the
[copywriting skill](zero-ui/docs/skills/copywriting/SKILL.md). Each rule has an ID that findings
and reviews cite.

## Voice

**Calm, precise, discreet.** A technical core with a quiet premium finish, as befits a superyacht:
exact like a well-kept engine log, composed and unhurried like the yacht itself. The interface
states what is, in the fewest words that are still exact, and never performs: no enthusiasm, no
apology, no salesmanship. Terse is fine on a label; in a sentence, terse never turns curt.

It follows **marine industry practice** for operator messages: one term for one thing, always the
same (as in the IMO Standard Marine Communication Phrases); full words, not contractions; alerts
that lead with their priority and what is affected (as in the IMO alert management guidance). When
a choice of wording is open, the phrasing a ship's officer would expect on a bridge or engine-room
console wins.

It speaks to its readers in two registers:

- **Labels, values and states** speak to the **engineer**: short, technical, the number with its
  unit, the system's own terms.
- **Explanations** (tooltips, descriptions, empty states, errors, confirmations) also speak to the
  **owners' team**: they understand them without reading a P&ID. An explanation says what happened,
  what it means for the yacht and what to do. Where the code backs it, it also says what it means
  for comfort or energy: `Boosting from the heat pump, which uses less energy than the electric
  heater.`

Messages about configuration and connectivity speak to **IT**, and may name the setting or service
involved.

**Who is addressed.** The app reports on the yacht, not on the user: status is impersonal
(`No access to this page.`), and "you" appears only where the user has to act. Instructions are
plain imperatives (`Check the AMCS.`), never softened (`The AMCS may need checking.`) and never
padded with "please".

## Rules

### copy-reader: one reader per string

Write each string for one reader (above) and in their words. A label reads as the engineer's
shorthand; an explanation of the same thing reads as a sentence the owners' team follows.

### copy-term: the glossary's words

Use the glossary's preferred term for every thing, mode and state, and never one of its *Avoid*
terms. A term marked *Decided* is never reworded, also when a document names it otherwise. A word
the glossary lacks is added to it in the same change, not invented on the spot.

### copy-fact: true to the code

Every claim matches what the code and the plant do: read the component, the control module or the
API before writing what happens. When the behavior is unclear, ask; never write a plausible
consequence. "Not sent" is only written when the code shows it was not sent.

### copy-case: Title Case for names, sentence case for sentences

Title Case is the standard for everything that names something: app and page titles, tabs, section
and field labels, buttons, badges, states, modes and component names (`Supply Temperature`,
`Not Filling`, `Switch to Manual`, `Heat Exchanger`). Short words stay lowercase unless they come
first or last: a, an, the, and, but, or, nor, for, so, yet, as, at, by, in, of, on, to, up, via,
vs. Full sentences (explanations, tooltips, descriptions, empty states, errors, confirmations) are
sentence case. Acronyms, units and tags keep their own case: AMCS, PVT, DHW, L/min, `1091-01`. A
term the glossary marks with another case keeps it.

### copy-spelling: American English

American spelling (`color`, `authorized`, `optimize`, `labeled`). The UI is English only.

### copy-label: labels and buttons

- A field or section label is a noun phrase: `Supply Temperature`, `Tank Selection`.
- A button names its action as a verb and object: `Apply Setpoint`, `Switch to Manual`. Never
  `OK`, `Submit`, `Yes` or `Confirm` on their own.
- No trailing period on labels, buttons, titles, tabs and badges.

### copy-state: states and modes

A state is one or two words from the glossary (`Filling`, `Standby`, `Disabled`). Paired states are
written alike (`Filling` / `Not Filling`). Modes use the glossary's names, so the Automation mode
(`Automatic`, `Manual`) is never confused with the AMCS mode (always prefixed: `AMCS Manual`) or a
Control mode.

### copy-error: errors say what, so what, now what

An error names what failed, what that means for the plant, and the next step:
`Setpoint not sent. The pump keeps its last setpoint. Try again or check the connection.` Never
only `Failed to submit` or `Error`. A raw code or exception text may follow the sentence, never
replace it.

### copy-empty: empty states

An empty state says what would be shown here and how it gets here: `No fields selected. Select
fields in the list to show their values.`

### copy-tone: no performance

No `please`, `sorry`, `oops`, exclamation marks, `successfully`, `simply`, `just`, `easily`, jokes
or metaphors, and no contractions (`is not`, not `isn't`). A confirmation states the new fact:
`Automation mode set to manual.`

### copy-alert: alerts lead with priority and place

An alert or alarm text names what is affected and the condition, most specific first, in the
glossary's words, in Title Case: `Tank 1 Temperature High`, not
`Warning: high temperature detected`. Its priority
(alarm, warning, caution) is shown by the alert's own severity, not repeated as a word in the text.
The same condition is worded the same way on every component that can have it.

### copy-explain: explanations without a P&ID

An explanation names a component in words first, its tag after: `the switch valve (1091-01)`.
No code identifiers (`snake_case`, enum values) in UI text; a backend parameter's own name appears
only in its tooltip, so the engineer can match it with the manual. Expand an abbreviation the
owners' team would not know the first time it appears in an explanation.

### copy-short: one idea per sentence

Explanations are one idea per sentence, present tense, active voice, at most about 20 words per
sentence and three sentences per tooltip. Longer content belongs in the module's manual (the
Documentation tab).

### copy-punct: punctuation

Full sentences end with a period. In-progress states end with the ellipsis character: `Loading
alarms…`. Ranges use an en dash without spaces (`40–60 °C`). Quantities follow DESIGN.md
(*Units always*).

### copy-i18n: strings go through i18n

User-facing text lives in the module's `i18n/en.json`, not in components. Keys stay stable when the
text changes. Plurals use vue-i18n's `none | one | many` form, values use `{name}`, and a literal
`@`, `{`, `}` or `|` is escaped (`{'@'}`).

## Backend text

Alarm texts (`@alarm("…")`) and parameter descriptions (`description="…"`) in zero-thrs-control are
read by the crew in the UI and follow these rules too, but agents never edit them: proposed changes
go to the backend developer, as the copywriting skill describes.
