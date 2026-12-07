const path = require("path");
const { slugFromFilename } = require("../../lib/liquid-content");

module.exports = {
  layout: "work_detail.liquid",
  eleventyComputed: {
    permalink(data) {
      return `/work_experience/${slugFromFilename(data.page.inputPath)}/`;
    },
  },
};
