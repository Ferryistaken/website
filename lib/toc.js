function headingToc(html) {
  const re = /<h([1-6])(\s[^>]*)?>([\s\S]*?)<\/h\1>/g;
  const items = [];
  let match;
  while ((match = re.exec(html))) {
    const level = Number(match[1]);
    const attrs = match[2] || "";
    const inner = match[3];
    if (/class="[^"]*\bno_toc\b/.test(attrs)) continue;
    const idMatch = attrs.match(/\sid="([^"]*)"/) || attrs.match(/\sid='([^']*)'/);
    const id = idMatch ? idMatch[1] : "";
    items.push({ level, id, inner });
  }
  if (!items.length) return "";

  // Jekyll-toc sets the minimum level from the first heading, then skips
  // any later heading above that level.
  const floor = items[0].level;
  const kept = items.filter((item) => item.level >= floor);
  items.length = 0;
  items.push(...kept);

  let minHeader = items[0].level;
  let last = 0;
  let out = "";
  let first = true;
  for (const item of items) {
    const curr = item.level;
    if (first) minHeader = curr;
    if (curr > last) out += "<ul>";
    else if (curr < last) {
      const repeat = last - curr;
      for (let i = 0; i < repeat; i++) out += "</li></ul>";
      out += "</li>";
    } else out += "</li>";
    const body = item.id ? `<a href="#${item.id}">${item.inner}</a>` : item.inner;
    out += `<li>${body}`;
    last = curr;
    first = false;
  }
  const repeat = last - (minHeader - 1);
  for (let i = 0; i < repeat; i++) out += "</li></ul>";
  return out;
}

module.exports = { headingToc };
