<script setup>
import { ref, useId, watch } from "vue";
import { copyPageLink } from "./logic.mjs";
const props = defineProps({
  url: { type: String, required: true },
  copier: { type: Function, default: copyPageLink },
});
const state = ref("idle");
const fallbackId = "share-link-" + useId();
let generation = 0;
watch(
  () => props.url,
  () => {
    generation++;
    state.value = "idle";
  },
);
async function copy() {
  if (state.value === "pending") return;
  state.value = "pending";
  const current = ++generation;
  let ok = false;
  try {
    ok = await props.copier(props.url);
  } catch {
    ok = false;
  }
  if (current === generation) state.value = ok ? "success" : "failed";
}
</script>
<template>
  <div class="share-control">
    <button
      class="utility-button"
      type="button"
      :disabled="state === 'pending'"
      @click="copy"
    >
      <span aria-hidden="true">↗</span>
      {{ state === "pending" ? "Copying…" : "Copy link" }}</button
    ><span class="copy-status" role="status" aria-live="polite">{{
      state === "success"
        ? "Link copied."
        : state === "failed"
          ? "Copy unavailable. Select the link below."
          : ""
    }}</span>
    <div v-if="state === 'failed'" class="manual-copy">
      <label :for="fallbackId">Page link</label
      ><input
        :id="fallbackId"
        type="text"
        :value="url"
        readonly
        @focus="$event.target.select()"
      />
    </div>
  </div>
</template>
