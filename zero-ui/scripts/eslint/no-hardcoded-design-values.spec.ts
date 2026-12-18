import { RuleTester } from "eslint";
import { describe, it } from "vitest";
import vueParser from "vue-eslint-parser";
import rule from "./no-hardcoded-design-values.mjs";

RuleTester.describe = describe;
RuleTester.it = it;

const tester = new RuleTester({ languageOptions: { parser: vueParser } });
const vue = (template: string) => ({ code: `<template>${template}</template>`, filename: "a.vue" });
const error = { messageId: "hardcoded" };

tester.run("no-hardcoded-design-values", rule, {
  valid: [
    vue(`<div class="bg-muted text-muted-foreground border-border-subtle p-4 rounded-md" />`),
    vue(`<div class="data-[state=open]:animate-in [&_svg]:size-4 has-[>svg]:px-3" />`),
    vue(
      `<div class="grid-cols-[auto_1fr] h-[80vh] ml-[0.25em] top-[50%] transition-[color,box-shadow]" />`,
    ),
    vue(`<div class="h-[var(--reka-select-trigger-height)] rounded-[calc(var(--radius)-5px)]" />`),
    vue(`<a href="#top" />`),
    { code: `const id = "#section-2";` },
    { code: `const teak = "#766A5C";`, options: [{ allowedColors: ["#766a5c"] }] },
    { code: `const cls = "bg-destructive text-inverse-foreground";` },
  ],
  invalid: [
    { ...vue(`<div class="bg-[#3b82f6]" />`), errors: [error] },
    { ...vue(`<div class="p-[13px]" />`), errors: [error] },
    { ...vue(`<div class="md:text-[2rem]" />`), errors: [error] },
    { ...vue(`<div class="text-red-500" />`), errors: [error] },
    { ...vue(`<div class="bg-black/80" />`), errors: [error] },
    { ...vue(`<div class="fill-neutral-grey-500" />`), errors: [error] },
    { ...vue(`<path fill="#fff" />`), errors: [error] },
    { ...vue(`<div :class="ok ? 'bg-muted' : 'text-accent-a-500'" />`), errors: [error] },
    { code: `const color = "#7b9ce1";`, errors: [error] },
    {
      code: `const color = "#7b9ce1";`,
      options: [{ allowedColors: ["#766a5c"] }],
      errors: [error],
    },
    { code: "const c = `rgba(0, 0, 0, ${alpha})`;", errors: [error] },
    { code: `const c = "oklch(0.5 0.1 200)";`, errors: [error] },
  ],
});
