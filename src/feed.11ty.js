const { load } = require("../lib/catalog");

function smartify(text) {
  let out = "";
  let doubleOpen = true;
  for (const ch of String(text || "")) {
    if (ch === '"') {
      out += doubleOpen ? "\u201c" : "\u201d";
      doubleOpen = !doubleOpen;
    } else if (ch === "'") out += "\u2019";
    else out += ch;
  }
  return out;
}

function xml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

class Feed {
  data() {
    return {
      permalink: "feed.xml",
      eleventyExcludeFromCollections: true,
    };
  }

  async render() {
    const { blogPosts } = await load();
    const site = require("./_data/site");
    const entries = [...blogPosts].sort((a, b) => b.date - a.date).slice(0, 10);
    const updated = new Date().toISOString().replace(/\.\d{3}Z$/, "+00:00");
    const parts = [];
    parts.push(`<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en-US"><generator uri="https://www.11ty.dev/">Eleventy</generator><link href="${site.url}/feed.xml" rel="self" type="application/atom+xml" /><link href="${site.url}/" rel="alternate" type="text/html" hreflang="en-US" /><updated>${updated}</updated><id>${site.url}/feed.xml</id><title type="html">${xml(smartify(site.title))}</title><subtitle>${xml(site.description)}</subtitle><author><name>${xml(site.author.name)}</name><email>${xml(site.author.email)}</email></author>`);
    for (const post of entries) {
      const title = smartify(post.title);
      const href = site.url + post.url;
      const id = site.url + post.url.replace(/\/$/, "");
      const summary = post.description || require("../lib/meta").normalizeWhitespace(require("../lib/meta").stripHtml(post.autoExcerpt || ""));
      parts.push(`<entry><title type="html">${xml(title)}</title><link href="${href}" rel="alternate" type="text/html" title="${xml(title)}" /><published>${post.xmlDate}</published><updated>${post.xmlDate}</updated><id>${id}</id><content type="html" xml:base="${href}"><![CDATA[${post.html.trim().replace(/]]>/g, "]]]]><![CDATA[>")}]]></content><author><name>${xml(site.author.name)}</name><email>${xml(site.author.email)}</email></author>${post.tags.map((tag) => `<category term="${xml(tag)}" />`).join("")}${summary ? `<summary type="html"><![CDATA[${summary}]]></summary>` : ""}</entry>`);
    }
    parts.push(`</feed>`);
    return parts.join("");
  }
}

module.exports = Feed;
