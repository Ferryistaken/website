[![Netlify Status](https://api.netlify.com/api/v1/badges/9a621afa-648a-4808-9c30-24c167babe2c/deploy-status)](https://app.netlify.com/sites/alessandroferrari/deploys)

# My Website

The site is built by a small C program (`ssg.c`) and a Makefile. Markdown posts live in `posts/` with a `title`, `date`, and `tags` in the front matter. `make` needs a C compiler, make, and a POSIX shell. It writes `out/`. Netlify runs `make` and publishes `out`.

```bash
make
```

![Lighthouse report](https://raw.githubusercontent.com/Ferryistaken/website/master/lighthouse-report.png)
