const fs = require("fs");
const path = require("path");
const matter = require("gray-matter");
const { renderContent, slugFromFilename } = require("./liquid-content");
const { renderMarkdownBatch } = require("./markdown");
const { parseDate, dateFromFilename, blogDate, tagDate, xmlDate, postDate } = require("./dates");
const site = require("../src/_data/site");

const ROOT = path.join(__dirname, "..");
let pending = null;

function walk(dir) {
  if (!fs.existsSync(dir)) return [];
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

function isMarkdown(file) {
  return /\.(md|markdown)$/i.test(file);
}

function titleizeSlug(slug) {
  return slug
    .split("-")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(" ");
}

function wordCount(html) {
  // Match Liquid's number_of_words, which is Ruby's String#split with no
  // arguments: ASCII whitespace only, leading and trailing runs ignored.
  return String(html || "")
    .trim()
    .split(/[ \t\n\r\f\v]+/)
    .filter(Boolean).length;
}

function readDoc(file, kind) {
  const raw = fs.readFileSync(file, "utf8");
  const parsed = matter(raw);
  const data = parsed.data || {};
  const slug = slugFromFilename(file);
  let url;
  if (kind === "post") url = `/${slug}/`;
  else if (kind === "work") url = `/work_experience/${slug}/`;
  else if (kind === "mail") url = `/mail/${slug}/`;
  else url = data.permalink || `/${slug}/`;
  const date = parseDate(data.date) || (kind === "post" ? dateFromFilename(file) : null);
  const tags = Array.isArray(data.tags) ? data.tags.map(String) : data.tags ? [String(data.tags)] : [];
  const title = data.title != null && String(data.title).trim() ? String(data.title) : titleizeSlug(slug);
  return {
    file: path.resolve(file),
    kind,
    data,
    body: parsed.content,
    slug,
    url,
    date,
    tags,
    title,
    description: data.description || "",
    summary: data.summary || "",
    excerpt: data.excerpt,
    image: data.image || "",
    subject: data.subject || "",
    from: data.from || "",
    to: data.to || "",
    location: data.location || "",
    role: data.role || "",
    duration: data.duration || "",
    logo: data.logo || "",
    lede: data.lede || "",
    subline: data.subline || "",
    asset_note: data.asset_note || "",
  };
}

function load() {
  if (!pending) pending = build();
  return pending;
}

async function build() {
  const posts = walk(path.join(ROOT, "src/posts")).filter(isMarkdown).map((file) => readDoc(file, "post"));
  const work = walk(path.join(ROOT, "src/work")).filter(isMarkdown).map((file) => readDoc(file, "work"));
  const mail = walk(path.join(ROOT, "src/mail")).filter(isMarkdown).map((file) => readDoc(file, "mail"));
  const pages = walk(path.join(ROOT, "src/pages")).filter(isMarkdown).map((file) => readDoc(file, "page"));
  const docs = [...posts, ...work, ...mail, ...pages];
  const rendered = await Promise.all(
    docs.map(async (doc) => {
      if (doc.data.raw) return doc.body.replace(/^\n/, "");
      return renderContent(doc.body, { ...doc.data, title: doc.title, url: doc.url }, { ...site, baseurl: "" });
    })
  );
  const html = renderMarkdownBatch(rendered.map((body, index) => (docs[index].data.raw ? "" : body)));
  rendered.forEach((body, index) => {
    if (docs[index].data.raw) html[index] = body;
  });
  docs.forEach((doc, index) => {
    doc.html = html[index];
    doc.words = wordCount(doc.html);
    doc.blogDate = doc.date ? blogDate(doc.date) : "";
    doc.tagDate = doc.date ? tagDate(doc.date) : "";
    doc.postDate = doc.date ? postDate(doc.date) : "";
    doc.xmlDate = doc.date ? xmlDate(doc.date) : "";
    const firstParagraph = (doc.html.match(/<p>([\s\S]*?)<\/p>/) || [])[1] || "";
    doc.autoExcerpt = firstParagraph;
  });

  const byFile = new Map(docs.map((doc) => [doc.file, doc]));
  const blogPosts = posts
    .filter((post) => !post.tags.includes("noshow"))
    .sort((a, b) => b.date - a.date);
  const mailItems = [...mail].sort((a, b) => a.slug.localeCompare(b.slug));

  const chronological = [...posts].sort((a, b) => a.date - b.date);
  const tagOrder = [];
  const tagMap = new Map();
  for (const post of chronological) {
    for (const tag of post.tags) {
      if (!tagMap.has(tag)) {
        tagMap.set(tag, []);
        tagOrder.push(tag);
      }
      tagMap.get(tag).push(post);
    }
  }
  const tagGroups = tagOrder.map((name) => ({
    name,
    slug: name.toLowerCase(),
    posts: [...tagMap.get(name)].sort((a, b) => b.date - a.date),
  }));

  return { posts, work, mail, pages, docs, byFile, blogPosts, mailItems, tagGroups };
}

async function htmlFor(inputPath) {
  const doc = (await load()).byFile.get(path.resolve(inputPath));
  return doc ? doc.html : "";
}

module.exports = { load, htmlFor };
