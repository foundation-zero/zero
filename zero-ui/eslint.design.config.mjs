import baseConfig from "./eslint.config.mjs";
import noHardcodedDesignValues from "./scripts/eslint/no-hardcoded-design-values.mjs";

// Advisory design lint (`pnpm lint:design`), kept out of `pnpm lint`, which fails on any warning: it
// reports hard-coded colours and sizes that DESIGN.md's Semantic-Only Rule forbids. CI runs it as a
// separate step, where the warnings don't fail the build.

/** @type {import('eslint').Linter.Config[]} */
export default [
  ...baseConfig,
  {
    // Mimics bind their colours through useStateColor, and tests may use literal values.
    files: ["src/**/*.{ts,vue}"],
    ignores: ["src/modules/thrapp/mimics/**", "src/**/*.spec.ts"],
    plugins: { zero: { rules: { "no-hardcoded-design-values": noHardcodedDesignValues } } },
    rules: { "zero/no-hardcoded-design-values": "warn" },
  },
  {
    // The teak deck of the boat in the heel gauge, which is drawn nowhere else.
    files: ["src/modules/conning/components/gauge/gauge.consts.ts"],
    rules: {
      "zero/no-hardcoded-design-values": ["warn", { allowedColors: ["#766A5C", "#998B79"] }],
    },
  },
];
