export const siteName = "Sugargoo Spreadsheet Reddit";
export const domain = "https://sugargoospreadsheet-reddit.com";
export const topics = [
  { id: "all", label: "All notes" },
  { id: "spreadsheets", label: "Spreadsheets" },
  { id: "fit", label: "Fit & sizing" },
  { id: "shipping", label: "Shipping context" },
];
export const posts = [
  {
    id: "sheet",
    topic: "spreadsheets",
    label: "Spreadsheets",
    mark: "01",
    title: "What makes a spreadsheet worth your time?",
    description:
      "Separate a useful starting point from a claim you still need to check. The size of a list is not its strongest signal.",
    href: "/posts/reading-a-spreadsheet",
    tags: ["links", "sources", "spreadsheet", "catalog", "QC", "evidence"],
    takeaway: "Start with the original listing, not the headline number.",
  },
  {
    id: "fit",
    topic: "fit",
    label: "Fit & sizing",
    mark: "02",
    title: "Same item. Different fit reviews. Now what?",
    description:
      "Two people can describe the same garment differently without either being wrong. Look for the conditions behind the recommendation.",
    href: "/posts/when-fit-reviews-disagree",
    tags: ["size", "fit", "measurements", "reviews", "clothing", "jackets"],
    takeaway:
      "Compare the garment and the preferred fit, not just the size label.",
  },
  {
    id: "shipping",
    topic: "shipping",
    label: "Shipping context",
    mark: "03",
    title: "A shipping screenshot is not a quote.",
    description:
      "Destination, route, packaging and billing weight change the comparison. A low total without that context can tell you very little.",
    href: "/posts/shipping-screenshots-need-context",
    tags: ["shipping", "cost", "weight", "parcel", "consolidation", "fees"],
    takeaway: "A comparable parcel matters more than a dramatic price.",
  },
];
export const faq = [
  {
    question: "Is this Reddit or an official Sugargoo community?",
    answer:
      "No. Threadfinds is an independent English editorial and product-navigation site. We are not Reddit, a subreddit, Sugargoo or a seller. The community-style layout is a reading framework, not a live forum.",
  },
  {
    question: "Can I post, vote or comment here?",
    answer:
      "The category comments are written by our editorial desk, not visitors. The up/down control reflects only your own choice during this visit, not a public vote total. There are no visitor accounts or comment submissions here; join the linked Discord for discussion.",
  },
  {
    question: "Where do the product links go?",
    answer:
      "They open a separate third-party catalog with Sugargoo selected. Category and brand filters may be included. Check the current original listing, available reference images and seller terms before ordering.",
  },
  {
    question: "Do community recommendations prove quality or fit?",
    answer:
      "No. An experience can be useful while still depending on a particular size, batch, date or preference. Reference QC photos are not the photos of your own order and do not prove authenticity or hidden performance.",
  },
  {
    question: "Why can a final order cost more than a shared price?",
    answer:
      "The item and domestic delivery are only part of a purchase. International shipping is arranged separately, and packaging, service fees, destination taxes or optional services may add cost. Compare current terms for your own parcel.",
  },
  {
    question: "Can Discord handle my refund or order complaint?",
    answer:
      "Discord is for finding products and discussing after-sales experiences, not official agent support. Only the relevant seller or agent can act on your order. Use their account support and do not share payment details or addresses publicly.",
  },
];
