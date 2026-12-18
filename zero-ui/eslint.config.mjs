import pluginJs from "@eslint/js";
import vueConfigTypescript from "@vue/eslint-config-typescript";
import prettier from "eslint-config-prettier/flat";
import oxlint from "eslint-plugin-oxlint";
import unusedImports from "eslint-plugin-unused-imports";
import pluginVue from "eslint-plugin-vue";
import globals from "globals";
import path from "node:path";
import tseslint from "typescript-eslint";

/** @type {import('eslint').Linter.Config[]} */
export default [
  {
    languageOptions: {
      globals: { ...globals.browser, ...globals.node },
    },
  },
  pluginJs.configs.recommended,
  {
    rules: {
      "no-undef": "off",
    },
  },
  ...tseslint.configs.recommended,
  ...pluginVue.configs["flat/recommended"],
  {
    files: ["**/*.{js,mjs,cjs,ts,vue}"],
    languageOptions: {
      parserOptions: { parser: tseslint.parser },
    },
  },
  {
    rules: {
      ...vueConfigTypescript.rules,
      "vue/multi-word-component-names": "off",
      "vue/require-default-prop": "off",
      "@typescript-eslint/no-require-imports": "off",
    },
  },
  {
    // Barrel files only re-export, so they need no test coverage. Generated shadcn components, the
    // mimic data aggregates and route records (excluded from coverage as a whole) are exempt.
    files: ["src/**/index.ts"],
    ignores: [
      "src/components/ui/**",
      "src/modules/thrapp/mimics/data/*/**",
      "src/modules/**/router/**",
    ],
    rules: {
      "no-restricted-syntax": [
        "warn",
        {
          selector: "Program > :not(ExportNamedDeclaration[source], ExportAllDeclaration)",
          message:
            "Barrel files may only re-export. Move types to {name}.types.ts, constants to {name}.consts.ts and logic to {name}.utils.ts.",
        },
      ],
    },
  },
  {
    // The GraphQL codegen output starts with an eslint-disable it doesn't need.
    files: ["src/modules/domestic/gql/**"],
    linterOptions: { reportUnusedDisableDirectives: "off" },
  },
  {
    ignores: ["node_modules", ".nuxt", ".output", "dist", ".vite", "docs/dist", "docs/.vitepress"],
  },
  // oxfmt formats the code; this turns off the rules that would fight it.
  prettier,
  // oxlint runs the rules in .oxlintrc.json; this turns them off in ESLint.
  ...(await oxlint.buildFromConfigFile(path.join(import.meta.dirname, ".oxlintrc.json"))),
  {
    // oxlint cannot see what a .vue template uses, so ESLint checks unused imports and variables in
    // .vue files, and removes the unused imports on --fix.
    files: ["**/*.vue"],
    plugins: { "unused-imports": unusedImports },
    rules: {
      "@typescript-eslint/no-unused-vars": "off",
      "unused-imports/no-unused-imports": "warn",
      "unused-imports/no-unused-vars": [
        "warn",
        {
          argsIgnorePattern: "^_",
          varsIgnorePattern: "^_",
          caughtErrorsIgnorePattern: "^_",
        },
      ],
    },
  },
];
