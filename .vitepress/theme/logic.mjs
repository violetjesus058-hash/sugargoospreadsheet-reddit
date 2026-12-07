import { categories, brands } from "./catalog-data.js";

const categoryValues = new Set(categories.map(({ value }) => value));
const brandValues = new Set(brands.map(({ value }) => value));
const campaigns = new Set([
  "nav",
  "nav_category",
  "hero",
  "category",
  "comments_category",
  "sidebar",
  "sidebar_category",
  "post_sheet",
  "post_fit",
  "post_shipping",
  "guide",
  "footer_cta",
  "footer_category",
  "footer_brand",
]);
const topics = new Set(["all", "spreadsheets", "fit", "shipping"]);

export function buildCatalogUrl({
  category = "",
  brand = "",
  campaign = "nav",
} = {}) {
  const url = new URL("https://productsite-8wf.pages.dev/");
  url.searchParams.set("view", "styles");
  url.searchParams.set("platform", "sugargoo");
  if (categoryValues.has(category)) url.searchParams.set("category", category);
  if (brandValues.has(brand)) url.searchParams.set("brand", brand);
  url.searchParams.set("utm_source", "sugargoo_reddit_desk");
  url.searchParams.set("utm_medium", "referral");
  url.searchParams.set(
    "utm_campaign",
    campaigns.has(campaign) ? campaign : "nav",
  );
  return url.toString();
}

export function normalizeTopic(value) {
  const topic = typeof value === "string" ? value.trim().toLowerCase() : "all";
  return topics.has(topic) ? topic : "all";
}

export function filterPosts(posts, query = "", topic = "all") {
  if (!Array.isArray(posts)) return [];
  const search =
    typeof query === "string" ? query.trim().slice(0, 200).toLowerCase() : "";
  const selectedTopic = normalizeTopic(topic);

  return posts.filter((post) => {
    if (!post || typeof post !== "object") return false;
    if (
      selectedTopic !== "all" &&
      normalizeTopic(post.topic) !== selectedTopic
    ) {
      return false;
    }
    if (!search) return true;

    const tags = Array.isArray(post.tags) ? post.tags : [post.tags];
    return [post.title, post.description, ...tags].some(
      (value) =>
        typeof value === "string" && value.toLowerCase().includes(search),
    );
  });
}

export async function copyPageLink(url, { clipboard } = {}) {
  try {
    if (typeof url !== "string" || !url.trim()) return false;
    const target =
      clipboard === undefined ? globalThis.navigator?.clipboard : clipboard;
    if (!target || typeof target.writeText !== "function") return false;
    await target.writeText(url);
    return true;
  } catch {
    return false;
  }
}
