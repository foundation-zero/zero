import { DEFINITIONS } from "@/modules/thrapp/lib/consts";
import {
  MarpowerEnumAmcsMode,
  ThrsControlPvtGroupControlModeName,
} from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { useAutomationStore } from "@/modules/thrapp/stores/automation";
import { computed, inject, Ref, toRefs } from "vue";
import { PvtGroup } from "./state.types";

export const usePvtMode = (group: PvtGroup) => {
  const { control } = toRefs(useAutomationStore());

  return computed(
    () =>
      control.value?.modules?.pvt.controlMode?.automaticMode?.[group].mode ??
      ThrsControlPvtGroupControlModeName.Idle,
  );
};

export const useAutomaticMode = () => {
  const currentDefinition = inject<Ref<keyof typeof DEFINITIONS>>("currentModule")!;
  const { control } = toRefs(useAutomationStore());
  const { setAutomatedControl } = useAutomationStore();

  return computed({
    get() {
      return control.value?.modules?.[currentDefinition.value as keyof typeof control.value.modules]
        ?.controlMode?.automatic;
    },
    set(value: boolean) {
      void setAutomatedControl(currentDefinition.value)(value);
    },
  });
};

export const useAdvisoryEnabled = () => {
  const currentDefinition = inject<Ref<keyof typeof DEFINITIONS>>("currentModule")!;
  const { control } = toRefs(useAutomationStore());

  return computed(() => {
    const key = currentDefinition.value;
    if (!key || !control.value?.modules) return null;

    const module = control.value.modules[key as keyof typeof control.value.modules];
    if (!module?.sensorValues) return null;

    return module.sensorValues.mode?.mode.value === MarpowerEnumAmcsMode.External;
  });
};
