[![Netlify Status](https://api.netlify.com/api/v1/badges/9a621afa-648a-4808-9c30-24c167babe2c/deploy-status)](https://app.netlify.com/sites/alessandroferrari/deploys)

# My Website

The site is built by `ssg.c` and a Makefile. `make` needs a C compiler, make, and a POSIX shell. It writes `out/`. Netlify runs `make` and publishes `out`.

Posts live in `posts/` with `title`, `date`, and `tags` in the front matter. The current posts are stored as HTML (`raw: true`) so the pages stay exact. A new post can be Markdown; md4c renders it.

```bash
make
```

![Lighthouse report](https://raw.githubusercontent.com/Ferryistaken/website/master/lighthouse-report.png)
