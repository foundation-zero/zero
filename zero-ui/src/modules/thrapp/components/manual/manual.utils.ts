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

export const parameterAnchor = (name: string) => `parameter-${name}`;

/** Links every mention of a parameter to its row in the tuning tables. */
export const linkParameters = (root: HTMLElement) => {
  const rows = root.querySelectorAll<HTMLElement>("table.parameters td:first-child > code");
  const names = new Set([...rows].map((code) => code.textContent!.trim()));
  rows.forEach((code) => (code.id = parameterAnchor(code.textContent!.trim())));

  root.querySelectorAll<HTMLElement>("code").forEach((code) => {
    const name = code.textContent!.trim();
    if (!names.has(name) || code.id || code.closest("a")) return;
    const link = document.createElement("a");
    link.href = `#${parameterAnchor(name)}`;
    code.replaceWith(link);
    link.append(code);
  });
};
