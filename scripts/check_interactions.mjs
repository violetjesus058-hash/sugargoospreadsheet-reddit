import assert from "node:assert/strict";
import { writeFile, unlink, readFile } from "node:fs/promises";
import { nextTick } from "vue";
import { mount, find, text, buttons, cleanup } from "./vue-test-harness.mjs";
import {
  buildCatalogUrl,
  filterPosts,
  normalizeTopic,
  copyPageLink,
} from "../.vitepress/theme/logic.mjs";
import {
  categories,
  brands,
  productRel,
} from "../.vitepress/theme/catalog-data.js";
import { posts, faq, domain } from "../.vitepress/theme/desk-data.js";
let groups = 0;
const report = (message) => {
  groups++;
  console.log("PASS " + message);
};
const views = [];
async function view(name, props) {
  const v = await mount(name, props);
  views.push(v);
  return v;
}
const byClass = (v, name) =>
  find(v.root, (n) =>
    String(n.props.class || "")
      .split(/\s+/)
      .includes(name),
  );
const click = async (node) => {
  assert(node, "Missing click target");
  await node.props.onClick();
  await nextTick();
};
const topicButton = (v, label) =>
  buttons(v, (n) => text(n).trim() === label)[0];
const feedCount = (v) => byClass(v, "feed-post").length;
const pairFile = new URL(
  "../.vitepress/theme/InteractionPair.vue",
  import.meta.url,
);
try {
  const base = new URL(buildCatalogUrl());
  assert.equal(base.origin, "https://productsite-8wf.pages.dev");
  assert.deepEqual(Object.fromEntries(base.searchParams), {
    view: "styles",
    platform: "sugargoo",
    utm_source: "sugargoo_reddit_desk",
    utm_medium: "referral",
    utm_campaign: "nav",
  });
  for (const category of categories)
    assert.equal(
      new URL(buildCatalogUrl({ category: category.value })).searchParams.get(
        "category",
      ),
      category.value,
    );
  for (const brand of brands)
    assert.equal(
      new URL(buildCatalogUrl({ brand: brand.value })).searchParams.get(
        "brand",
      ),
      brand.value,
    );
  const bad = new URL(
    buildCatalogUrl({
      category: "qc=available",
      brand: "invented",
      campaign: "untrusted",
    }),
  );
  assert.equal(bad.searchParams.get("category"), null);
  assert.equal(bad.searchParams.get("brand"), null);
  assert.equal(bad.searchParams.get("utm_campaign"), "nav");
  assert.equal(normalizeTopic(" FIT "), "fit");
  assert.equal(normalizeTopic({}), "all");
  assert.equal(filterPosts(posts, "WEIGHT")[0].id, "shipping");
  assert.equal(filterPosts(posts, "size", "shipping").length, 0);
  assert.equal(filterPosts(posts, null, "unknown").length, 3);
  assert.deepEqual(filterPosts(null, "anything"), []);
  assert.deepEqual(filterPosts(posts, "x".repeat(300)), []);
  report(
    "catalog allowlists/attribution, topic normalization and query edge cases",
  );

  const defaultFeed = await view("PostFeed");
  assert.equal(feedCount(defaultFeed), 3);
  assert.equal(
    topicButton(defaultFeed, "All notes").props["aria-pressed"],
    true,
  );
  for (const [label, id] of [
    ["Spreadsheets", "sheet"],
    ["Fit & sizing", "fit"],
    ["Shipping context", "shipping"],
  ]) {
    await click(topicButton(defaultFeed, label));
    assert.equal(feedCount(defaultFeed), 1);
    assert(
      text(defaultFeed.root).includes(posts.find((p) => p.id === id).title),
    );
    assert.equal(topicButton(defaultFeed, label).props["aria-pressed"], true);
    assert(byClass(defaultFeed, "result-status")[0].props.role === "status");
  }
  await click(topicButton(defaultFeed, "All notes"));
  assert.equal(feedCount(defaultFeed), 3);
  report(
    "real PostFeed topic buttons change visible posts and truthful ARIA/status",
  );

  let cleared = 0;
  const search = await view("PostFeed", {
    query: "MEASUREMENTS",
    onClearSearch: () => {
      cleared++;
    },
  });
  assert.equal(feedCount(search), 1);
  assert(text(search.root).includes(posts[1].title));
  await click(topicButton(search, "Shipping context"));
  assert.equal(feedCount(search), 0);
  assert(text(search.root).includes("No notes match"));
  await click(
    buttons(search, (n) => text(n).includes("Clear search & filters"))[0],
  );
  assert.equal(topicButton(search, "All notes").props["aria-pressed"], true);
  assert.equal(cleared, 1);
  report(
    "case-insensitive tag search combines with filters; empty-state reset emits clear-search",
  );

  for (const initialTopic of [
    "all",
    "spreadsheets",
    "fit",
    "shipping",
    undefined,
    "bad",
    null,
  ]) {
    const feed = await view("PostFeed", { initialTopic });
    assert.equal(
      feedCount(feed),
      ["spreadsheets", "fit", "shipping"].includes(initialTopic) ? 1 : 3,
    );
  }
  report("all valid/invalid/missing initial topics have predictable content");

  let written = "";
  assert.equal(
    await copyPageLink(domain, {
      clipboard: {
        writeText: async (s) => {
          written = s;
        },
      },
    }),
    true,
  );
  assert.equal(written, domain);
  assert.equal(
    await copyPageLink(domain, {
      clipboard: {
        writeText: async () => {
          throw Error("denied");
        },
      },
    }),
    false,
  );
  assert.equal(await copyPageLink(domain, { clipboard: null }), false);
  assert.equal(
    await copyPageLink("", {
      clipboard: {
        writeText: async () => {
          throw Error("must not run");
        },
      },
    }),
    false,
  );
  report(
    "clipboard helper only reports successful writes, handles permission and SSR failures",
  );

  const shared = await view("ShareLink", {
    url: domain + "/",
    copier: async () => true,
  });
  await click(buttons(shared)[0]);
  assert(text(shared.root).includes("Link copied."));
  assert.equal(find(shared.root, (n) => n.type === "input").length, 0);
  for (const copier of [
    async () => false,
    async () => {
      throw Error("permission");
    },
  ]) {
    const failed = await view("ShareLink", { url: domain + "/about", copier });
    await click(buttons(failed)[0]);
    assert(text(failed.root).includes("Copy unavailable"));
    const input = find(failed.root, (n) => n.type === "input")[0];
    assert.equal(input.props.value, domain + "/about");
    assert.equal(input.props.readonly, "");
    assert(!text(failed.root).includes("Link copied."));
  }
  report(
    "real ShareLink success, rejected/throwing copy and manual URL fallback",
  );

  let finish;
  const pending = await view("ShareLink", {
    url: domain + "/",
    copier: () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  });
  const task = buttons(pending)[0].props.onClick();
  await nextTick();
  assert.equal(buttons(pending)[0].props.disabled, true);
  assert(text(pending.root).includes("Copying"));
  finish(true);
  await task;
  await nextTick();
  assert.equal(buttons(pending)[0].props.disabled, false);
  report("copy pending state disables repeated writes until completion");

  await writeFile(
    pairFile,
    '<script setup>import PostFeed from "./PostFeed.vue";import ShareLink from "./ShareLink.vue";</script><template><div><PostFeed/><PostFeed/><ShareLink url="https://example.com/a" :copier="async()=>true"/><ShareLink url="https://example.com/b" :copier="async()=>false"/></div></template>\n',
  );
  const pair = await view("InteractionPair");
  const ids = find(pair.root, (n) => n.props.id).map((n) => n.props.id);
  assert.equal(new Set(ids).size, ids.length);
  const feeds = byClass(pair, "post-feed");
  assert.equal(feeds.length, 2);
  const firstShipping = find(
    feeds[0],
    (n) => n.type === "button" && text(n).trim() === "Shipping context",
  )[0];
  await click(firstShipping);
  assert.equal(
    find(feeds[0], (n) =>
      String(n.props.class || "").includes("feed-post-copy"),
    ).length,
    1,
  );
  assert.equal(
    find(feeds[1], (n) =>
      String(n.props.class || "").includes("feed-post-copy"),
    ).length,
    3,
  );
  const shares = byClass(pair, "share-control");
  await click(find(shares[0], (n) => n.type === "button")[0]);
  assert(text(shares[0]).includes("Link copied."));
  assert(!text(shares[1]).includes("Link copied."));
  await click(find(shares[1], (n) => n.type === "button")[0]);
  assert(text(shares[1]).includes("Copy unavailable"));
  report(
    "same-app component IDs are unique; search/topic/copy states stay isolated",
  );

  const link = await view("CatalogLink", {
    category: "jackets",
    campaign: "category",
  });
  const a = find(link.root, (n) => n.type === "a")[0];
  assert.equal(a.props.target, "_blank");
  assert.equal(a.props.rel, productRel);
  assert.equal(new URL(a.props.href).searchParams.get("category"), "jackets");
  report("CatalogLink renders exact safe external-link attributes and filters");

  const home = await view("HomePage");
  assert.equal(find(home.root, (n) => n.type === "h1").length, 1);
  assert(text(home.root).includes("Sugargoo Spreadsheet Reddit"));
  for (const item of faq) {
    assert(text(home.root).includes(item.question));
    assert(text(home.root).includes(item.answer));
  }
  assert.equal(find(home.root, (n) => n.type === "img").length, 1);
  assert.equal(feedCount(home), 3);
  const footer = await view("SiteFooter");
  assert.equal(
    byClass(footer, "desk-footer-disclosures")[0].children.filter(
      (n) => n.type === "p",
    ).length,
    2,
  );
  assert.equal(
    find(
      footer.root,
      (n) =>
        n.type === "a" &&
        n.props.href?.startsWith("https://productsite-8wf.pages.dev"),
    ).length,
    35,
  );
  const layout = await readFile(
    new URL("../.vitepress/theme/Layout.vue", import.meta.url),
    "utf8",
  );
  assert(layout.includes('action="/#topics"'));
  assert(layout.includes('name="q"'));
  assert(layout.includes("URLSearchParams(window.location.search)"));
  report(
    "homepage original content/FAQ, exact footer groups and cross-page search form contract",
  );
  console.log(
    `\n${groups} interaction groups passed (real Vue renderer; no browser or pixel-layout claim).`,
  );
} finally {
  for (const { app } of views) app.unmount();
  await cleanup();
  await unlink(pairFile).catch((error) => {
    if (error.code !== "ENOENT") throw error;
  });
}
