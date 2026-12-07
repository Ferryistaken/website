const path = require("path");
const { xmlDate } = require("./dates");

function normalizeWhitespace(value) {
  return String(value || "").replace(/\s+/g, " ").trim();
}

function stripHtml(value) {
  return String(value || "").replace(/<[^>]*>/g, "");
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function truncate(value, length = 200) {
  const text = String(value || "");
  if (text.length <= length) return text;
  return text.slice(0, length - 3) + "...";
}

function firstLongParagraph(html) {
  const parts = String(html || "").split("<p>");
  for (let i = 1; i < parts.length; i++) {
    const text = normalizeWhitespace(stripHtml(parts[i].split("</p>")[0]));
    if (text.length > 40) return text;
  }
  return "";
}

function absolute(site, value) {
  const raw = String(value || "");
  if (/^https?:\/\//.test(raw)) return raw;
  if (raw.startsWith("/")) return site.url + raw;
  return site.url + "/" + raw;
}

function buildHeadMeta(data) {
  const site = data.site;
  let pageUrl = data.page && data.page.url ? data.page.url : "/";
  if (pageUrl === "/resume.html") pageUrl = "/resume";
  const title = data.title == null ? "" : String(data.title);
  const social = title.trim() ? title : site.title;
  let documentTitle = site.title;
  if (pageUrl === "/") documentTitle = social;
  else if (title.trim()) documentTitle = `${title} | ${site.title}`;

  const description = String(data.description || "");
  const summary = String(data.summary || "");
  const inputPath = (data.page && data.page.inputPath) || "";
  const isPost = inputPath.includes(`${path.sep}posts${path.sep}`) || inputPath.includes("/posts/");

  let raw = "";
  if (description.trim().length > 20) raw = description;
  else if (summary.trim().length > 20) raw = summary;
  else if (isPost) raw = firstLongParagraph(data.content || "");

  if (!String(raw).trim()) {
    const excerptSource = data.excerpt != null && String(data.excerpt).trim() ? data.excerpt : data.autoExcerpt || "";
    const excerpt = normalizeWhitespace(stripHtml(excerptSource));
    raw = excerpt.length > 20 ? excerpt : site.description;
  }

  const metaDescription = truncate(normalizeWhitespace(raw), 200);
  const canonical = absolute(site, pageUrl);
  const imageValue = data.image || site.image;
  const shareImage = absolute(site, imageValue);
  const hasOwnImage = Boolean(data.image);
  const ogType = isPost ? "article" : "website";
  const published = data.page && data.page.date ? xmlDate(data.page.date) : data.date ? xmlDate(data.date) : "";

  const lines = [
    `<title>${escapeHtml(documentTitle.trim())}</title>`,
    `<link rel="canonical" href="${canonical}">`,
    `<meta name="description" content="${escapeHtml(metaDescription)}">`,
    `<meta property="og:title" content="${escapeHtml(String(social).trim())}">`,
    `<meta property="og:description" content="${escapeHtml(metaDescription)}">`,
    `<meta property="og:url" content="${canonical}">`,
    `<meta property="og:type" content="${ogType}">`,
    `<meta property="og:image" content="${shareImage}">`,
  ];
  if (!hasOwnImage) {
    lines.push(`<meta property="og:image:width" content="1200">`);
    lines.push(`<meta property="og:image:height" content="630">`);
  }
  lines.push(`<meta property="og:site_name" content="${escapeHtml(site.title)}">`);
  if (ogType === "article" && published) {
    lines.push(`<meta property="article:published_time" content="${published}">`);
  }
  lines.push(
    `<meta name="twitter:card" content="summary_large_image">`,
    `<meta name="twitter:site" content="@${site.author.twitter}">`,
    `<meta name="twitter:creator" content="@${site.author.twitter}">`,
    `<meta name="twitter:title" content="${escapeHtml(String(social).trim())}">`,
    `<meta name="twitter:description" content="${escapeHtml(metaDescription)}">`,
    `<meta name="twitter:image" content="${shareImage}">`
  );
  return lines.join("\n");
}

module.exports = { buildHeadMeta, escapeHtml, normalizeWhitespace, stripHtml };
