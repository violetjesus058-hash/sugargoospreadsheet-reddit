<script setup>
import CatalogLink from "./CatalogLink.vue";
import PostFeed from "./PostFeed.vue";
import ShareLink from "./ShareLink.vue";
import { categories, discord } from "./catalog-data.js";
import { faq, domain } from "./desk-data.js";
defineProps({ query: { type: String, default: "" } });
defineEmits(["clear-search"]);
</script>
<template>
  <main id="main-content" class="home-main">
    <section class="community-heading">
      <div class="heading-mark" aria-hidden="true">tf</div>
      <div>
        <p class="section-label">THREADFINDS / THE INDEPENDENT READING DESK</p>
        <h1>Sugargoo Spreadsheet Reddit</h1>
        <p>Find the item. Understand the recommendation.</p>
      </div>
    </section>
    <div class="desk-tabs">
      <a href="#start-here" aria-current="location">Start here</a
      ><a href="#topics">Reading notes</a
      ><a href="/community-guide">Source guide</a
      ><span>2027 reading edition</span>
    </div>
    <article id="start-here" class="pinned-post" aria-labelledby="pinned-title">
      <div class="pinned-label">
        <span aria-hidden="true">◆</span> PINNED · READ THIS FIRST
      </div>
      <div class="post-author">
        <span class="author-avatar" aria-hidden="true">tf</span>
        <div>
          <span class="author-name">Threadfinds editorial</span
          ><span class="author-context"
            >Independent notes, not a user testimonial</span
          >
        </div>
        <span class="flair flair-start">Start here</span>
      </div>
      <h2 id="pinned-title">
        A useful find needs<br class="desktop-break" />
        more than a link.
      </h2>
      <p class="pinned-deck">
        The best part of a community spreadsheet is the starting point. The
        important part is knowing what to check next.
      </p>
      <figure class="pinned-artwork">
        <img
          src="/images/threadfinds-cover.webp"
          width="1600"
          height="900"
          alt="Original conceptual illustration of clothing, sneakers, a measuring tape and overlapping conversation cards"
          fetchpriority="high"
        />
        <figcaption>
          Concept illustration. Not a product listing or warehouse QC.
        </figcaption>
      </figure>
      <div class="pinned-body">
        <p>
          A fit review, a warehouse photo, a shipping total: each can help. None
          tells the whole story on its own. This desk puts the missing context
          next to the recommendation, so you can decide what is relevant to your
          own order.
        </p>
        <h3>Looking for products first?</h3>
        <p>
          You do not have to read every note before browsing. Open the category
          you need, compare the current listing, and come back when a claim
          needs a closer look.
        </p>
        <div class="inline-categories">
          <CatalogLink
            v-for="item in categories"
            :key="item.value"
            :category="item.value"
            campaign="category"
            >{{ item.label }} <span aria-hidden="true">↗</span></CatalogLink
          >
        </div>
        <div class="pinned-cta">
          <CatalogLink class="button button-orange" campaign="hero"
            >Open the Sugargoo catalog
            <span aria-hidden="true">↗</span></CatalogLink
          ><span>External site · referral links</span>
        </div>
        <div class="editor-note">
          <span class="editor-note-icon" aria-hidden="true">i</span>
          <p>
            <strong>Read experiences as experiences.</strong> A different size,
            batch, destination or preference can change the outcome. We write
            reading notes, not scores, endorsements or a promise that a listing
            is right for everyone.
          </p>
        </div>
      </div>
      <div class="post-actions">
        <a class="utility-button" href="#topics"
          ><span aria-hidden="true">☷</span> Explore the notes</a
        ><ShareLink :url="domain + '/'" /><a
          class="utility-button"
          :href="discord"
          target="_blank"
          rel="noopener noreferrer"
          >Discuss on Discord <span aria-hidden="true">↗</span></a
        >
      </div>
    </article>
    <PostFeed
      anchor-id="topics"
      :query="query"
      @clear-search="$emit('clear-search')"
    />
    <section class="desk-faq" aria-labelledby="faq-heading">
      <p class="section-label">BEFORE YOU GO</p>
      <h2 id="faq-heading">A few things worth knowing.</h2>
      <details v-for="item in faq" :key="item.question">
        <summary>{{ item.question }}<span aria-hidden="true">+</span></summary>
        <p>{{ item.answer }}</p>
      </details>
    </section>
  </main>
</template>
