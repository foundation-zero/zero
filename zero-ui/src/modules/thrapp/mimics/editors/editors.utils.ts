import { inject, provide } from "vue";
import { injectFieldValueBounds } from "../providers/providers.utils";

export const provideMultiLineEditor = (value: boolean) => provide("multiLineEditor", value);
export const injectMultiLineEditor = () => inject<boolean>("multiLineEditor", false);

export type EditorRange = { min?: number; max?: number };

/**
 * The range thrs-control's Spec allows for the edited value, in the editor's unit. An exclusive
 * bound becomes the first step inside it.
 */
export const injectEditorRange = (
  step: number,
  toEditorUnit: (value: number) => number = (value) => value,
): EditorRange => {
  const bounds = injectFieldValueBounds();
  const inEditorUnit = (value?: number) => (value === undefined ? undefined : toEditorUnit(value));
  const exclusiveMinimum = inEditorUnit(bounds?.exclusiveMinimum);
  const exclusiveMaximum = inEditorUnit(bounds?.exclusiveMaximum);
  return {
    min:
      inEditorUnit(bounds?.minimum) ??
      (exclusiveMinimum === undefined ? undefined : exclusiveMinimum + step),
    max:
      inEditorUnit(bounds?.maximum) ??
      (exclusiveMaximum === undefined ? undefined : exclusiveMaximum - step),
  };
};
