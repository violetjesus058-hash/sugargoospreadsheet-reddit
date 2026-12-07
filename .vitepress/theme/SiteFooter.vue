<script setup>
import { categories, brands, discord, siteName } from "./catalog-data.js";
import CatalogLink from "./CatalogLink.vue";

const copyrightYear = new Date().getFullYear();
</script>

<template>
  <footer class="desk-footer" aria-label="Threadfinds footer">
    <div class="desk-footer-wrap">
      <div class="desk-footer-top">
        <section class="desk-footer-intro" aria-labelledby="desk-footer-name">
          <h2 id="desk-footer-name" class="desk-footer-name">
            <a class="desk-footer-link" href="/"
              >{{ siteName }}<span>.</span></a
            >
          </h2>
          <p class="desk-footer-subtitle">Sugargoo Spreadsheet Reddit</p>
          <p class="desk-footer-copy">
            A useful find needs more than a link. Read the context, ask better
            questions, then explore the catalog.
          </p>
          <CatalogLink class="desk-footer-cta" campaign="footer_cta">
            Explore Sugargoo finds
          </CatalogLink>
        </section>

        <nav class="desk-footer-group" aria-labelledby="desk-footer-categories">
          <h2 id="desk-footer-categories" class="desk-footer-heading">
            Explore categories
          </h2>
          <CatalogLink
            v-for="category in categories"
            :key="category.value"
            class="desk-footer-link"
            :category="category.value"
            campaign="footer_category"
          >
            {{ category.label }}
          </CatalogLink>
        </nav>

        <nav class="desk-footer-group" aria-labelledby="desk-footer-reading">
          <h2 id="desk-footer-reading" class="desk-footer-heading">
            Reading desk
          </h2>
          <a class="desk-footer-link" href="/posts/reading-a-spreadsheet">
            Reading a spreadsheet
          </a>
          <a class="desk-footer-link" href="/posts/when-fit-reviews-disagree">
            When fit reviews disagree
          </a>
          <a
            class="desk-footer-link"
            href="/posts/shipping-screenshots-need-context"
          >
            Shipping screenshots need context
          </a>
          <a class="desk-footer-link" href="/community-guide"
            >Community guide</a
          >
        </nav>

        <section
          class="desk-footer-group"
          aria-labelledby="desk-footer-community"
        >
          <h2 id="desk-footer-community" class="desk-footer-heading">
            Community
          </h2>
          <p class="desk-footer-copy">
            Different experiences. Better questions. Bring product questions and
            after-sales experiences to the discussion; keep order details
            private.
          </p>
          <a
            class="desk-footer-link desk-footer-community-link"
            :href="discord"
            target="_blank"
            rel="nofollow noopener noreferrer"
          >
            Find products &amp; discuss after-sales on Discord ↗
          </a>
        </section>
      </div>

      <section
        class="desk-footer-brands"
        aria-labelledby="desk-footer-brands-title"
      >
        <div class="desk-footer-brand-heading">
          <h2 id="desk-footer-brands-title" class="desk-footer-heading">
            Browse by brand
          </h2>
          <p class="desk-footer-copy">Catalog labels, not endorsements.</p>
        </div>
        <nav class="desk-footer-brand-grid" aria-label="Catalog brand index">
          <CatalogLink
            v-for="brand in brands"
            :key="brand.value"
            class="desk-footer-link"
            :brand="brand.value"
            campaign="footer_brand"
          >
            {{ brand.label }}
          </CatalogLink>
        </nav>
      </section>

      <section
        class="desk-footer-disclosures"
        aria-label="Independence and link disclosures"
      >
        <p class="desk-footer-copy">
          <strong>Independent, not a seller.</strong> {{ siteName }} is not
          Reddit or Sugargoo. Catalog links may generate referral benefits for
          this site.
        </p>
        <p class="desk-footer-copy">
          <strong>Check third-party information.</strong> Verify current product
          details and terms before buying. Discord is for discussion, not
          official support.
        </p>
      </section>

      <div class="desk-footer-bottom">
        <p class="desk-footer-copyright">
          © {{ copyrightYear }} {{ siteName }}.
        </p>
        <nav class="desk-footer-legal" aria-label="About and privacy">
          <a class="desk-footer-link" href="/about">About</a>
          <a class="desk-footer-link" href="/privacy-policy">Privacy</a>
        </nav>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.desk-footer {
  background: #172128;
  color: #b8c1c6;
  font-size: 1rem;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.desk-footer,
.desk-footer * {
  box-sizing: border-box;
}

.desk-footer-wrap {
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 3.5rem clamp(1.125rem, 4vw, 3rem) 1.5rem;
}

.desk-footer-top {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) repeat(3, minmax(0, 1fr));
  gap: 2.5rem;
}

.desk-footer-intro,
.desk-footer-group {
  min-width: 0;
}

.desk-footer-name,
.desk-footer-heading {
  margin: 0 0 0.75rem;
  padding: 0;
  border: 0;
  color: #fff;
  font-weight: 700;
  line-height: 1.3;
  letter-spacing: normal;
}

.desk-footer-name {
  font-size: 1.65rem;
}

.desk-footer-name span {
  color: #ffad8f;
}

.desk-footer-heading {
  font-size: 1rem;
}

.desk-footer-subtitle {
  margin: 0 0 0.75rem;
  color: #fff;
  font-size: 0.875rem;
  font-weight: 600;
}

.desk-footer-copy {
  margin: 0 0 1rem;
  color: #b8c1c6;
  font-size: 0.9375rem;
}

.desk-footer-copy strong {
  color: #fff;
  font-weight: 600;
}

.desk-footer-link,
.desk-footer-cta {
  display: flex;
  align-items: center;
  min-height: 44px;
  max-width: 100%;
  padding: 0.5rem 0;
  color: #f5f7f8;
  font-size: 0.9375rem;
  font-weight: 500;
  line-height: 1.5;
  text-decoration: none;
  text-underline-offset: 0.22em;
  transition:
    color 150ms ease,
    background-color 150ms ease;
}

.desk-footer-link:hover {
  color: #ffad8f;
  text-decoration: underline;
}

.desk-footer-name .desk-footer-link {
  width: fit-content;
  padding: 0;
  font-size: inherit;
  font-weight: inherit;
}

.desk-footer-cta {
  justify-content: center;
  width: fit-content;
  margin-top: 1.25rem;
  padding: 0.75rem 1rem;
  border: 1px solid #ffad8f;
  border-radius: 4px;
  background: #ffad8f;
  color: #172128;
  font-weight: 700;
  text-align: center;
}

.desk-footer-cta:hover {
  border-color: #ffc7b2;
  background: #ffc7b2;
  color: #172128;
  text-decoration: underline;
}

.desk-footer-link:focus-visible,
.desk-footer-cta:focus-visible {
  outline: 3px solid #ffad8f;
  outline-offset: 4px;
  border-radius: 2px;
}

.desk-footer-community-link {
  color: #ffad8f;
}

.desk-footer-brands,
.desk-footer-disclosures,
.desk-footer-bottom {
  margin-top: 2rem;
  padding-top: 1.5rem;
  border-top: 1px solid #45525b;
}

.desk-footer-brand-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.25rem 1.5rem;
}

.desk-footer-brand-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  column-gap: 1.5rem;
}

.desk-footer-disclosures {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem 2.5rem;
}

.desk-footer-disclosures .desk-footer-copy {
  margin: 0;
  font-size: 0.875rem;
}

.desk-footer-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.5rem 2rem;
}

.desk-footer-copyright {
  margin: 0;
  color: #b8c1c6;
  font-size: 0.875rem;
}

.desk-footer-legal {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.5rem;
}

@media (max-width: 900px) {
  .desk-footer-top {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 2rem;
  }

  .desk-footer-brand-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .desk-footer-wrap {
    padding-top: 2.5rem;
  }

  .desk-footer-top,
  .desk-footer-disclosures {
    grid-template-columns: minmax(0, 1fr);
  }

  .desk-footer-brand-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: 1rem;
  }

  .desk-footer-brand-heading,
  .desk-footer-bottom {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (prefers-reduced-motion: reduce) {
  .desk-footer-link,
  .desk-footer-cta {
    transition: none;
  }
}
</style>
