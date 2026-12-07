# Sugargoo Spreadsheet Reddit — Threadfinds

An independent English community-style reading desk and product-discovery navigation site. It is not Reddit, a subreddit, Sugargoo or a seller. The interface uses a top search bar, direct left navigation, authored central reading notes and right-hand community/catalog information. It does not simulate users, votes, comments or membership.

## Local development

Use Node22.23.4 and pnpm10.15.1. Install frozen dependencies and run the VitePress development server:

```sh
corepack enable
corepack prepare pnpm@10.15.1 --activate
pnpm install --frozen-lockfile
pnpm run dev --host 0.0.0.0 --port 3000
```

## Static deployment

For Cloudflare Pages, the repository is the project root. Build with `pnpm install --frozen-lockfile && pnpm run build`; output `.vitepress/dist`. `packageManager` pins pnpm and `engines` requires Node22. `404.html` supplies the native static not-found document; do not add a catch-all rewrite to `index.html`. Explicit clean-URL aliases are in `public/_redirects`. The domain/canonical convention is `https://sugargoospreadsheet-reddit.com`, `/` for home and no trailing slash on content pages. A code push/CI success is not proof of a production deployment.

## Pages

The seven source routes are `/`, `/posts/reading-a-spreadsheet`, `/posts/when-fit-reviews-disagree`, `/posts/shipping-screenshots-need-context`, `/community-guide`, `/about` and `/privacy-policy`. Home has a pinned original editorial introduction, original concept illustration, catalog categories, three reading-note summaries and matching visible FAQ/schema. Inner pages provide independently written context and linked factual background. README, internal planning/research and scripts are not content routes.

## Actual interactions

Search matches only the three local reading-note titles, summaries and tags; it is not a live product or Reddit search. Topic filters combine with the query, announce results and allow reset/empty-state recovery. On article pages the search form returns to the homepage with the query. Copy-link uses the browser clipboard only after a click, reports success only when the write succeeds, and provides the actual URL for manual copying on failure. Source/context and community-rule disclosures use native details. No login, posts, comments, voting, tracking database or form backend is provided.

## Product links and disclosures

Catalog links go to the supplied ProductSite with `view=styles`, `platform=sugargoo`, supported category/brand parameters and `utm_source=sugargoo_reddit_desk`, `utm_medium=referral`, section-specific campaigns. All use `_blank` and `nofollow sponsored noopener noreferrer`. There is no `qc=available`, invented discount or signup destination. Discord is for finding products and discussing after-sales, not official order support. The footer has two short independence/third-party disclosures. Native system fonts and locally served assets avoid external asset dependencies.

## Checks

```sh
pnpm run build
pnpm run check
pnpm run check:http
```

Checks cover built HTML/metadata, exact routes/sitemap, links/resources/attribution/disclosures, real Vue state transitions and the finite local static-serving contract, including true404 and crawler responses. They do not claim pixel-perfect browser review or verify a remote Cloudflare configuration. The test server closes in `finally`; it is not a resident service. CI uses frozen dependencies and the pinned toolchain. The site's dedicated social-sharing design and Google verification remain deferred.
