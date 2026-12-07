const { spawnSync } = require("child_process");
const path = require("path");

const RUBY = path.join(__dirname, "..", "scripts", "render-markdown.rb");

function renderMarkdownBatch(docs) {
  if (!docs.length) return [];
  const result = spawnSync("bundle", ["exec", "ruby", RUBY], {
    input: JSON.stringify(docs),
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
    cwd: path.join(__dirname, ".."),
  });
  if (result.status !== 0) {
    throw new Error(result.stderr || "kramdown failed");
  }
  return JSON.parse(result.stdout);
}

module.exports = { renderMarkdownBatch };
