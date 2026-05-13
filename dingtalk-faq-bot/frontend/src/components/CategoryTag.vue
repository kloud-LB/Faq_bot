<template>
  <van-tag :type="color" size="medium">{{ name }}</van-tag>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  name: { type: String, default: "" },
});

const colors = {
  "心育": "primary",
  "体育教育": "success",
  "运动": "warning",
  "解决方案": "danger",
};
const color = computed(() => colors[props.name] || "default");
</script>
