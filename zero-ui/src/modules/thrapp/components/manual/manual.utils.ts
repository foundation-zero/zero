import { MODE_COLORS, ModeBadgeMode } from "@/modules/thrapp/mimics/components/mode-badge";
import { ManualSection, ManualStamp } from "./manual.types";

// The diagram's Mermaid source; zero-thrs-control renders it to the SVG shown in its place.
const MERMAID_BLOCK = /<pre class="mermaid">[\s\S]*?<\/pre>/;

export const paintModes = (root: HTMLElement) => {
  root.querySelectorAll<HTMLElement>("[data-mode]").forEach((badge) => {
    badge.style.backgroundColor = MODE_COLORS[badge.dataset.mode as ModeBadgeMode] ?? "";
  });
  Object.entries(MODE_COLORS).forEach(([mode, color]) =>
    root.querySelectorAll<SVGElement>(`.node.${mode} rect`).forEach((state) => {
      state.style.stroke = color;
      state.style.strokeWidth = "2px";
    }),
  );
};

export const withDiagram = (html: string, svg: string) => html.replace(MERMAID_BLOCK, () => svg);

type Load = () => Promise<string>;

// A manual for a module without a state machine has no diagram.
export const loadManual = async (loadHtml: Load, loadDiagram?: Load) => {
  const [html, diagram] = await Promise.all([loadHtml(), loadDiagram?.()]);
  return diagram === undefined ? html : withDiagram(html, diagram);
};

// Mirrors the stamp manual_version.py writes:
// <p class="version" data-module="pvt" data-facts="1e42533">Control version 1e42533 · 2026-11-04</p>
const STAMP = /data-facts="(?<version>[^"]+)"[^>]*>[^<]*·\s*(?<issued>\d{4}-\d{2}-\d{2})/;

export const readManualStamp = (html: string): ManualStamp | undefined => {
  const groups = STAMP.exec(html)?.groups;
  return groups ? { version: groups.version, issued: groups.issued } : undefined;
};

const slug = (text: string) =>
  text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

/** The manual's sections, giving each heading an id to link to. */
export const outlineManual = (root: HTMLElement): Array<ManualSection> =>
  [...root.querySelectorAll<HTMLHeadingElement>("h2")].map((heading) => {
    const title = heading.textContent?.trim() ?? "";
    heading.id ||= slug(title);
    return { id: heading.id, title };
  });

/** The control's name for a parameter the manual names as the Python does: `tank1_enabled` is `tank1Enabled`. */
export const parameterField = (name: string) =>
  name.replace(/_([a-z0-9])/g, (_, next: string) => next.toUpperCase());

/** The parameters a manual documents: the names in the first column of its tuning tables. */
export const manualParameters = (root: ParentNode) =>
  [...root.querySelectorAll("table.parameters td:first-child > code")].map((code) =>
    code.textContent!.trim(),
  );

/**
 * Links every mention of a parameter, in the text and in the tuning tables, to
 * `href(field)`. A parameter is a name listed in the first column of a tuning table.
 */
export const linkParameters = (root: HTMLElement, href: (field: string) => string) => {
  const names = new Set(manualParameters(root));

  root.querySelectorAll<HTMLElement>("code").forEach((code) => {
    const name = code.textContent!.trim();
    if (!names.has(name) || code.closest("a")) return;
    const link = document.createElement("a");
    link.href = href(parameterField(name));
    code.replaceWith(link);
    link.append(code);
  });
};

// Every Controls page's source, read only when a manual is checked.
const CONTROLS_SOURCES = import.meta.glob<string>("../../parameters/modules/*/**/*.vue", {
  query: "?raw",
  import: "default",
});
// A field is named in a Controls page as a string: getField(…, "pvt", "warmupTemperature").
const QUOTED_NAME = /["'`]([a-z][A-Za-z0-9]*)["'`]/g;

/** The fields a module's Controls page shows, or undefined when the module has none. */
export const controlsFields = async (module: string) => {
  const loads = Object.entries(CONTROLS_SOURCES)
    .filter(([path]) => path.includes(`/parameters/modules/${module}/`))
    .map(([, load]) => load());
  if (loads.length === 0) return undefined;
  const sources = await Promise.all(loads);
  return new Set(
    sources.flatMap((source) => [...source.matchAll(QUOTED_NAME)].map(([, name]) => name)),
  );
};

/**
 * The manual's parameters its module's Controls page has no row for, whose links
 * would select nothing, each as a problem to fix. Empty when there is none.
 */
export const checkManual = async (html: string, module: string): Promise<Array<string>> => {
  const fragment = document.createElement("template");
  fragment.innerHTML = html;
  const root = fragment.content;

  const fields = await controlsFields(module);
  const unlinked = fields
    ? manualParameters(root).filter((name) => !fields.has(parameterField(name)))
    : [];
  return [...new Set(unlinked)].map(
    (name) =>
      `${name} has no row on the ${module} Controls page, so its link would select nothing. ` +
      "Check the name against the control, or add the parameter to the Controls page.",
  );
};
