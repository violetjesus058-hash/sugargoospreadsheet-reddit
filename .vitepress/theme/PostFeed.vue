<script setup>
import { computed, ref, useId } from "vue";
import { posts, topics } from "./desk-data.js";
import { filterPosts, normalizeTopic } from "./logic.mjs";
const props = defineProps({
  query: { type: String, default: "" },
  initialTopic: { type: String, default: "all" },
  anchorId: { type: String, default: "" },
});
const emit = defineEmits(["clear-search"]);
const topic = ref(normalizeTopic(props.initialTopic));
const searchQuery = computed(() =>
  typeof props.query === "string" ? props.query.trim().slice(0, 200) : "",
);
const results = computed(() =>
  filterPosts(posts, searchQuery.value, topic.value),
);
const listId = "notes-" + useId();
function reset() {
  topic.value = "all";
  emit("clear-search");
}
</script>

<template>
  <section
    :id="anchorId || listId + '-section'"
    class="post-feed"
    :aria-labelledby="listId + '-heading'"
  >
    <div class="feed-heading">
      <div>
        <p class="section-label">THE READING DESK</p>
        <h2 :id="listId + '-heading'">
          Different experiences. Better questions.
        </h2>
      </div>
      <span class="editorial-label">Original editorial</span>
    </div>
    <div class="topic-controls" aria-label="Filter reading notes by topic">
      <button
        v-for="item in topics"
        :key="item.id"
        type="button"
        :aria-pressed="topic === item.id"
        :aria-controls="listId"
        @click="topic = item.id"
      >
        {{ item.label }}
      </button>
    </div>
    <p class="result-status" role="status" aria-live="polite">
      {{ results.length }} {{ results.length === 1 ? "note" : "notes"
      }}<span v-if="searchQuery"> matching “{{ searchQuery }}”</span
      ><span v-if="topic !== 'all'">
        · {{ topics.find((item) => item.id === topic)?.label }}</span
      >
    </p>
    <div :id="listId">
      <article v-for="post in results" :key="post.id" class="feed-post">
        <div class="feed-mark" aria-hidden="true">{{ post.mark }}</div>
        <div class="feed-post-copy">
          <p class="post-meta">
            <span>Threadfinds editorial</span><span aria-hidden="true">·</span
            ><span :class="['flair', 'flair-' + post.topic]">{{
              post.label
            }}</span>
          </p>
          <h3>
            <a :href="post.href">{{ post.title }}</a>
          </h3>
          <p class="feed-description">{{ post.description }}</p>
          <p class="takeaway">
            <span aria-hidden="true">↳</span> {{ post.takeaway }}
          </p>
          <a class="read-note" :href="post.href"
            >Read the note <span aria-hidden="true">↗</span></a
          >
          <details class="source-expander">
            <summary>What kind of post is this?</summary>
            <p>
              An original editorial note, not a user testimonial or a consensus
              claim. The full note links its factual background and explains
              what a community account cannot establish.
            </p>
          </details>
        </div>
      </article>
      <div v-if="!results.length" class="empty-state">
        <h3>No notes match that combination.</h3>
        <p>
          Try a broader word such as “size” or “shipping”, or return to all
          topics.
        </p>
        <button class="button button-outline" type="button" @click="reset">
          Clear search & filters
        </button>
      </div>
    </div>
    <button
      v-if="results.length && (searchQuery || topic !== 'all')"
      class="reset-filter"
      type="button"
      @click="reset"
    >
      Reset search & filters
    </button>
  </section>
</template>
