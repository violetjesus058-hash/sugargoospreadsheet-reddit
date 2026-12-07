<script setup>
import { computed } from "vue";
import { buildCatalogUrl } from "./logic.mjs";
import { productRel } from "./catalog-data.js";

const props = defineProps({
  category: { type: String, default: "" },
  brand: { type: String, default: "" },
  campaign: { type: String, default: "nav" },
});

const href = computed(() =>
  buildCatalogUrl({
    category: props.category,
    brand: props.brand,
    campaign: props.campaign,
  }),
);
</script>

<template>
  <a :href="href" target="_blank" :rel="productRel"><slot /></a>
</template>
