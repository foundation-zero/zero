import { type Component, type Ref } from "vue";
import { MimicDataModule, RegisterField } from "../../mimics/data";
import { ModuleField } from "../../mimics/providers";
import { MimicComponentType } from "../../types";
import { ExtractComponentFields } from "../../types/fields";

export type TooltipContent = {
  title: string;
  yardTag?: string;
  componentType?: string;
  technicalName?: string;
  mqttTopic?: string;
};

export type TooltipComponentContext<Type extends MimicComponentType = MimicComponentType> = {
  tooltip?: TooltipContent;
  registerField?: RegisterField<Type>;
  type?: Type;
  module?: MimicDataModule;
} & ExtractComponentFields<Type>;

/** A context as the register holds it: with its register key, its type and its data module. */
export type RegisteredTooltipContext<Type extends MimicComponentType = MimicComponentType> =
  TooltipComponentContext<Type> & {
    registerField: RegisterField<Type>;
    type: Type;
    module: MimicDataModule;
  };

export type TooltipContext = {
  data: Ref<TooltipComponentContext | null>;
  component: Ref<Component | null>;
  title: Ref<string | null>;
  dialog: Ref<Component | null>;
  disabled?: boolean;
  setTooltip: <Type extends MimicComponentType>(
    context: TooltipComponentContext<Type>,
    component?: Component,
  ) => void;
  setDialog(component: Component): void;
  closeDialog(): void;
  findTooltipContext: (fieldOrYardTag: ModuleField | string) => RegisteredTooltipContext[];
  getData: <Type extends MimicComponentType>() => TooltipComponentContext<Type> | null;
  clear(): void;
};
