#!/usr/bin/env ruby
# Read a JSON array of markdown strings on stdin, write a JSON array of HTML.
require "json"
require "kramdown"
require "kramdown-parser-gfm"

opts = {
  input: "GFM",
  auto_ids: true,
  entity_output: :as_char,
  smart_quotes: "lsquo,rsquo,ldquo,rdquo",
  hard_wrap: false,
  syntax_highlighter: "rouge",
  syntax_highlighter_opts: {
    default_lang: "plaintext",
    guess_lang: true,
  },
  footnote_nr: 1,
  show_warnings: false,
}

docs = JSON.parse($stdin.read)
html = docs.map { |md| Kramdown::Document.new(md.to_s, opts).to_html }
$stdout.write(JSON.generate(html))
