const fs = require("fs");
const path = require("path");
const { load } = require("../lib/catalog");
const { xmlDate } = require("../lib/dates");

class Sitemap {
  data() {
    return {
      permalink: "sitemap.xml",
      eleventyExcludeFromCollections: true,
    };
  }

  async render() {
    const site = require("./_data/site");
    const { posts, mail, work } = await load();
    const urls = [];
    const add = (loc, lastmod) => urls.push({ loc: site.url + loc, lastmod });

    for (const item of [...mail, ...posts].sort((a, b) => (a.date || 0) - (b.date || 0))) {
      add(item.url, item.xmlDate);
    }
    const now = new Date().toISOString().replace(/\.\d{3}Z$/, "+00:00");
    for (const item of work) add(item.url, now);
    for (const loc of ["/contact/", "/urls/", "/inbox/", "/blog/", "/"]) add(loc, "");
    add("/resume", "");
    add("/tags/", "");
    const pdf = path.join(__dirname, "..", "assets", "af-resume.pdf");
    const pdfDate = xmlDate(fs.statSync(pdf).mtime);
    add("/assets/af-resume.pdf", pdfDate);

    const body = urls
      .map((url) => `<url><loc>${url.loc}</loc>${url.lastmod ? `<lastmod>${url.lastmod}</lastmod>` : ""}</url>`)
      .join("");
    return `<?xml version="1.0" encoding="UTF-8"?><urlset xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9 http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd" xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${body}</urlset>\n`;
  }
}

module.exports = Sitemap;
