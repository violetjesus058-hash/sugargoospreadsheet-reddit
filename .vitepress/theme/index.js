import Layout from "./Layout.vue";
import CatalogLink from "./CatalogLink.vue";
import "./style.css";
export default {
  Layout,
  enhanceApp({ app }) {
    app.component("CatalogLink", CatalogLink);
  },
};
