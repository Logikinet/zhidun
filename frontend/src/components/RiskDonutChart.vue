<template>
  <div ref="chartRef" class="chart-box"></div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import * as echarts from "echarts";

const props = defineProps<{
  high: number;
  medium: number;
  low: number;
}>();

const chartRef = ref<HTMLDivElement | null>(null);
let chart: echarts.ECharts | null = null;

function renderChart() {
  if (!chartRef.value) return;
  if (!chart) {
    chart = echarts.init(chartRef.value);
  }
  chart.setOption({
    backgroundColor: "transparent",
    tooltip: {
      trigger: "item",
    },
    legend: {
      bottom: 0,
      textStyle: {
        color: "#334155",
      },
    },
    series: [
      {
        type: "pie",
        radius: ["42%", "70%"],
        avoidLabelOverlap: false,
        itemStyle: {
          borderColor: "#fff",
          borderWidth: 2,
        },
        label: {
          show: true,
          formatter: "{b}\n{c}",
          color: "#0f172a",
          fontSize: 12,
        },
        data: [
          { value: props.high, name: "高风险", itemStyle: { color: "#ef4444" } },
          { value: props.medium, name: "中风险", itemStyle: { color: "#f59e0b" } },
          { value: props.low, name: "低风险", itemStyle: { color: "#10b981" } },
        ],
      },
    ],
  });
}

onMounted(() => {
  renderChart();
  window.addEventListener("resize", renderChart);
});

watch(
  () => [props.high, props.medium, props.low],
  () => {
    renderChart();
  }
);

onBeforeUnmount(() => {
  window.removeEventListener("resize", renderChart);
  if (chart) {
    chart.dispose();
    chart = null;
  }
});
</script>

<style scoped>
.chart-box {
  height: 260px;
  width: 100%;
}
</style>
