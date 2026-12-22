import { tScoped } from "@/modules/common/lib/utils";
import { getField, getMimicDataProvider } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import { computed, inject, provide, ref, Ref } from "vue";

const SHOWN_MODE = "DhwShownHeatpumpOnDemand";

/** Shares the mode the selector shows, which leads the saved one while a change is pending. */
export const provideDhwShownMode = () => {
  const shownOnDemand = ref<boolean>();
  provide(SHOWN_MODE, shownOnDemand);
  return shownOnDemand;
};

export const injectDhwShownMode = () => inject<Ref<boolean | undefined>>(SHOWN_MODE, ref());

/** The note that dims the parameters the selected DHW mode does not use. */
export const useDhwModeNotes = () => {
  const t = tScoped("thrapp.parameters.dhw.notes");
  const savedOnDemand = getMimicDataProvider().getParameter(
    getField(ParametersType.Enabled, "dhw", "heatpumpOnDemandEnabled"),
  );
  const shownOnDemand = injectDhwShownMode();
  const onDemand = computed(() => shownOnDemand.value ?? savedOnDemand.value);

  return {
    sequentialOnly: computed(() => (onDemand.value === true ? t("sequentialOnly") : undefined)),
    onDemandOnly: computed(() => (onDemand.value === false ? t("onDemandOnly") : undefined)),
  };
};
