import { PLACEHOLDER } from "./placeholder.consts";
import type { Placeholder } from "./placeholder.types";

export const isPlaceholder = (value: unknown): value is Placeholder => value === PLACEHOLDER;
