<script setup lang="ts">
import { MockProvider, SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { useDemoMode } from "@common/lib/demo";
import { tScoped } from "@common/lib/utils";
import { RiFlashlightLine, RiSailboatLine } from "@remixicon/vue";
import { computed } from "vue";
import { ConningCard, ConningCardTitle } from "../components/conning-card";
import { ConningValue } from "../components/conning-value";
import { ConningDemoProvider } from "../components/demo-provider";
import {
  EnergyBatteries,
  EnergyCircuitLoads,
  EnergyHeatRecovery,
  EnergyPower,
} from "../components/energy";
import { GAUGE_SOURCES, HeelGauge, RudderGauge } from "../components/gauge";
import { MastBaseLoads } from "../components/mast-base-loads";
import { SpeedReadings, WindAndDirection } from "../components/navigation";
import { PvtGroupModes } from "../components/pvt";
import {
  SailSet,
  STATION_IN_COMMAND_SOURCE,
  StationInCommand,
  WeatherConditions,
} from "../components/sailing";
import {
  BATTERY_BANKS,
  BatteryBank,
  BatteryBankCharge,
  BatteryBankChargingState,
  BatteryBankGauge,
  BatteryBankName,
  BatteryBankStrings,
  BatteryConnection,
  HelmStations,
  PowerRing,
  RING_COUPLINGS,
  RING_SEGMENT_LABELS,
  RingCoupling,
  RingCouplingStatus,
  SHIP_THRUSTERS,
  ShipHull,
  ShipPower,
  ShipPowerChip,
  ShipPowerDrawing,
  ShipPowerLabel,
  ShipPowerLine,
  SOLAR_ARRAYS,
  SOLAR_BIMINIS,
  SolarArray,
  SolarArrayPanels,
  SolarBimini,
  THRUSTER_INVERTERS,
  ThrusterDial,
  ThrusterDialAzimuth,
  ThrusterDialDisc,
  ThrusterDialFill,
  ThrusterDialPod,
  ThrusterInverter,
  ThrusterInverterStatus,
} from "../components/ship-power";
import { THRUSTERS, ThrusterReadings } from "../components/thrusters";
import { useAtpxGauges } from "../lib/atpx.utils";

const t = tScoped("conning.sections");
const tShipPower = tScoped("conning.shipPower");

/** In demo mode, or at `/conning?demo`, the page shows changing demo values instead of placeholders. */
const isDemo = useDemoMode();
/** The rudder angle and the heel are live from the A+T processor; the rest is not served yet. */
const gauges = useAtpxGauges();
const DataProvider = computed(() => (isDemo.value ? ConningDemoProvider : MockProvider));
</script>

<template>
  <!-- Nothing the page shows is served yet, so its placeholder sources read from the mock. -->
  <component :is="DataProvider">
    <!--
      Designed for the 1920 × 1080 kiosk: the side columns keep their size, the ship takes the rest.
      A card never gets shorter than its content; on a lower screen the page scrolls instead.
    -->
    <div class="grid flex-1 grid-cols-[360px_160px_minmax(0,1fr)_160px_360px] gap-4 p-6">
      <!-- The design's content runs into the bottom padding; trimming 2 px keeps the kiosk unscrolled. -->
      <ConningCard
        size="lg"
        class="pb-5.5"
      >
        <ConningCardTitle>
          <RiFlashlightLine />
          {{ t("energy") }}
        </ConningCardTitle>
        <EnergyBatteries />
        <EnergyCircuitLoads />
        <EnergyPower />
        <EnergyHeatRecovery />
      </ConningCard>

      <div class="flex flex-col justify-center gap-[100px]">
        <ConningCard
          v-for="{ thruster, sources } in THRUSTERS"
          :key="thruster"
        >
          <ConningCardTitle>{{ t(thruster) }}</ConningCardTitle>
          <ThrusterReadings :sources="sources" />
        </ConningCard>
        <ConningCard>
          <ConningCardTitle>{{ t("pvt") }}</ConningCardTitle>
          <PvtGroupModes />
        </ConningCard>
      </div>

      <ShipPower
        role="region"
        :aria-label="t('ship')"
      >
        <ShipPowerDrawing>
          <SensorValue
            v-for="{ coupling, source, ...place } in RING_COUPLINGS"
            :key="coupling"
            :source="source"
          >
            <RingCoupling v-bind="place" />
          </SensorValue>
          <PowerRing />
          <SensorValue
            v-for="{ inverter, active, ...place } in THRUSTER_INVERTERS"
            :key="inverter"
            :source="active"
          >
            <ThrusterInverter v-bind="place" />
          </SensorValue>
          <SensorValue
            v-for="{ bank, chargingState, connection, side } in BATTERY_BANKS"
            :key="bank"
            :source="chargingState"
          >
            <BatteryConnection
              v-bind="connection"
              :side="side"
            />
          </SensorValue>
          <ShipHull />
          <SolarBimini
            v-for="{ bimini, arrays, ...place } in SOLAR_BIMINIS"
            :key="bimini"
            v-bind="place"
          >
            <SensorValue
              v-for="{ array, power, peakPower, part } in arrays"
              :key="array"
              :source="power"
            >
              <SolarArrayPanels
                :peak-power="peakPower"
                :part="part"
              />
            </SensorValue>
          </SolarBimini>
          <SensorValue :source="STATION_IN_COMMAND_SOURCE">
            <HelmStations />
          </SensorValue>
          <ShipPowerLine
            v-for="place in BATTERY_BANKS"
            :key="place.bank"
            :points="place.line"
            :joins="place.joins !== undefined"
          />
          <SolarArray
            v-for="{ array, icon, stub, line } in SOLAR_ARRAYS"
            :key="array"
            :icon="icon"
            :stub="stub"
            :line="line"
          />
        </ShipPowerDrawing>
        <ul
          class="sr-only"
          :aria-label="tShipPower('couplingsLabel')"
        >
          <SensorValue
            v-for="{ coupling, source } in RING_COUPLINGS"
            :key="coupling"
            :source="source"
          >
            <RingCouplingStatus :coupling="coupling" />
          </SensorValue>
        </ul>
        <ul
          class="sr-only"
          :aria-label="tShipPower('invertersLabel')"
        >
          <SensorValue
            v-for="{ inverter, active } in THRUSTER_INVERTERS"
            :key="inverter"
            :source="active"
          >
            <ThrusterInverterStatus :inverter="inverter" />
          </SensorValue>
        </ul>
        <BatteryBank
          v-for="{ bank, strings, x, y, stateOfCharge, chargingState } in BATTERY_BANKS"
          :key="bank"
          :x="x"
          :y="y"
        >
          <BatteryBankName>{{ bank }}</BatteryBankName>
          <BatteryBankStrings :strings="strings" />
          <SensorValue :source="chargingState">
            <BatteryBankGauge :state-of-charge="stateOfCharge" />
          </SensorValue>
          <SensorValue :source="stateOfCharge">
            <BatteryBankCharge><FieldRenderer.Percentage /></BatteryBankCharge>
          </SensorValue>
          <SensorValue :source="chargingState">
            <BatteryBankChargingState />
          </SensorValue>
        </BatteryBank>
        <SensorValue
          v-for="{ thruster, maxPower, dial, sources } in SHIP_THRUSTERS"
          :key="thruster"
          :source="sources.mode"
        >
          <ThrusterDial
            v-bind="dial"
            :max-power="maxPower"
            :aria-label="t(thruster)"
          >
            <ThrusterDialDisc>
              <SensorValue :source="sources.power">
                <ThrusterDialFill />
              </SensorValue>
              <SensorValue :source="sources.azimuth">
                <ThrusterDialAzimuth>
                  <FieldRenderer.Number :format-options="{ maximumFractionDigits: 0 }" />
                </ThrusterDialAzimuth>
              </SensorValue>
            </ThrusterDialDisc>
            <SensorValue
              v-slot="{ value: power }"
              :source="sources.power"
            >
              <SensorValue :source="sources.azimuth">
                <ThrusterDialPod :power="power" />
              </SensorValue>
            </SensorValue>
          </ThrusterDial>
        </SensorValue>
        <ShipPowerChip
          v-for="{ thruster, chip, sources } in SHIP_THRUSTERS"
          :key="thruster"
          v-bind="chip"
        >
          <SensorValue :source="sources.power">
            <FieldRenderer.Power :format-options="{ signDisplay: 'exceptZero' }" />
          </SensorValue>
        </ShipPowerChip>
        <template
          v-for="{ array, label, chip, power } in SOLAR_ARRAYS"
          :key="array"
        >
          <ShipPowerLabel
            v-bind="label"
            class="w-min -translate-x-1/2 text-center text-sm leading-3.5 font-medium text-foreground"
          >
            {{ tShipPower(`solarArrays.${array}`) }}
          </ShipPowerLabel>
          <ShipPowerChip v-bind="chip">
            <SensorValue :source="power">
              <FieldRenderer.Power :format-options="{ signDisplay: 'exceptZero' }" />
            </SensorValue>
          </ShipPowerChip>
        </template>
        <ShipPowerLabel
          v-for="{ label, x, y } in RING_SEGMENT_LABELS"
          :key="label"
          :x="x"
          :y="y"
          class="text-sm leading-2.5 font-medium text-foreground"
        >
          {{ label }}
        </ShipPowerLabel>
      </ShipPower>

      <div class="flex flex-col gap-4">
        <ConningCard class="gap-6">
          <ConningCardTitle>{{ t("windAndDirection") }}</ConningCardTitle>
          <WindAndDirection />
        </ConningCard>
        <ConningCard>
          <ConningCardTitle>{{ t("speed") }}</ConningCardTitle>
          <SpeedReadings />
        </ConningCard>
        <ConningCard class="items-center gap-3.25">
          <ConningCardTitle>{{ t("rudderAngle") }}</ConningCardTitle>
          <ConningValue
            :value="gauges.rudderAngle.value"
            :demo="GAUGE_SOURCES.rudderAngle"
          >
            <RudderGauge />
          </ConningValue>
        </ConningCard>
        <!-- The heel drawing is wider than the card's content; as in the design, it runs into the padding. -->
        <ConningCard class="items-center gap-0 pb-0.5">
          <ConningCardTitle>{{ t("heel") }}</ConningCardTitle>
          <ConningValue
            :value="gauges.heel.value"
            :demo="GAUGE_SOURCES.heel"
          >
            <HeelGauge />
          </ConningValue>
        </ConningCard>
      </div>

      <ConningCard size="lg">
        <ConningCardTitle>
          <RiSailboatLine />
          {{ t("sailing") }}
        </ConningCardTitle>
        <SailSet />
        <MastBaseLoads />
        <StationInCommand />
        <WeatherConditions />
      </ConningCard>
    </div>
  </component>
</template>
