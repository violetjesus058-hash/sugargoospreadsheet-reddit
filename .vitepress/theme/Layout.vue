<script setup>
import { ref, computed, onMounted } from "vue";
import { useData } from "vitepress";
import HomePage from "./HomePage.vue";
import CommunityPanel from "./CommunityPanel.vue";
import SiteFooter from "./SiteFooter.vue";
import CatalogLink from "./CatalogLink.vue";
import ShareLink from "./ShareLink.vue";
import { categories } from "./catalog-data.js";
import { domain } from "./desk-data.js";
const { page, frontmatter } = useData();
const query = ref("");
const isHome = computed(() => page.value.relativePath === "index.md");
const canonicalPath = computed(
  () =>
    "/" +
    (page.value.relativePath || "").replace(/\.md$/, "").replace(/^index$/, ""),
);
onMounted(() => {
  query.value =
    new URLSearchParams(window.location.search).get("q")?.slice(0, 200) || "";
});
function submitSearch(event) {
  if (isHome.value) {
    event.preventDefault();
    document
      .getElementById("topics")
      ?.scrollIntoView({ behavior: "auto", block: "start" });
  }
}
</script>
<template>
  <a class="skip-link" href="#main-content">Skip to content</a>
  <header class="topbar">
    <a class="brand" href="/" aria-label="Threadfinds home"
      ><img
        src="/images/threadfinds-mark.svg"
        width="38"
        height="38"
        alt="Sugargoo Spreadsheet Reddit independent Threadfinds mark"
      /><span
        >thread<span class="brand-accent">finds</span
        ><small>INDEPENDENT SUGARGOO READING DESK</small></span
      ></a
    >
    <form
      class="top-search"
      action="/#topics"
      method="get"
      role="search"
      @submit="submitSearch"
    >
      <label class="sr-only" for="desk-search">Search reading notes</label
      ><span class="search-symbol" aria-hidden="true">⌕</span
      ><span class="search-scope" aria-hidden="true">Reading desk</span
      ><input
        id="desk-search"
        v-model="query"
        type="search"
        name="q"
        maxlength="200"
        autocomplete="off"
        placeholder="Search reading notes"
        :aria-controls="isHome ? 'topics' : undefined"
      /><button type="submit" aria-label="Search reading notes">Search</button>
    </form>
    <CatalogLink class="header-catalog" campaign="nav"
      >Browse finds <span aria-hidden="true">↗</span></CatalogLink
    >
  </header>
  <div class="desk-shell">
    <nav class="left-navigation" aria-label="Main navigation">
      <div class="primary-navigation">
        <a href="/" :aria-current="isHome ? 'page' : undefined"
          ><span aria-hidden="true">⌂</span>Home</a
        ><a href="/#topics"><span aria-hidden="true">☷</span>Reading notes</a
        ><a href="/community-guide"
          ><span aria-hidden="true">◇</span>Community guide</a
        >
      </div>
      <div class="nav-group">
        <p class="nav-label">READ THE CONTEXT</p>
        <a href="/posts/reading-a-spreadsheet">Spreadsheet signals</a
        ><a href="/posts/when-fit-reviews-disagree">When fit reviews disagree</a
        ><a href="/posts/shipping-screenshots-need-context"
          >Shipping screenshots</a
        >
      </div>
      <div class="nav-group category-navigation">
        <p class="nav-label">BROWSE SUGARGOO</p>
        <CatalogLink
          v-for="item in categories"
          :key="item.value"
          :category="item.value"
          campaign="nav_category"
          >{{ item.label }}
          <span class="nav-external" aria-hidden="true">↗</span></CatalogLink
        >
      </div>
      <div class="nav-group nav-about">
        <a href="/about">About this desk</a
        ><a href="/privacy-policy">Privacy</a>
        <p>Independent of Reddit<br />and Sugargoo.</p>
      </div>
    </nav>
    <HomePage v-if="isHome" :query="query" @clear-search="query = ''" />
    <main v-else-if="!page.isNotFound" id="main-content" class="article-main">
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="/">Reading desk</a><span aria-hidden="true">/</span
        ><span>{{ page.title }}</span>
      </nav>
      <article>
        <div class="post-author">
          <span class="author-avatar" aria-hidden="true">tf</span>
          <div>
            <span class="author-name">Threadfinds editorial</span
            ><span class="author-context">Original independent note</span>
          </div>
          <span class="flair">{{ frontmatter.topic || "The desk" }}</span>
        </div>
        <h1>{{ page.title }}</h1>
        <p class="article-deck">{{ frontmatter.description }}</p>
        <div class="article-boundary">
          Editorial guidance, not an individual order recommendation.
        </div>
        <Content class="article-content" />
        <div class="article-actions">
          <ShareLink :url="domain + canonicalPath" /><a
            class="read-note"
            href="/#topics"
            >All reading notes <span aria-hidden="true">→</span></a
          >
        </div>
      </article>
    </main>
    <main v-else id="main-content" class="article-main not-found">
      <p class="section-label">404 / NOT FOUND</p>
      <h1>This thread leads nowhere.</h1>
      <p>
        There is no page at this address. The reading desk is a better place to
        start.
      </p>
      <a class="button button-orange" href="/">Back to the desk</a>
    </main>
    <CommunityPanel />
  </div>
  <SiteFooter />
</template>
