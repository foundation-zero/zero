import type { RegisteredTooltipContext } from "../../components/tooltip";
import type { MimicComponentType } from "../../types";
import type { MIMIC_DATA } from "./data.consts";

export type MimicData = typeof MIMIC_DATA;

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

export type ContextLookup<Type extends MimicComponentType> = {
  (registerField: RegisterField<Type>): RegisteredTooltipContext<Type>;
  <Module extends MimicDataModule>(
    registerField: ModuleRegisterField<Type, Module>,
    module: Module,
  ): RegisteredTooltipContext<Type>;
};
