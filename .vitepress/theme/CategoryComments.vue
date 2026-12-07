<script setup>
import { computed, ref, useId } from "vue";
import CatalogLink from "./CatalogLink.vue";
import ShareLink from "./ShareLink.vue";
import { categories, discord } from "./catalog-data.js";
import { domain } from "./desk-data.js";
import { categoryComments } from "./category-comments.js";

const props = defineProps({
  initialFeedback: { type: Number, default: 0 },
  initialExpanded: { type: Boolean, default: true },
});

const feedback = ref(props.initialFeedback);
const normalizedFeedback = computed(() =>
  [-1, 0, 1].includes(feedback.value) ? feedback.value : 0,
);
const expanded = ref(props.initialExpanded);
const instanceId = useId();
const notesId = `category-notes-${instanceId}`;
const headingId = `${notesId}-heading`;
const reactionHintId = `${notesId}-reaction-hint`;
const categoryLabels = Object.fromEntries(
  categories.map(({ value, label }) => [value, label]),
);

function react(direction) {
  feedback.value = normalizedFeedback.value === direction ? 0 : direction;
}
</script>

<template>
  <div class="category-comments">
    <div class="category-actions" aria-label="Post actions">
      <div class="reaction-control">
        <div
          class="reaction-pill"
          role="group"
          aria-label="Your reaction to this post"
          :aria-describedby="reactionHintId"
        >
          <button
            class="reaction-button"
            type="button"
            aria-label="React up, for this visit only"
            :aria-pressed="normalizedFeedback === 1"
            @click="react(1)"
          >
            <span aria-hidden="true">↑</span>
          </button>
          <output
            class="reaction-count"
            aria-label="Your reaction"
            aria-live="polite"
          >
            {{ normalizedFeedback === 1 ? "+1" : normalizedFeedback }}
          </output>
          <button
            class="reaction-button"
            type="button"
            aria-label="React down, for this visit only"
            :aria-pressed="normalizedFeedback === -1"
            @click="react(-1)"
          >
            <span aria-hidden="true">↓</span>
          </button>
        </div>
        <span :id="reactionHintId" class="reaction-hint">
          Your reaction only · this visit
        </span>
      </div>
      <button
        class="action-pill"
        type="button"
        :aria-expanded="expanded"
        :aria-controls="notesId"
        @click="expanded = !expanded"
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
          <path
            d="M20 11.5a8 8 0 0 1-8 8H5l-3 2v-10a9 9 0 0 1 18 0Z"
            stroke="currentColor"
            stroke-width="1.7"
            stroke-linejoin="round"
          />
        </svg>
        {{ categoryComments.length }} category notes
      </button>
      <ShareLink :url="domain + '/'" />
      <a class="action-pill" href="#topics"
        >Reading notes <span aria-hidden="true">↓</span></a
      >
    </div>

    <section
      :id="notesId"
      v-show="expanded"
      class="category-notes"
      :aria-labelledby="headingId"
    >
      <header class="notes-heading">
        <h3 :id="headingId">Category links, explained</h3>
        <p>Editorial category notes — not user reviews</p>
      </header>

      <div class="conversation-invite">
        <a
          class="conversation-link"
          :href="discord"
          target="_blank"
          rel="noopener noreferrer"
          >Join the conversation on Discord ↗</a
        >
        <p>
          No comments are submitted here. Discord is external, not official
          Sugargoo support.
        </p>
      </div>

      <ol class="category-thread">
        <li v-for="note in categoryComments" :key="note.id" class="thread-item">
          <article
            class="category-note"
            :aria-labelledby="`${notesId}-${note.id}-title`"
          >
            <span class="editorial-avatar" aria-hidden="true">tf</span>
            <div class="note-content">
              <div class="note-byline">
                <span class="editorial-badge">Threadfinds editorial</span>
                <span class="guide-badge">Category guide</span>
              </div>
              <h4 :id="`${notesId}-${note.id}-title`">{{ note.title }}</h4>
              <p>{{ note.description }}</p>
              <CatalogLink
                class="category-browse"
                :category="note.category"
                campaign="comments_category"
                >Browse {{ categoryLabels[note.category] }} ↗</CatalogLink
              >
            </div>
          </article>
        </li>
      </ol>
    </section>
  </div>
</template>

<style scoped>
.category-comments {
  margin-top: 24px;
  color: var(--ink, #20272c);
  min-width: 0;
  overflow-wrap: anywhere;
}

.category-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 12px 10px;
  padding-bottom: 22px;
  border-bottom: 1px solid var(--line, #e2e6e8);
}

.reaction-control {
  display: grid;
  gap: 6px;
}

.reaction-pill {
  display: inline-flex;
  align-items: center;
  justify-self: start;
  border: 1px solid var(--line, #e2e6e8);
  border-radius: 999px;
  background: var(--soft, #f4f6f7);
}

.reaction-button {
  display: grid;
  place-items: center;
  min-width: 44px;
  min-height: 44px;
  padding: 6px;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: inherit;
  font-size: 23px;
  line-height: 1;
  cursor: pointer;
}

.reaction-button[aria-pressed="true"] {
  background: #faece5;
  color: var(--orange-dark, #a53617);
}

.reaction-count {
  min-width: 26px;
  text-align: center;
  font-size: 13px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.reaction-hint {
  color: var(--muted, #59656d);
  font-size: 12px;
  line-height: 1.5;
}

.action-pill,
.category-comments :deep(.utility-button) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 44px;
  padding: 9px 14px;
  border: 1px solid var(--line, #e2e6e8);
  border-radius: 999px;
  background: var(--soft, #f4f6f7);
  color: var(--ink, #20272c);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.5;
  text-decoration: none;
  cursor: pointer;
}

.action-pill svg {
  width: 17px;
  height: 17px;
  flex-shrink: 0;
}

.category-comments :deep(.share-control) {
  min-width: 0;
  max-width: 100%;
}

.category-comments :deep(.copy-status),
.category-comments :deep(.manual-copy),
.category-comments :deep(.manual-copy input) {
  font-size: 12px;
  line-height: 1.5;
}

.action-pill:hover,
.reaction-button:hover,
.category-comments :deep(.utility-button:hover) {
  background: #e9edef;
  color: var(--ink, #20272c);
}

.reaction-button[aria-pressed="true"]:hover {
  background: #f4dfd4;
  color: var(--orange-dark, #a53617);
}

.category-notes {
  padding-top: 24px;
  scroll-margin-top: 24px;
}

.notes-heading h3 {
  margin: 0;
  font-size: 20px;
  line-height: 1.35;
  letter-spacing: -0.4px;
}

.notes-heading p,
.conversation-invite p {
  margin: 6px 0 0;
  color: var(--muted, #59656d);
  font-size: 12px;
  line-height: 1.65;
}

.conversation-invite {
  margin: 18px 0 24px;
}

.conversation-link {
  display: flex;
  align-items: center;
  width: 100%;
  min-height: 48px;
  padding: 12px 16px;
  border: 1px solid #c7cfd4;
  border-radius: 12px;
  background: #fff;
  color: var(--ink, #20272c);
  font-size: 13px;
  line-height: 1.6;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.conversation-link:hover {
  border-color: var(--orange, #bf4420);
  color: var(--orange-dark, #a53617);
  background: #fffaf7;
}

.category-thread {
  list-style: none;
  margin: 0;
  padding: 0;
}

.thread-item {
  position: relative;
  margin: 0;
  padding: 0 0 26px;
}

.thread-item:not(:last-child)::before {
  content: "";
  position: absolute;
  top: 34px;
  bottom: 0;
  left: 16px;
  width: 1px;
  background: var(--line, #e2e6e8);
}

.thread-item:last-child {
  padding-bottom: 0;
}

.category-note {
  position: relative;
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr);
  align-items: start;
  gap: 12px;
}

.editorial-avatar {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 1px solid #e9c6b7;
  border-radius: 50%;
  background: #faece5;
  color: var(--orange-dark, #a53617);
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -1px;
  line-height: 1;
}

.note-content {
  min-width: 0;
}

.note-byline {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  min-height: 34px;
}

.editorial-badge,
.guide-badge {
  font-size: 12px;
  line-height: 1.5;
}

.editorial-badge {
  font-weight: 700;
}

.guide-badge {
  padding: 2px 8px;
  border: 1px solid var(--line, #e2e6e8);
  border-radius: 999px;
  background: var(--soft, #f4f6f7);
  color: var(--muted, #59656d);
}

.note-content h4 {
  margin: 7px 0 6px;
  font-size: 15px;
  line-height: 1.45;
  letter-spacing: -0.1px;
}

.note-content p {
  margin: 0;
  max-width: 70ch;
  color: #465159;
  font-size: 13px;
  line-height: 1.8;
}

.category-browse {
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  margin-top: 8px;
  padding: 8px 12px;
  border: 1px solid #e4c8bc;
  border-radius: 999px;
  background: #fffaf7;
  color: var(--orange-dark, #a53617);
  font-size: 12px;
  font-weight: 600;
  line-height: 1.5;
  text-decoration: none;
}

.category-browse:hover {
  border-color: var(--orange, #bf4420);
  background: #faece5;
}

.category-comments :is(a, button):focus-visible,
.category-comments :deep(.utility-button:focus-visible),
.category-comments :deep(.manual-copy input:focus-visible) {
  outline: 3px solid var(--orange, #bf4420);
  outline-offset: 3px;
}

@media (max-width: 600px) {
  .category-actions {
    gap: 10px 8px;
  }

  .reaction-control {
    flex-basis: 100%;
  }

  .action-pill,
  .category-comments :deep(.utility-button) {
    padding-inline: 12px;
  }

  .notes-heading h3 {
    font-size: 18px;
  }

  .category-note {
    gap: 10px;
  }

  .conversation-link {
    padding-inline: 12px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .category-comments *,
  .category-comments *::before,
  .category-comments *::after {
    animation: none !important;
    transition: none !important;
    scroll-behavior: auto !important;
  }
}
</style>
