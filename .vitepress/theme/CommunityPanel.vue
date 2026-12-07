<script setup>
import CatalogLink from "./CatalogLink.vue";
import { categories, discord } from "./catalog-data.js";
</script>
<template>
  <aside
    class="community-panel"
    aria-label="About the reading desk and browse links"
  >
    <section class="community-card">
      <div class="community-topline">
        <span class="community-mark" aria-hidden="true">tf</span
        ><span class="independent-tag">INDEPENDENT</span>
      </div>
      <h2>Good finds.<br />Better context.</h2>
      <p>
        A reading desk for Sugargoo discoveries, community experiences and the
        details that make a recommendation useful.
      </p>
      <dl class="community-facts">
        <div>
          <dt>Format</dt>
          <dd>Editorial notes</dd>
        </div>
        <div>
          <dt>Discussion</dt>
          <dd>On Discord</dd>
        </div>
      </dl>
      <a
        class="button button-dark"
        :href="discord"
        target="_blank"
        rel="noopener noreferrer"
        >Join the discussion <span aria-hidden="true">↗</span></a
      >
      <p class="panel-fine">Not Reddit. Not official Sugargoo support.</p>
      <details class="panel-rules">
        <summary>Read the desk rules</summary>
        <ol>
          <li>Keep claims tied to a source and its conditions.</li>
          <li>Disagree with the idea, not the person.</li>
          <li>Keep order IDs, addresses and payment details private.</li>
          <li>Take order-specific requests to the agent.</li>
        </ol>
      </details>
    </section>
    <section class="sidebar-catalog">
      <p class="section-label">FROM READING TO BROWSING</p>
      <h2>Find your next candidate.</h2>
      <p>
        Open the catalog with Sugargoo selected. Check the listing again before
        you order.
      </p>
      <CatalogLink class="button button-orange" campaign="sidebar"
        >Browse all finds <span aria-hidden="true">↗</span></CatalogLink
      >
      <div class="sidebar-categories">
        <CatalogLink
          v-for="item in categories.slice(0, 6)"
          :key="item.value"
          :category="item.value"
          campaign="sidebar_category"
          >{{ item.label }} <span aria-hidden="true">↗</span></CatalogLink
        >
      </div>
      <p class="panel-fine">External catalog · referral links</p>
    </section>
    <section class="source-card">
      <p class="section-label">A NOTE ON SOURCES</p>
      <p>
        A popular post can be a lead. It is not a guarantee. Our notes separate
        linked background from editorial interpretation.
      </p>
      <a class="read-note" href="/community-guide"
        >How we read a source <span aria-hidden="true">→</span></a
      >
    </section>
  </aside>
</template>
