const path = require("path");
const { htmlFor, load } = require("./lib/catalog");
const { buildHeadMeta } = require("./lib/meta");
const { headingToc } = require("./lib/toc");
const { postDate } = require("./lib/dates");

function anchorH4(html) {
  return String(html || "").replace(/<h4(\s[^>]*)?>/g, (full, attrs = "") => {
    const id = (String(attrs).match(/\sid="([^"]*)"/) || [])[1] || "";
    const anchor = id
      ? `<a href="#${id}" class="anchor-head"></a>`
      : `<a class="anchor-head"></a>`;
    return `<h4${attrs}>${anchor}`;
  });
}

module.exports = function (eleventyConfig) {
  eleventyConfig.addPassthroughCopy({ assets: "assets" });
  eleventyConfig.addPassthroughCopy({ "robots.txt": "robots.txt" });
  eleventyConfig.addPassthroughCopy({ "favicon.ico": "favicon.ico" });
  eleventyConfig.addPassthroughCopy({ "browserconfig.xml": "browserconfig.xml" });
  eleventyConfig.addPassthroughCopy({ "src/well-known": ".well-known" });

  eleventyConfig.addFilter("postDate", (value) => postDate(value));
  eleventyConfig.addFilter("mailDate", (value) => {
    const dt = value instanceof Date ? value : new Date(value);
    if (Number.isNaN(dt.getTime())) return "";
    const p = (n) => String(n).padStart(2, "0");
    return `${dt.getUTCFullYear()}-${p(dt.getUTCMonth() + 1)}-${p(dt.getUTCDate())} ${p(dt.getUTCHours())}:${p(dt.getUTCMinutes())}:${p(dt.getUTCSeconds())}`;
  });
  eleventyConfig.addFilter("toc", (content) => headingToc(content || ""));
  eleventyConfig.addFilter("anchorH4", anchorH4);

  eleventyConfig.addLiquidShortcode("headMeta", async function () {
    const site = require("./src/_data/site");
    const ctx = this.ctx;
    const get = (key) => {
      if (this[key] != null) return this[key];
      if (ctx && typeof ctx.getSync === "function") {
        try { return ctx.getSync([key]); } catch (err) { return undefined; }
      }
      return undefined;
    };
    const page = get("page") || {};
    const cat = await load();
    const doc = page.inputPath ? cat.byFile.get(path.resolve(page.inputPath)) : null;
    return buildHeadMeta({
      site,
      page,
      title: get("title"),
      description: get("description"),
      summary: get("summary"),
      excerpt: get("excerpt"),
      autoExcerpt: doc ? doc.autoExcerpt : "",
      image: get("image"),
      content: get("content") || (doc ? doc.html : ""),
      date: page.date,
    });
  });

  const compile = function (inputContent, inputPath) {
    return async () => htmlFor(inputPath);
  };
  eleventyConfig.addTemplateFormats("markdown");
  eleventyConfig.addExtension("md", { compile });
  eleventyConfig.addExtension("markdown", { compile });

  eleventyConfig.on("eleventy.before", async () => {
    await load();
  });

  // Jekyll's HTML compressor splits on `<pre` and drops a chunk that contains
  // more than one `</pre>`. A mail note whose code block sits inside the
  // layout's `<pre>` is cut off at the inner tag. Reproduce that output.
  eleventyConfig.addTransform("jekyll-nested-pre", function (content) {
    if (!this.outputPath || !this.outputPath.endsWith(".html") || !content.includes("<pre")) return content;
    const parts = content.split("<pre");
    if (!parts.some((part, index) => index > 0 && part.split("</pre>").length >= 3)) return content;
    let out = "";
    for (const part of parts) {
      const pres = part.split("</pre>");
      if (pres.length === 2) out += "<pre" + pres[0] + "</pre>" + pres[1].split(" ").join(" ");
      else if (pres.length === 1) out += pres[0].split(" ").join(" ");
    }
    return out;
  });

  return {
    dir: {
      input: "src",
      output: "dist",
      includes: "_includes",
      layouts: "_layouts",
      data: "_data",
    },
    markdownTemplateEngine: false,
    htmlTemplateEngine: "liquid",
    pathPrefix: "/",
  };
};
