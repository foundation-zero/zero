<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { usePvtMainFlows } from "../pvt-main.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=10139-329673
 *
 * The Figma flows lie on this mimic's pipes. Its headers are drawn as paths, with the stroke
 * inside the Figma rectangle, so they pulse with the rest of the flows.
 */

const { strings, aft, fwd } = usePvtMainFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="aft.flowing"
      :rate="aft.rate"
    >
      <g :class="aft.colour">
        <path
          :class="aft.headerColour"
          stroke-dasharray="none"
          d="M83.53 26.57H585.47V46.65H83.53Z"
        />
        <path
          :class="aft.headerColour"
          stroke-dasharray="none"
          d="M83.53 588.29H585.47V608.37H83.53Z"
        />
        <path
          d="M585.99 36.28L607.21 36.28L607.21 1L1317.72 1L1317.72 31.68C1320.48 31.68 1322.71 33.67 1322.71 36.16C1322.71 38.64 1320.48 40.66 1317.72 40.66L1317.72 373.71L1389.96 373.71"
        />
        <path
          d="M1392.74 443.2L1361.91 443.2L1361.91 650.73L607.48 650.73L607.48 597.66L586.32 597.66"
        />

        <FlowPath :open="strings[1]">
          <path d="M124.64 587.34L124.64 440.58M124.9 168.26L124.9 46.98" />
        </FlowPath>
        <FlowPath :open="strings['1.1']">
          <path d="M124.64 440.58L103.6 440.58L103.6 168.26L124.38 168.26" />
        </FlowPath>
        <FlowPath :open="strings['1.2']">
          <path d="M124.64 440.58L145.68 440.58L145.68 168.26L124.9 168.26" />
        </FlowPath>
        <FlowPath :open="strings[2]">
          <path d="M230.16 587.34L230.16 440.58M230.41 168.26L230.41 47.31" />
        </FlowPath>
        <FlowPath :open="strings['2.1']">
          <path d="M230.15 440.58L209.11 440.58L209.11 168.26L229.9 168.26" />
        </FlowPath>
        <FlowPath :open="strings['2.2']">
          <path d="M230.16 440.58L251.19 440.58L251.19 168.26L230.41 168.26" />
        </FlowPath>
        <FlowPath :open="strings[3]">
          <path d="M314.01 587.71L314.01 47.31" />
        </FlowPath>
        <FlowPath :open="strings[4]">
          <path d="M376.93 587.71L376.93 47.14" />
        </FlowPath>
        <FlowPath :open="strings[5]">
          <path d="M460.61 587.34L460.61 440.58M460.87 168.26L460.87 46.98" />
        </FlowPath>
        <FlowPath :open="strings['5.1']">
          <path d="M460.61 440.58L439.57 440.58L439.57 168.26L460.35 168.26" />
        </FlowPath>
        <FlowPath :open="strings['5.2']">
          <path d="M460.61 440.58L481.65 440.58L481.65 168.26L460.87 168.26" />
        </FlowPath>
        <FlowPath :open="strings[6]">
          <path d="M565.16 587.34L565.16 440.58M565.41 168.26L565.41 47.28" />
        </FlowPath>
        <FlowPath :open="strings['6.1']">
          <path d="M565.15 440.58L544.11 440.58L544.11 168.26L564.9 168.26" />
        </FlowPath>
        <FlowPath :open="strings['6.2']">
          <path d="M565.16 440.58L586.19 440.58L586.19 168.26L565.41 168.26" />
        </FlowPath>
      </g>
    </FlowCircuit>

    <FlowCircuit
      :flowing="fwd.flowing"
      :rate="fwd.rate"
    >
      <g :class="fwd.colour">
        <path
          :class="fwd.headerColour"
          stroke-dasharray="none"
          d="M713.08 26.57H1236.08V46.65H713.08Z"
        />
        <path
          :class="fwd.headerColour"
          stroke-dasharray="none"
          d="M713.08 588.29H1236.08V608.37H713.08Z"
        />
        <path d="M1236.72 36.05L1362.05 36.05L1362.05 159.37L1389.93 159.37" />
        <path
          d="M1392.38 219.15L1340.99 219.15L1340.99 369.16C1343.75 369.16 1346.02 371.15 1346.02 373.63C1346.02 376.12 1343.75 378.14 1340.99 378.14L1340.99 598.24L1236.92 598.24"
        />

        <FlowPath :open="strings[7]">
          <path d="M732.66 587.34L732.66 440.58M732.91 168.26L732.91 47.2" />
        </FlowPath>
        <FlowPath :open="strings['7.1']">
          <path d="M732.65 440.58L711.62 440.58L711.62 168.26L732.4 168.26" />
        </FlowPath>
        <FlowPath :open="strings['7.2']">
          <path d="M732.66 440.58L753.69 440.58L753.69 168.26L732.91 168.26" />
        </FlowPath>
        <FlowPath :open="strings[8]">
          <path d="M837.78 587.34L837.78 440.58M838.04 168.26L838.04 47.16" />
        </FlowPath>
        <FlowPath :open="strings['8.1']">
          <path d="M837.78 440.57L816.74 440.57L816.74 168.26L837.52 168.26" />
        </FlowPath>
        <FlowPath :open="strings['8.2']">
          <path d="M837.78 440.58L858.82 440.58L858.82 168.26L838.04 168.26" />
        </FlowPath>
        <FlowPath :open="strings[9]">
          <path d="M921.92 587.71L921.92 47.29" />
        </FlowPath>
        <FlowPath :open="strings[10]">
          <path d="M984.52 587.71L984.52 47.16" />
        </FlowPath>
        <FlowPath :open="strings[11]">
          <path d="M1068.05 587.34L1068.05 440.58M1068.3 168.26L1068.3 47.26" />
        </FlowPath>
        <FlowPath :open="strings['11.1']">
          <path d="M1068.04 440.58L1047.01 440.58L1047.01 168.26L1067.79 168.26" />
        </FlowPath>
        <FlowPath :open="strings['11.2']">
          <path d="M1068.05 440.58L1089.08 440.58L1089.08 168.26L1068.3 168.26" />
        </FlowPath>
        <FlowPath :open="strings[12]">
          <path d="M1152.25 587.71L1152.25 47.06" />
        </FlowPath>
        <FlowPath :open="strings[13]">
          <path d="M1215.87 587.71L1215.87 47.37" />
        </FlowPath>
      </g>
    </FlowCircuit>
  </LayerFilter>
</template>
