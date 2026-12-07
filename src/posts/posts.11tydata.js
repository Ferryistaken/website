const path = require("path");
const { slugFromFilename } = require("../../lib/liquid-content");
const { parseDate, dateFromFilename } = require("../../lib/dates");

module.exports = {
  layout: "post.liquid",
  showDate: true,
  eleventyComputed: {
    permalink(data) {
      return `/${slugFromFilename(data.page.inputPath)}/`;
    },
    date(data) {
      return parseDate(data.date) || dateFromFilename(data.page.inputPath);
    },
  },
};
