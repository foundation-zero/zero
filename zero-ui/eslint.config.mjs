import pluginJs from "@eslint/js";
import vueConfigPrettier from "@vue/eslint-config-prettier";
import vueConfigTypescript from "@vue/eslint-config-typescript";
import oxlint from "eslint-plugin-oxlint";
import prettier from "eslint-plugin-prettier/recommended";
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
      ...vueConfigPrettier.rules,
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
      "src/modules/thrapp/mimics/data/**",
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
    ignores: ["node_modules", ".nuxt", ".output", "dist", ".vite", "docs/dist", "docs/.vitepress"],
  },
  // prettier
  prettier,
  // oxlint runs the rules in .oxlintrc.json; this turns them off in ESLint.
  ...(await oxlint.buildFromConfigFile(path.join(import.meta.dirname, ".oxlintrc.json"))),
  {
    // oxlint cannot see what a .vue template uses, so ESLint keeps this rule for .vue files.
    files: ["**/*.vue"],
    rules: {
      "@typescript-eslint/no-unused-vars": [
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
