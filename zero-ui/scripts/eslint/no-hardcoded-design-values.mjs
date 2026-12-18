// Enforces DESIGN.md's Semantic-Only Rule: colours come from semantic tokens and sizes from the
// Tailwind scale, never from hard-coded values.

const HEX = /(?:^|[\s"'`(,:=])(#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4}))(?=$|[\s"'`),;])/i;
const COLOR_FUNCTION = /\b(?:rgba?|hsla?|oklch|oklab|lab|lch|hwb)\(/i;

const TAILWIND_PALETTE =
  "slate|gray|zinc|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose";
const PRIMITIVE = "neutral-grey|neutral|brand-a|accent-[a-f]";
const COLOR_UTILITY =
  "bg|text|border(?:-[trblxy])?|ring|ring-offset|outline|fill|stroke|from|via|to|divide|decoration|shadow|accent|caret|placeholder";
const RAW_COLOR_CLASS = new RegExp(
  `^(?:${COLOR_UTILITY})-(?:(?:${TAILWIND_PALETTE}|${PRIMITIVE})-\\d{1,4}|white|black)(?:/\\d+)?$`,
);

// A utility with a fixed length or a colour as its arbitrary value (`p-[13px]`, `rounded-[4px]`,
// `text-[10px]`, `bg-[#fff]`). Relative and layout values (`%`, `em`, `vh`, `fr`, `calc()`,
// `var()`, grid templates, transition lists) are allowed. Arbitrary variants
// (`data-[state=open]:`, `[&_svg]:`) are stripped before this test.
const ARBITRARY_VALUE =
  /^!?-?[a-z][a-z0-9-]*-\[(?:-?\d*\.?\d+(?:px|rem)|#[0-9a-f]{3,8}|(?:rgba?|hsla?|oklch)\(.*\))\]$/i;

function utilityOf(token) {
  let depth = 0;
  let start = 0;
  for (let i = 0; i < token.length; i++) {
    const c = token[i];
    if (c === "[" || c === "(") depth++;
    else if (c === "]" || c === ")") depth--;
    else if (c === ":" && depth === 0) start = i + 1;
  }
  return token.slice(start);
}

function findProblem(text, allowedColors) {
  const hex = HEX.exec(text);
  if (hex && !allowedColors.includes(hex[1].toLowerCase())) return `the colour ${hex[1]}`;
  const fn = COLOR_FUNCTION.exec(text);
  if (fn) return `the colour function ${fn[0]}…)`;
  for (const token of text.split(/\s+/)) {
    if (!token) continue;
    const utility = utilityOf(token);
    if (RAW_COLOR_CLASS.test(utility)) return `the class ${token}`;
    if (ARBITRARY_VALUE.test(utility)) return `the arbitrary value ${token}`;
  }
  return null;
}

/** @type {import('eslint').Rule.RuleModule} */
export default {
  meta: {
    type: "suggestion",
    docs: {
      description:
        "Disallow hard-coded colours, Tailwind palette and primitive colour classes, and arbitrary values (DESIGN.md).",
    },
    schema: [
      {
        type: "object",
        properties: {
          // Hex colours that have no token on purpose.
          allowedColors: { type: "array", items: { type: "string" } },
        },
        additionalProperties: false,
      },
    ],
    messages: {
      hardcoded:
        "Use a semantic token or a scale step instead of {{what}}. See DESIGN.md › Colors and Layout; log a missing token in zero-ui/GAPS.md.",
    },
  },
  create(context) {
    const allowedColors = (context.options[0]?.allowedColors ?? []).map((c) => c.toLowerCase());
    const check = (node, text) => {
      if (typeof text !== "string") return;
      const what = findProblem(text, allowedColors);
      if (what) context.report({ node, messageId: "hardcoded", data: { what } });
    };
    const scriptVisitor = {
      Literal: (node) => check(node, node.value),
      TemplateElement: (node) => check(node, node.value.cooked),
    };
    const templateVisitor = {
      ...scriptVisitor,
      "VAttribute[directive=false] > VLiteral": (node) => check(node, node.value),
    };
    const services = context.sourceCode.parserServices;
    if (services?.defineTemplateBodyVisitor) {
      return services.defineTemplateBodyVisitor(templateVisitor, scriptVisitor);
    }
    return scriptVisitor;
  },
};
