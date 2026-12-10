#!/usr/bin/env node
// Lists every user-facing string in a scope, with file:line, so an audit reads all of them. Run from
// zero-ui/:
//
//   node docs/skills/copywriting/scripts/strings.mjs src/modules/thrapp [more paths…]
//                                                    [--backend dhw,pvt] [--json]
//
// Three kinds of row:
//   i18n      a leaf of an i18n/en.json file under the paths, with its key
//   generated a string in a *.generated.ts file, copied from the backend by a script: its source
//             is backend text, so it is never edited here either
//   hardcoded a candidate hard-coded string in a .vue or .ts file: a text prop or attribute
//             (label, title, placeholder, description, tooltip, aria-label) or a template text node.
//             Candidates: read each in context; some are not user-facing.
//   backend   an @alarm text or a parameter description in zero-thrs-control's modules, for the
//             modules given with --backend (or "all"). Agents never edit these.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";

const args = process.argv.slice(2);
const option = (name) => {
  const index = args.indexOf(`--${name}`);
  return index === -1 ? undefined : args[index + 1];
};
const paths = args.filter((arg, index) => !arg.startsWith("--") && args[index - 1] !== "--backend");
if (!paths.length && !option("backend")) {
  console.error("usage: strings.mjs <path…> [--backend module,module|all] [--json]");
  process.exit(1);
}

const ZERO_UI = process.cwd();
const BACKEND_MODULES = resolve(ZERO_UI, "../zero-thrs-control/src/thrs/control/modules");
const rows = [];
const lineOf = (text, index) => text.slice(0, index).split("\n").length;

const walk = (path) =>
  statSync(path).isDirectory()
    ? readdirSync(path)
        .filter((name) => !["node_modules", "dist", "__generated__"].includes(name))
        .flatMap((name) => walk(join(path, name)))
    : [path];

// en.json is formatted one key per line, so the key path follows from the nesting; an array of
// strings gives one row per item, keyed by its index.
const readI18n = (file) => {
  const stack = [];
  readFileSync(file, "utf8")
    .split("\n")
    .forEach((line, index) => {
      const open = /^\s*"([^"]+)":\s*\{\s*$/.exec(line);
      const openArray = /^\s*"([^"]+)":\s*\[\s*$/.exec(line);
      const leaf = /^\s*"([^"]+)":\s*"((?:[^"\\]|\\.)*)",?\s*$/.exec(line);
      const item = /^\s*"((?:[^"\\]|\\.)*)",?\s*$/.exec(line);
      if (open) stack.push(open[1]);
      else if (openArray) stack.push(openArray[1], -1);
      else if (item && typeof stack.at(-1) === "number") {
        stack.push(stack.pop() + 1);
        rows.push({
          kind: "i18n",
          file,
          line: index + 1,
          key: stack.join("."),
          text: JSON.parse(`"${item[1]}"`),
        });
      } else if (/^\s*\],?\s*$/.test(line)) stack.splice(-2);
      else if (leaf)
        rows.push({
          kind: "i18n",
          file,
          line: index + 1,
          key: [...stack, leaf[1]].join("."),
          text: JSON.parse(`"${leaf[2]}"`),
        });
      else if (/^\s*\},?\s*$/.test(line)) stack.pop();
    });
};

const PROP =
  /\b(label|title|placeholder|description|tooltip|aria-label|ariaLabel)\s*[:=]\s*(["'`])([A-Z][^"'`\n]*[a-z][^"'`\n]*)\2/g;
const TEXT_NODE = />([^<>{}\n]*[A-Za-z]{2,}[^<>{}\n]*)</g;

const readSource = (file) => {
  const text = readFileSync(file, "utf8");
  const kind = file.endsWith(".generated.ts") ? "generated" : "hardcoded";
  for (const match of text.matchAll(PROP))
    rows.push({ kind, file, line: lineOf(text, match.index), key: match[1], text: match[3] });
  if (!file.endsWith(".vue")) return;
  const template = /<template>[\s\S]*<\/template>/.exec(text);
  if (!template) return;
  for (const match of template[0].matchAll(TEXT_NODE)) {
    const node = match[1].trim();
    if (node)
      rows.push({
        kind: "hardcoded",
        file,
        line: lineOf(text, template.index + match.index),
        key: "text",
        text: node,
      });
  }
};

// Python strings may be split over lines and concatenated; the first literal's line is reported
// and the parts are joined.
const PY_STRING = /(?:\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'))+/;
const readBackend = (file) => {
  const text = readFileSync(file, "utf8");
  for (const [pattern, key] of [
    [/@alarm\(\s*/g, "alarm"],
    [/\bdescription=\(?\s*/g, "description"],
  ])
    for (const match of text.matchAll(pattern)) {
      const start = match.index + match[0].length;
      const literal = PY_STRING.exec(text.slice(start));
      if (!literal || literal.index !== 0) continue;
      const parts = [...literal[0].matchAll(/"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'/g)];
      rows.push({
        kind: "backend",
        file,
        line: lineOf(text, start),
        key,
        text: parts.map((part) => part[1] ?? part[2]).join(""),
      });
    }
};

for (const path of paths)
  for (const file of walk(resolve(ZERO_UI, path))) {
    if (file.endsWith("/i18n/en.json")) readI18n(file);
    else if (/\.(vue|ts)$/.test(file) && !/\.(spec|test|d)\.ts$/.test(file)) readSource(file);
  }

const backend = option("backend");
if (backend)
  for (const module of backend === "all" ? readdirSync(BACKEND_MODULES) : backend.split(",")) {
    const dir = join(BACKEND_MODULES, module);
    for (const name of ["control.py", "state.py"])
      if (
        statSync(dir, { throwIfNoEntry: false }) &&
        statSync(join(dir, name), { throwIfNoEntry: false })
      )
        readBackend(join(dir, name));
  }

const display = rows.map((row) => ({ ...row, file: relative(ZERO_UI, row.file) }));
if (args.includes("--json")) console.log(JSON.stringify(display, null, 2));
else
  for (const row of display)
    console.log(`${row.kind}\t${row.file}:${row.line}\t${row.key}\t${row.text}`);
const count = (kind) => display.filter((row) => row.kind === kind).length;
console.error(
  `${display.length} strings: ${count("i18n")} i18n, ${count("hardcoded")} hard-coded candidates, ${count("generated")} generated, ${count("backend")} backend`,
);
