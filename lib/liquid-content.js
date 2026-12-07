const fs = require("fs");
const path = require("path");
const { Liquid } = require("liquidjs");

const ROOT = path.join(__dirname, "..");
const INCLUDES = path.join(ROOT, "src", "_includes");
const ASSETS = path.join(ROOT, "assets");

const IMAGE_EXT = new Set([".jpg", ".jpeg", ".png", ".webp", ".gif"]);

function listImages(folder) {
  const rel = folder.replace(/^\//, "");
  const dir = path.join(ROOT, rel);
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir)
    .filter((name) => IMAGE_EXT.has(path.extname(name).toLowerCase()))
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0))
    .map((name) => {
      const filePath = `/${rel.replace(/\/$/, "")}/${name}`;
      const stem = name.slice(0, -path.extname(name).length);
      return { path: filePath, name: stem };
    });
}

function slugFromSpec(spec) {
  const file = String(spec).trim().split("/").pop().replace(/\.(md|markdown|html)$/, "");
  return file.replace(/^\d{4}-\d{2}-\d{2}-/, "");
}

function createEngine() {
  const engine = new Liquid({
    root: [INCLUDES],
    extname: ".liquid",
    strictFilters: false,
    strictVariables: false,
    greedy: false,
  });

  engine.registerFilter("imagesIn", (folder) => listImages(folder || ""));

  engine.registerTag("post_url", {
    parse(token) {
      this.spec = token.args.trim();
    },
    *render(ctx, emitter) {
      emitter.write(`/${slugFromSpec(this.spec)}/`);
    },
  });

  engine.registerTag("link", {
    parse(token) {
      this.spec = token.args.trim();
    },
    *render(ctx, emitter) {
      emitter.write(`/${slugFromSpec(this.spec)}/`);
    },
  });

  engine.registerTag("include", {
    parse(token) {
      this.args = token.args;
    },
    *render(ctx, emitter) {
      const parsed = parseIncludeArgs(this.args);
      const params = {};
      for (const [key, raw] of parsed.params) {
        params[key] = yield this.liquid.evalValue(raw, ctx);
      }
      const page = yield ctx.get(["page"]);
      const site = yield ctx.get(["site"]);
      const file = includeFile(parsed.file);
      const full = path.join(INCLUDES, file);
      if (!fs.existsSync(full)) return;
      const html = yield this.liquid.renderFile(file, { page, site, include: params });
      emitter.write(html);
    },
  });

  return engine;
}

function includeFile(name) {
  const base = name.replace(/\.html$/, "").replace(/\.liquid$/, "");
  return `${base}.liquid`;
}

function parseIncludeArgs(args) {
  const trimmed = args.trim();
  const fileMatch = trimmed.match(/^(\S+)\s*([\s\S]*)$/);
  const file = fileMatch ? fileMatch[1] : "";
  const rest = fileMatch ? fileMatch[2] : "";
  const params = [];
  const re = /([A-Za-z_][\w.-]*)\s*=\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[^\s]+)/g;
  let match;
  while ((match = re.exec(rest))) params.push([match[1], match[2]]);
  return { file, params };
}

const engine = createEngine();

function renderContent(markdown, page, site) {
  return engine.parseAndRender(markdown, { page, site });
}

function slugFromFilename(filePath) {
  const base = path.basename(filePath).replace(/\.(md|markdown|html)$/i, "");
  return base.replace(/^\d{4}-\d{1,2}-\d{1,2}-/, "");
}

module.exports = { renderContent, listImages, slugFromSpec, slugFromFilename };
