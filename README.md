[![Netlify Status](https://api.netlify.com/api/v1/badges/9a621afa-648a-4808-9c30-24c167babe2c/deploy-status)](https://app.netlify.com/sites/alessandroferrari/deploys)

# My Website

Eleventy builds the pages. Markdown posts live in `src/posts` and are rendered with Kramdown, so a new post is a new Markdown file with `title`, `date`, and `tags`.

```bash
bundle install
npm install
npm run build
```

The build writes `dist/`. Netlify runs `bundle install && npm run build` and publishes `dist`.

![Lighthouse report](https://raw.githubusercontent.com/Ferryistaken/website/master/lighthouse-report.png)
