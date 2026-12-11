import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { useFlowing, useFlowRate, usePumpOn, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/** Which stretches of the PCM circuit carry water, from its flows, its valves and its pump. */
export const usePcmFlows = () => {
  const pvtSupplies = useFlowing([
    getField(SensorComponentType.CalculatedFlow, "pvt", "pvtTotalFlow"),
  ]);
  const thrustersSupply = useFlowing([
    getField(SensorComponentType.Flow, "thrusters", "thrustersFlowRecovery"),
  ]);
  const producersSupply = computed(() => pvtSupplies.value || thrustersSupply.value);

  // The switch valves each sit in a single line, which they open on A.
  const chargingSupplyOpen = useValveOpen(
    getField(SensorComponentType.Valve, "pcm", "pcmSwitchChargingSupply"),
  );
  const dischargingOpen = useValveOpen(
    getField(SensorComponentType.Valve, "pcm", "pcmSwitchDischarging"),
  );
  const chargingReturnOpen = useValveOpen(
    getField(SensorComponentType.Valve, "pcm", "pcmSwitchChargingReturn"),
  );
  const consumersSwitchOpen = useValveOpen(
    getField(SensorComponentType.Valve, "pcm", "pcmSwitchConsumers"),
  );
  const pumpOn = usePumpOn(getField(ControlComponentType.Pump, "pcm", "pcmPump"));

  // Each battery module and each consumer has a flow sensor of its own, which shows its stretch:
  // its flow control valve can be open while no water passes it.
  const battery1 = useFlowing([getField(SensorComponentType.Flow, "pcm", "pcmFlowModule1")]);
  const battery2 = useFlowing([getField(SensorComponentType.Flow, "pcm", "pcmFlowModule2")]);
  const battery3 = useFlowing([getField(SensorComponentType.Flow, "pcm", "pcmFlowModule3")]);
  const battery4 = useFlowing([getField(SensorComponentType.Flow, "pcm", "pcmFlowModule4")]);
  const batteries = computed(
    () => battery1.value || battery2.value || battery3.value || battery4.value,
  );
  const batteries1To2 = computed(() => battery1.value || battery2.value);
  const batteries1To3 = computed(() => batteries1To2.value || battery3.value);
  const batteries3To4 = computed(() => battery3.value || battery4.value);
  const batteries2To4 = computed(() => battery2.value || batteries3To4.value);

  const dhw = useFlowing([getField(SensorComponentType.Flow, "consumers", "consumersFlowDhw")]);
  const adsorption = useFlowing([
    getField(SensorComponentType.Flow, "consumers", "consumersFlowAdsorption"),
  ]);
  const bypass = useFlowing([
    getField(SensorComponentType.Flow, "consumers", "consumersFlowBypass"),
  ]);
  const consumers = computed(() => dhw.value || adsorption.value || bypass.value);
  const pastDhw = computed(() => adsorption.value || bypass.value);

  // The batteries take water from the producers through 1190-01, or from the consumers' return
  // through 1066-01 and the pump.
  const toBatteries = computed(
    () => producersSupply.value && chargingSupplyOpen.value && batteries.value,
  );
  const recirculates = computed(() => dischargingOpen.value && pumpOn.value && batteries.value);

  // The batteries return to the producers through 1062-02; without it, their return rises through
  // check valve 1085-02 to the consumers.
  const batteriesToProducers = computed(() => batteries.value && chargingReturnOpen.value);
  const batteriesToConsumers = computed(
    () => batteries.value && !chargingReturnOpen.value && consumers.value,
  );
  const producersToConsumers = computed(
    () => producersSupply.value && consumersSwitchOpen.value && consumers.value,
  );
  // The batteries' return to the producers and the consumers' return to the pump share the line
  // below 1062-02.
  const sharedReturn = computed(() => batteriesToProducers.value || recirculates.value);

  const batteryFlows = [
    getField(SensorComponentType.Flow, "pcm", "pcmFlowModule1"),
    getField(SensorComponentType.Flow, "pcm", "pcmFlowModule2"),
    getField(SensorComponentType.Flow, "pcm", "pcmFlowModule3"),
    getField(SensorComponentType.Flow, "pcm", "pcmFlowModule4"),
  ];
  const consumerFlows = [
    getField(SensorComponentType.Flow, "consumers", "consumersFlowDhw"),
    getField(SensorComponentType.Flow, "consumers", "consumersFlowAdsorption"),
    getField(SensorComponentType.Flow, "consumers", "consumersFlowBypass"),
  ];
  const producerFlows = [
    getField(SensorComponentType.CalculatedFlow, "pvt", "pvtTotalFlow"),
    getField(SensorComponentType.Flow, "thrusters", "thrustersFlowRecovery"),
  ];
  const flowing = useFlowing([...batteryFlows, ...consumerFlows, ...producerFlows]);

  // The same water can pass the producers, the batteries and the consumers in turn, so the
  // circuit's rate is the largest of the three rather than their sum.
  const batteriesRate = useFlowRate(batteryFlows);
  const consumersRate = useFlowRate(consumerFlows);
  const producersRate = useFlowRate(producerFlows);
  const rate = computed(() =>
    Math.max(batteriesRate.value, consumersRate.value, producersRate.value),
  );

  // The circuit takes the colour of where the batteries' water comes from and goes to: charging
  // from the producers, boosting the producers' water to the consumers, supplying the consumers
  // from the batteries or the producers, or bypassed while the producers supply only the bypass.
  // Figma draws the batteries supplying the consumers in the filling colour; the legend's in-use
  // colour fits them, as it does the producers supplying the consumers.
  const colour = computed(() => {
    if (toBatteries.value) {
      return chargingReturnOpen.value ? "text-flows-heat-high" : "text-flows-heat-medium";
    }
    if (recirculates.value || dhw.value || adsorption.value) return "text-flows-use-high";
    return "text-flows-use-low";
  });

  return {
    flowing,
    rate,
    colour,
    pvtSupplies,
    thrustersSupply,
    producersSupply,
    toBatteries,
    recirculates,
    batteries,
    batteries2To4,
    batteries3To4,
    battery1,
    battery2,
    battery3,
    battery4,
    batteries1To2,
    batteries1To3,
    batteriesToProducers,
    sharedReturn,
    batteriesToConsumers,
    producersToConsumers,
    consumers,
    dhw,
    pastDhw,
    adsorption,
    bypass,
  };
};
