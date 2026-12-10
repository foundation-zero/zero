# Agents

## Codestyle

**[CODESTYLE.md](./CODESTYLE.md)** is the single source of truth for code conventions in this repo.

It covers:
- Python
- TypeScript/Vue
- Rust
- Tooling configuration

If you are an agent tasked with writing or modifying code, **read CODESTYLE.md first** and follow its conventions. Do not introduce patterns that contradict it.

## Design

**[DESIGN.md](./DESIGN.md)** holds the design rules for zero-ui: tokens, components, layout and
how data is shown. The Figma libraries are the source of truth; DESIGN.md translates them into code
names, and [zero-ui/GAPS.md](./zero-ui/GAPS.md) lists where the code doesn't match Figma yet.
[PRODUCT.md](./PRODUCT.md) says who uses the apps and where; an app with its own product
description (such as the Heat system, `zero-ui/src/modules/thrapp/PRODUCT.md`) is linked from it.
[COPY.md](./COPY.md) says how their text is written.

If you build or change UI in zero-ui, **read DESIGN.md first** and follow it. Break a rule only when
explicitly asked, and say which one in your reply and PR.

## Skills

Reusable task instructions live next to the code they describe, as a directory
holding a `SKILL.md` plus any scripts and references it needs:

- [zero-thrs-control/docs/skills/thrs-module-manual](./zero-thrs-control/docs/skills/thrs-module-manual)
  — write or refresh the functional description of a THRS control module,
  shown in the zero-ui Documentation tab and printed as a PDF for the crew.
- [zero-thrs-control/docs/skills/thrs-control](./zero-thrs-control/docs/skills/thrs-control)
  — change a THRS control module: Control modes, controllers, Parameters,
  alarms and closed-loop tests.
- [zero-ui/docs/skills/copywriting](./zero-ui/docs/skills/copywriting)
  — write or audit the text users read in zero-ui (labels, states, tooltips,
  errors) and keep the UI glossary; use whenever you add or change such text.
- [docs/skills/comment-review](./docs/skills/comment-review)
  — review a service's comments one at a time and remove, reword or code away
  those that restate the code, prop up a workaround or have gone stale.

A `SKILL.md` starts with a `description` saying when it applies. Read the ones
that match your task before you start; commands in them are written to run from
the service directory (`zero-thrs-control`, `zero-ui`), not from the repository root.

## Agent skills

### Issue tracker

Issues live in Jira project ZERO (foundationzero-team.atlassian.net), reached through the Atlassian MCP tools (setup in the same doc). See `docs/agents/issue-tracker.md`.

### Triage labels

Optional: the five default triage roles as plain Jira labels, only when triage is asked for. See `docs/agents/triage-labels.md`.

### Domain docs

Multi-context: `GLOSSARY-MAP.md` at the root points at per-service glossaries; system-wide ADRs live in `docs/adr/`, service-scoped ones in `<service>/docs/adr/`. See `docs/agents/domain.md`.
