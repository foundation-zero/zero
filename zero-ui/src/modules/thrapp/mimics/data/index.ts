import { sortBy } from "lodash";
import { markRaw } from "vue";
import { type LocationQuery } from "vue-router";
import { RegisteredTooltipContext, TooltipComponentContext } from "../../components/tooltip";
import { MimicComponentType } from "../../types";
import { isCustomField, isPlaceholderField, ModuleField } from "../providers";
import { ADSORPTION_MIMIC_DATA } from "./adsorption";
import { DC_MIMIC_DATA } from "./dc";
import { DHW_MIMIC_DATA } from "./dhw";
import { DRIVES_MIMIC_DATA } from "./drives";
import { PCM_MIMIC_DATA } from "./pcm";
import { PVT_MIMIC_DATA } from "./pvt";
import { THRUSTERS_MIMIC_DATA } from "./thrusters";

const MIMIC_DATA = {
  adsorption: ADSORPTION_MIMIC_DATA,
  dc: DC_MIMIC_DATA,
  dhw: DHW_MIMIC_DATA,
  drives: DRIVES_MIMIC_DATA,
  pcm: PCM_MIMIC_DATA,
  pvt: PVT_MIMIC_DATA,
  thrusters: THRUSTERS_MIMIC_DATA,
};

type MimicData = typeof MIMIC_DATA;

export type MimicDataModule = keyof MimicData;

type Digit = "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9";

type IsDigits<Text extends string> = Text extends `${Digit}${infer Rest}`
  ? Rest extends ""
    ? true
    : IsDigits<Rest>
  : false;

// The type-level form of `YARD_TAG_KEY`.
type IsYardTagKey<Key extends string> = Key extends `${infer Head}-${infer Tail}`
  ? IsDigits<Head> extends true
    ? IsYardTagKey<Tail>
    : false
  : IsDigits<Key>;

// A map built with `Object.fromEntries` has no literal keys to type its register keys with.
type ToRegisterField<Module extends string, Key extends string> = string extends Key
  ? string
  : Key extends string
    ? IsYardTagKey<Key> extends true
      ? Key
      : `${Module}:${Key}`
    : never;

type InstanceKey<
  Type extends MimicComponentType,
  Module extends MimicDataModule,
> = Type extends keyof MimicData[Module] ? Extract<keyof MimicData[Module][Type], string> : never;

/** The register keys of the components of `Type` in the mimic data of `Module`. */
export type ModuleRegisterField<
  Type extends MimicComponentType,
  Module extends MimicDataModule,
> = Module extends MimicDataModule ? ToRegisterField<Module, InstanceKey<Type, Module>> : never;

/** The register keys of the components of `Type`, over all mimic data modules. */
export type RegisterField<Type extends MimicComponentType = MimicComponentType> =
  ModuleRegisterField<Type, MimicDataModule>;

type ContextLookup<Type extends MimicComponentType> = {
  (registerField: RegisterField<Type>): RegisteredTooltipContext<Type>;
  <Module extends MimicDataModule>(
    registerField: ModuleRegisterField<Type, Module>,
    module: Module,
  ): RegisteredTooltipContext<Type>;
};

const YARD_TAG_KEY = /^\d+(-\d+)*$/;

const isYardTagKey = (key: string) => YARD_TAG_KEY.test(key);

const toRegisterField = (module: MimicDataModule, key: string) =>
  isYardTagKey(key) ? key : `${module}:${key}`;

// Spreading evaluates the getters, so the register holds plain objects only.
const toRegisteredContext = (
  module: MimicDataModule,
  type: MimicComponentType,
  key: string,
  context: TooltipComponentContext,
): RegisteredTooltipContext => {
  const { tooltip } = context;
  return markRaw({
    ...context,
    sensors: { ...context.sensors },
    controls: { ...context.controls },
    parameters: { ...context.parameters },
    controllerState: { ...context.controllerState },
    custom: { ...context.custom },
    tooltip:
      tooltip && isYardTagKey(key) ? { ...tooltip, yardTag: tooltip.yardTag ?? key } : tooltip,
    registerField: toRegisterField(module, key) as RegisterField,
    type,
    module,
  });
};

const MODULES = (Object.keys(MIMIC_DATA) as MimicDataModule[]).toSorted();

/** Every context of every mimic data module: those with a yard-tag key first, then by module. */
export const TOOLTIP_CONTEXTS: readonly RegisteredTooltipContext[] = sortBy(
  MODULES.flatMap((module) =>
    Object.entries(MIMIC_DATA[module]).flatMap(
      ([type, contexts]: [string, Record<string, TooltipComponentContext>]) =>
        Object.entries(contexts).map(([key, context]) =>
          toRegisteredContext(module, type as MimicComponentType, key, context),
        ),
    ),
  ),
  (context) => !isYardTagKey(context.registerField),
);

const indexContexts = (keyOf: (context: RegisteredTooltipContext) => string | undefined) => {
  const index = new Map<string, RegisteredTooltipContext[]>();
  TOOLTIP_CONTEXTS.forEach((context) => {
    const key = keyOf(context);
    if (key !== undefined) index.set(key, [...(index.get(key) ?? []), context]);
  });
  return index;
};

const contextKey = (type: string, registerField: string) => `${type} ${registerField}`;

const fieldKey = ([, module, fieldName]: ModuleField) => `${module}:${fieldName}`;

const isFindableField = (field?: ModuleField): field is ModuleField =>
  !!field && !isCustomField(field) && !isPlaceholderField(field);

const CONTEXTS_BY_KEY = indexContexts(({ type, registerField }) => contextKey(type, registerField));

const CONTEXTS_BY_FIELD = indexContexts(({ source }) =>
  isFindableField(source) ? fieldKey(source) : undefined,
);

const CONTEXTS_BY_YARD_TAG = indexContexts(({ tooltip }) => tooltip?.yardTag);

// Without a module, the first module holding the key (alphabetically) answers.
const lookUpTooltipContext = (type: string, registerField: string, module?: string) =>
  CONTEXTS_BY_KEY.get(contextKey(type, registerField))?.find(
    (context) => module === undefined || context.module === module,
  );

const requireTooltipContext = (type: string, registerField: string, module?: string) => {
  const context = lookUpTooltipContext(type, registerField, module);
  if (!context) {
    const where = module ? ` in the ${module} mimic data` : " in the mimic data";
    throw new Error(`No ${type} ${registerField}${where}`);
  }
  return context;
};

/**
 * Looks up the context of a component of `type` by its register key: its yard tag, or
 * `module:name` for a named component. A key held by several modules answers with the first
 * module's context (alphabetically), unless a module is passed.
 */
export function getTooltipContext<Type extends MimicComponentType>(
  type: Type,
): ContextLookup<Type> {
  return (registerField: string, module?: MimicDataModule) =>
    requireTooltipContext(type, registerField, module) as RegisteredTooltipContext<Type>;
}

/** Looks up the contexts of several components of `type`, keyed by their register keys. */
export function getTooltipContexts<
  Type extends MimicComponentType,
  const Field extends RegisterField<Type>,
>(type: Type, registerFields: readonly Field[]): Record<Field, RegisteredTooltipContext<Type>>;
export function getTooltipContexts<
  Type extends MimicComponentType,
  Module extends MimicDataModule,
  const Field extends ModuleRegisterField<Type, Module>,
>(
  type: Type,
  registerFields: readonly Field[],
  module: Module,
): Record<Field, RegisteredTooltipContext<Type>>;
export function getTooltipContexts<Type extends MimicComponentType>(
  type: Type,
  registerFields: readonly string[],
  module?: MimicDataModule,
) {
  return Object.fromEntries(
    registerFields.map((registerField) => [
      registerField,
      requireTooltipContext(type, registerField, module) as RegisteredTooltipContext<Type>,
    ]),
  );
}

/**
 * Finds the contexts whose source is `field` (same module and field name), or whose tooltip names
 * the yard tag `yardTag`. Contexts with a yard-tag key come first, then those of the field's own
 * module, then the other modules, alphabetically. Custom sources and placeholders are never found.
 */
export function findTooltipContext(fieldOrYardTag: ModuleField | string) {
  if (typeof fieldOrYardTag === "string") return CONTEXTS_BY_YARD_TAG.get(fieldOrYardTag) ?? [];
  if (!isFindableField(fieldOrYardTag)) return [];

  const [, fieldModule] = fieldOrYardTag;
  return sortBy(CONTEXTS_BY_FIELD.get(fieldKey(fieldOrYardTag)) ?? [], [
    ({ registerField }) => !isYardTagKey(registerField),
    ({ module }) => module !== fieldModule,
  ]);
}

/** The URL query that opens a context; it names the module only for a non-default context. */
export function toTooltipQuery({
  registerField,
  type,
  module,
}: {
  registerField: string;
  type: MimicComponentType;
  module: MimicDataModule;
}) {
  const isDefault = lookUpTooltipContext(type, registerField)?.module === module;
  return { tooltip: registerField, type, module: isDefault ? undefined : module };
}

const queryText = (value: LocationQuery[string] | undefined) =>
  typeof value === "string" ? value : undefined;

/** The context a URL query names (see `toTooltipQuery`), or `undefined` when it names none. */
export function fromTooltipQuery(query: LocationQuery) {
  const registerField = queryText(query.tooltip);
  const type = queryText(query.type);
  if (!registerField || !type || Array.isArray(query.module)) return undefined;

  return lookUpTooltipContext(type, registerField, queryText(query.module));
}
