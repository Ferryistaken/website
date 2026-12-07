const { slugFromFilename } = require("../../lib/liquid-content");

function titleize(slug) {
  return slug
    .split("-")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(" ");
}

module.exports = {
  layout: "mail.liquid",
  eleventyComputed: {
    permalink(data) {
      return `/mail/${slugFromFilename(data.page.inputPath)}/`;
    },
    title(data) {
      if (data.title && String(data.title).trim()) return data.title;
      return titleize(slugFromFilename(data.page.inputPath));
    },
  },
};
