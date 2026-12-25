/* ssg — static site generator. make && ./ssg out
 * Pages with raw: true are copied as HTML. Anything else is CommonMark (md4c).
 */
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>

#include "md4c-html.h"

#define SITE_URL "https://alessandroferrari.live"
#define SITE_TITLE "Alessandro Ferrari's Website"
#define SITE_DESC "Alessandro Ferrari, Eng @ Until Labs. Narrowing the gap between computing and biology."
#define SITE_IMAGE "/assets/img/og.png"
#define MAX_DOCS 96
#define MAX_TAGS 24

static const char *ANALYTICS =
    "<!-- Google tag (gtag.js) -->\n"
    "<script async src=\"https://www.googletagmanager.com/gtag/js?id=G-86MD3VSW50\"></script>\n"
    "<script>\n"
    "  window.dataLayer = window.dataLayer || [];\n"
    "  function gtag(){dataLayer.push(arguments);}\n"
    "  gtag('js', new Date());\n"
    "  gtag('config', 'G-86MD3VSW50');\n"
    "</script>\n"
    "<script data-goatcounter=\"https://ferry.goatcounter.com/count\" async src=\"//gc.zgo.at/count.js\"></script>\n";

static const char *MONTHS[] = {
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"};
static const char *MONTHS_S[] = {
    "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"};

typedef struct {
    char *d;
    size_t n, cap;
} Buf;

typedef struct Doc Doc;
struct Doc {
    char *src;
    char *kind;
    char *layout;
    char *slug;
    char *url;
    char *title;
    char *date;
    char *description;
    char *blurb;
    char *summary;
    char *excerpt;
    char *image;
    char *subject;
    char *from;
    char *to;
    char *location;
    char *role;
    char *duration;
    char *logo;
    char *permalink;
    char *tags[MAX_TAGS];
    int ntags;
    int raw;
    int show_date;
    int words_set;
    char *html;
    int words;
};

static Doc docs[MAX_DOCS];
static int ndocs;
static char *tmpl_post, *tmpl_home, *tmpl_blog, *tmpl_header, *tmpl_nav, *tmpl_footer;

static void die(const char *m)
{
    fprintf(stderr, "ssg: %s\n", m);
    exit(1);
}

static void *xmalloc(size_t n)
{
    void *p = malloc(n ? n : 1);
    if (!p)
        die("out of memory");
    return p;
}

static char *xstrdup(const char *s)
{
    size_t n = strlen(s) + 1;
    char *p = xmalloc(n);
    memcpy(p, s, n);
    return p;
}

static void bput(Buf *b, const char *s, size_t n)
{
    if (b->n + n + 1 > b->cap) {
        size_t c = b->cap ? b->cap : 256;
        while (b->n + n + 1 > c)
            c *= 2;
        b->d = realloc(b->d, c);
        if (!b->d)
            die("out of memory");
        b->cap = c;
    }
    memcpy(b->d + b->n, s, n);
    b->n += n;
    b->d[b->n] = 0;
}

static void bputs(Buf *b, const char *s) { bput(b, s, strlen(s)); }
static void bputc(Buf *b, char c) { bput(b, &c, 1); }

static char *read_file(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f)
        return NULL;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *s = xmalloc((size_t)n + 1);
    if (n && fread(s, 1, (size_t)n, f) != (size_t)n)
        die("read failed");
    s[n] = 0;
    fclose(f);
    return s;
}

static void write_file(const char *path, const char *data)
{
    char tmp[1024];
    snprintf(tmp, sizeof tmp, "%s", path);
    for (char *p = tmp + 1; *p; p++) {
        if (*p == '/') {
            *p = 0;
            mkdir(tmp, 0755);
            *p = '/';
        }
    }
    FILE *f = fopen(path, "w");
    if (!f)
        die(path);
    fputs(data ? data : "", f);
    fclose(f);
}

static char *subst(const char *tmpl, const char **keys, const char **vals, int nk)
{
    Buf b = {0};
    const char *s = tmpl;
    while (*s) {
        if (s[0] == '@' && s[1] == '@') {
            const char *e = strstr(s + 2, "@@");
            if (!e) {
                bputs(&b, s);
                break;
            }
            size_t len = (size_t)(e - (s + 2));
            int hit = 0;
            for (int i = 0; i < nk; i++) {
                if (strlen(keys[i]) == len && strncmp(keys[i], s + 2, len) == 0) {
                    if (vals[i])
                        bputs(&b, vals[i]);
                    hit = 1;
                    break;
                }
            }
            if (!hit)
                bput(&b, s, (size_t)(e + 2 - s));
            s = e + 2;
            continue;
        }
        bputc(&b, *s++);
    }
    return b.d;
}

static const char *kv(const char **k, const char **v, int n, const char *key)
{
    for (int i = 0; i < n; i++)
        if (strcmp(k[i], key) == 0)
            return v[i] ? v[i] : "";
    return "";
}

/* ---- front matter ----------------------------------------------------- */

static char *unquote(char *s)
{
    size_t n = strlen(s);
    while (n && isspace((unsigned char)s[n - 1]))
        s[--n] = 0;
    while (*s && isspace((unsigned char)*s))
        s++;
    if ((*s == '"' || *s == '\'') && s[0] && s[strlen(s) - 1] == *s) {
        s[strlen(s) - 1] = 0;
        s++;
    }
    /* YAML \" inside a quoted scalar */
    char *w = s;
    for (char *r = s; *r; r++) {
        if (*r == '\\' && (r[1] == '"' || r[1] == '\\'))
            r++;
        *w++ = *r;
    }
    *w = 0;
    return s;
}

static void add_tag(Doc *d, const char *t)
{
    while (*t && isspace((unsigned char)*t))
        t++;
    size_t n = strlen(t);
    while (n && isspace((unsigned char)t[n - 1]))
        n--;
    if (!n || d->ntags >= MAX_TAGS)
        return;
    char *s = xmalloc(n + 1);
    memcpy(s, t, n);
    s[n] = 0;
    d->tags[d->ntags++] = s;
}

static void parse_tags(Doc *d, const char *v)
{
    const char *p = strchr(v, '[');
    if (!p)
        p = v;
    else
        p++;
    char buf[256];
    int n = 0;
    for (; *p && *p != ']'; p++) {
        if (*p == ',') {
            buf[n] = 0;
            add_tag(d, buf);
            n = 0;
        } else if (n < (int)sizeof buf - 1) {
            buf[n++] = *p;
        }
    }
    buf[n] = 0;
    add_tag(d, buf);
}

static int has_tag(const Doc *d, const char *t)
{
    for (int i = 0; i < d->ntags; i++)
        if (strcmp(d->tags[i], t) == 0)
            return 1;
    return 0;
}

static void set_field(Doc *d, const char *key, char *val)
{
    val = unquote(val);
    if (!strcmp(key, "title"))
        d->title = xstrdup(val);
    else if (!strcmp(key, "date"))
        d->date = xstrdup(val);
    else if (!strcmp(key, "description"))
        d->description = xstrdup(val);
    else if (!strcmp(key, "summary"))
        d->summary = xstrdup(val);
    else if (!strcmp(key, "excerpt"))
        d->excerpt = xstrdup(val);
    else if (!strcmp(key, "image"))
        d->image = xstrdup(val);
    else if (!strcmp(key, "layout"))
        d->layout = xstrdup(val);
    else if (!strcmp(key, "permalink"))
        d->permalink = xstrdup(val);
    else if (!strcmp(key, "subject"))
        d->subject = xstrdup(val);
    else if (!strcmp(key, "from"))
        d->from = xstrdup(val);
    else if (!strcmp(key, "to"))
        d->to = xstrdup(val);
    else if (!strcmp(key, "location"))
        d->location = xstrdup(val);
    else if (!strcmp(key, "role"))
        d->role = xstrdup(val);
    else if (!strcmp(key, "duration"))
        d->duration = xstrdup(val);
    else if (!strcmp(key, "logo"))
        d->logo = xstrdup(val);
    else if (!strcmp(key, "tags"))
        parse_tags(d, val);
    else if (!strcmp(key, "raw") && !strcmp(val, "true"))
        d->raw = 1;
    else if (!strcmp(key, "words")) {
        d->words = atoi(val);
        d->words_set = 1;
    }
}

static void parse_front(Doc *d, const char *fm)
{
    const char *p = fm;
    char key[64] = {0};
    Buf val = {0};
    int fold = 0;
    while (*p) {
        const char *nl = strchr(p, '\n');
        if (!nl)
            nl = p + strlen(p);
        size_t len = (size_t)(nl - p);
        char *line = xmalloc(len + 1);
        memcpy(line, p, len);
        line[len] = 0;
        p = *nl ? nl + 1 : nl;
        if (fold) {
            if (line[0] == ' ' || line[0] == '\t') {
                bputc(&val, ' ');
                bputs(&val, line + 1);
                free(line);
                continue;
            }
            set_field(d, key, val.d ? val.d : (char *)"");
            free(val.d);
            val = (Buf){0};
            fold = 0;
        }
        char *colon = strchr(line, ':');
        if (!colon) {
            free(line);
            continue;
        }
        size_t kn = (size_t)(colon - line);
        if (kn >= sizeof key)
            kn = sizeof key - 1;
        memcpy(key, line, kn);
        key[kn] = 0;
        char *v = colon + 1;
        while (*v == ' ')
            v++;
        if (!strcmp(v, ">") || !strcmp(v, ">-") || !strcmp(v, "|")) {
            fold = 1;
            free(line);
            continue;
        }
        set_field(d, key, v);
        free(line);
    }
    if (fold)
        set_field(d, key, val.d ? val.d : (char *)"");
    free(val.d);
    if (!d->title)
        d->title = xstrdup("");
    if (!d->date)
        d->date = xstrdup("");
    if (!d->description)
        d->description = xstrdup("");
    if (!d->summary)
        d->summary = xstrdup("");
    if (!d->excerpt)
        d->excerpt = xstrdup("");
    if (!d->image)
        d->image = xstrdup("");
    if (!d->subject)
        d->subject = xstrdup("");
    if (!d->from)
        d->from = xstrdup("");
    if (!d->to)
        d->to = xstrdup("");
    if (!d->location)
        d->location = xstrdup("");
    if (!d->role)
        d->role = xstrdup("");
    if (!d->duration)
        d->duration = xstrdup("");
    if (!d->logo)
        d->logo = xstrdup("");
    if (!d->permalink)
        d->permalink = xstrdup("");
    if (!d->layout)
        d->layout = xstrdup("");
}

static void slug_of(const char *path, char *out, size_t n)
{
    const char *base = strrchr(path, '/');
    base = base ? base + 1 : path;
    snprintf(out, n, "%s", base);
    char *dot = strrchr(out, '.');
    if (dot)
        *dot = 0;
    /* YYYY-MM-DD- or YYYY-M-D- */
    int y, m, d;
    char rest[512];
    if (sscanf(out, "%d-%d-%d-%511s", &y, &m, &d, rest) == 4)
        snprintf(out, n, "%s", rest);
}

static void titleize(const char *slug, char *out, size_t n)
{
    size_t i = 0;
    int up = 1;
    for (const char *s = slug; *s && i + 1 < n; s++) {
        if (*s == '-') {
            up = 1;
            continue;
        }
        out[i++] = up ? (char)toupper((unsigned char)*s) : (char)tolower((unsigned char)*s);
        up = 0;
    }
    out[i] = 0;
}

/* ---- markdown --------------------------------------------------------- */

static void on_html(const MD_CHAR *text, MD_SIZE size, void *ud)
{
    bput((Buf *)ud, text, size);
}

/* md4c treats _ as emphasis and \| as an escaped pipe, which breaks $...$ math.
 * Posts that opt in with class="math-block" get those spans held out of the parser. */
typedef struct {
    char *text;
} MathHold;

static int math_skip_region(const char *s, const char **end, const char *open, const char *close)
{
    size_t n = strlen(open);
    if (strncmp(s, open, n) != 0)
        return 0;
    const char *q = strstr(s + n, close);
    *end = q ? q + strlen(close) : s + strlen(s);
    return 1;
}

static char *protect_math(const char *md, MathHold **holds, int *nhold)
{
    Buf out = {0};
    MathHold *list = NULL;
    int n = 0, cap = 0;
    const char *s = md;
    int fence = 0;
    while (*s) {
        if (!fence && (s == md || s[-1] == '\n') && strncmp(s, "```", 3) == 0) {
            fence = 1;
            bputs(&out, "```");
            s += 3;
            continue;
        }
        if (fence) {
            if ((s == md || s[-1] == '\n') && strncmp(s, "```", 3) == 0)
                fence = 0;
            bputc(&out, *s++);
            continue;
        }
        const char *skip_end = NULL;
        if (math_skip_region(s, &skip_end, "<script", "</script>") ||
            math_skip_region(s, &skip_end, "<style", "</style>")) {
            bput(&out, s, (size_t)(skip_end - s));
            s = skip_end;
            continue;
        }
        if (*s == '`') {
            const char *q = strchr(s + 1, '`');
            if (q) {
                bput(&out, s, (size_t)(q - s + 1));
                s = q + 1;
                continue;
            }
        }
        if (s[0] == '$') {
            int display = s[1] == '$';
            const char *start = s;
            const char *p = s + (display ? 2 : 1);
            const char *close = NULL;
            while (*p) {
                if (!display && (*p == '\n' || *p == '$')) {
                    if (*p == '$')
                        close = p;
                    break;
                }
                if (display && p[0] == '$' && p[1] == '$') {
                    close = p;
                    break;
                }
                p++;
            }
            if (close && close > start + (display ? 2 : 1)) {
                size_t len = (size_t)((close + (display ? 2 : 1)) - start);
                if (n == cap) {
                    cap = cap ? cap * 2 : 16;
                    list = realloc(list, (size_t)cap * sizeof *list);
                    if (!list)
                        die("out of memory");
                }
                list[n].text = xmalloc(len + 1);
                memcpy(list[n].text, start, len);
                list[n].text[len] = 0;
                char ph[32];
                snprintf(ph, sizeof ph, "@@MATHHOLD%d@@", n);
                bputs(&out, ph);
                n++;
                s = close + (display ? 2 : 1);
                continue;
            }
        }
        bputc(&out, *s++);
    }
    *holds = list;
    *nhold = n;
    if (!out.d)
        bputs(&out, "");
    return out.d;
}

static void html_escape_put(Buf *b, const char *s)
{
    for (; *s; s++) {
        if (*s == '&')
            bputs(b, "&amp;");
        else if (*s == '<')
            bputs(b, "&lt;");
        else if (*s == '>')
            bputs(b, "&gt;");
        else
            bputc(b, *s);
    }
}

static char *restore_math(const char *html, MathHold *holds, int nhold)
{
    Buf out = {0};
    const char *s = html ? html : "";
    while (*s) {
        if (strncmp(s, "@@MATHHOLD", 10) == 0) {
            char *end = NULL;
            long idx = strtol(s + 10, &end, 10);
            if (end && strncmp(end, "@@", 2) == 0 && idx >= 0 && idx < nhold) {
                html_escape_put(&out, holds[idx].text);
                s = end + 2;
                continue;
            }
        }
        bputc(&out, *s++);
    }
    if (!out.d)
        bputs(&out, "");
    return out.d;
}

/* Kramdown emits tight lists: no <p> wrapper inside an <li> that holds one paragraph. */
static char *render_md(const char *md)
{
    if (!md)
        md = "";
    MathHold *holds = NULL;
    int nhold = 0;
    char *prepared = NULL;
    const char *src = md;
    if (strstr(md, "math-block")) {
        prepared = protect_math(md, &holds, &nhold);
        src = prepared;
    }
    Buf b = {0};
    unsigned flags = MD_FLAG_TABLES | MD_FLAG_STRIKETHROUGH | MD_FLAG_PERMISSIVEAUTOLINKS;
    if (md_html(src, (MD_SIZE)strlen(src), on_html, &b, flags, 0) != 0)
        die("markdown");
    if (!b.d)
        bputs(&b, "");
    free(prepared);
    if (!nhold)
        return b.d;
    char *restored = restore_math(b.d, holds, nhold);
    free(b.d);
    for (int i = 0; i < nhold; i++)
        free(holds[i].text);
    free(holds);
    return restored;
}

static int word_count(const char *s)
{
    int n = 0, in = 0;
    if (!s)
        return 0;
    for (; *s; s++) {
        if (*s == ' ' || *s == '\t' || *s == '\n' || *s == '\r' || *s == '\f' || *s == '\v')
            in = 0;
        else if (!in) {
            in = 1;
            n++;
        }
    }
    return n;
}

/* Smart punctuation in Markdown, outside code fences, inline code, and HTML tags.
 * Apostrophes become ’, -- between words becomes an en dash, " toggles “ ”. */
/* Smart quotes in HTML text nodes, outside code and pre. */
static void slugify(const char *inner, char *out, size_t n)
{
    size_t i = 0;
    int dash = 1;
    int tag = 0;
    for (const char *s = inner; *s && i + 1 < n; s++) {
        if (*s == '<') {
            tag = 1;
            continue;
        }
        if (tag) {
            if (*s == '>')
                tag = 0;
            continue;
        }
        unsigned char c = (unsigned char)*s;
        if (c >= 'A' && c <= 'Z')
            c = (unsigned char)(c - 'A' + 'a');
        if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
            out[i++] = (char)c;
            dash = 0;
        } else if (!dash && (c == ' ' || c == '-' || c == '\n' || c == '\t')) {
            out[i++] = '-';
            dash = 1;
        }
    }
    while (i && out[i - 1] == '-')
        i--;
    out[i] = 0;
}

/* Jekyll's HTML compressor drops a chunk that contains more than one </pre>. */
static char *nested_pre(const char *html)
{
    const char *parts[64];
    int np = 0;
    parts[np++] = html;
    for (const char *s = html; (s = strstr(s, "<pre")) && np < 64; s += 4)
        parts[np++] = s + 4;
    int drop = 0;
    for (int i = 1; i < np; i++) {
        const char *end = (i + 1 < np) ? parts[i + 1] - 4 : parts[i] + strlen(parts[i]);
        int closes = 0;
        for (const char *q = parts[i]; q < end; q++)
            if (!strncmp(q, "</pre>", 6))
                closes++;
        if (closes >= 2)
            drop = 1;
    }
    if (!drop)
        return xstrdup(html);
    Buf o = {0};
    for (int i = 0; i < np; i++) {
        const char *start = parts[i];
        const char *end = (i + 1 < np) ? parts[i + 1] - 4 : start + strlen(start);
        int closes = 0;
        const char *first = NULL;
        for (const char *q = start; q + 6 <= end; q++) {
            if (!strncmp(q, "</pre>", 6)) {
                if (!first)
                    first = q;
                closes++;
            }
        }
        if (closes >= 2)
            continue;
        if (closes == 1 && first) {
            if (i > 0)
                bputs(&o, "<pre");
            bput(&o, start, (size_t)(first - start));
            bputs(&o, "</pre>");
            bput(&o, first + 6, (size_t)(end - (first + 6)));
        } else {
            bput(&o, start, (size_t)(end - start));
        }
    }
    if (!o.d)
        bputs(&o, "");
    return o.d;
}

/* ---- meta ------------------------------------------------------------- */

static void norm_ws(const char *in, char *out, size_t n)
{
    size_t i = 0;
    int sp = 1;
    for (const char *s = in; *s && i + 1 < n; s++) {
        if (isspace((unsigned char)*s)) {
            if (!sp) {
                out[i++] = ' ';
                sp = 1;
            }
        } else {
            out[i++] = *s;
            sp = 0;
        }
    }
    while (i && out[i - 1] == ' ')
        i--;
    out[i] = 0;
}

static void strip_tags(const char *in, char *out, size_t n)
{
    size_t i = 0;
    int tag = 0;
    for (const char *s = in; *s && i + 1 < n; s++) {
        if (*s == '<') {
            tag = 1;
            continue;
        }
        if (tag) {
            if (*s == '>')
                tag = 0;
            continue;
        }
        out[i++] = *s;
    }
    out[i] = 0;
}

static char *html_escape(const char *s)
{
    Buf b = {0};
    for (; s && *s; s++) {
        if (*s == '&')
            bputs(&b, "&amp;");
        else if (*s == '<')
            bputs(&b, "&lt;");
        else if (*s == '>')
            bputs(&b, "&gt;");
        else if (*s == '"')
            bputs(&b, "&quot;");
        else if (*s == '\'')
            bputs(&b, "&#39;");
        else
            bputc(&b, *s);
    }
    if (!b.d)
        bputs(&b, "");
    return b.d;
}

/* Liquid's truncate counts Unicode characters, and the 200 includes "...". */
static void truncate_200(char *s)
{
    int n = 0;
    char *p = s;
    char *cut = NULL;
    while (*p) {
        if (n == 197)
            cut = p;
        unsigned char c = (unsigned char)*p;
        int w = 1;
        if ((c & 0xE0) == 0xC0)
            w = 2;
        else if ((c & 0xF0) == 0xE0)
            w = 3;
        else if ((c & 0xF8) == 0xF0)
            w = 4;
        p += w;
        n++;
    }
    if (n <= 200 || !cut)
        return;
    memcpy(cut, "...", 4);
}

static void first_p(const char *html, char *out, size_t n)
{
    out[0] = 0;
    const char *p = html ? strstr(html, "<p>") : NULL;
    if (!p)
        return;
    p += 3;
    const char *e = strstr(p, "</p>");
    if (!e)
        return;
    size_t ln = (size_t)(e - p);
    char *tmp = xmalloc(ln + 1);
    memcpy(tmp, p, ln);
    tmp[ln] = 0;
    char plain[4096];
    strip_tags(tmp, plain, sizeof plain);
    free(tmp);
    norm_ws(plain, out, n);
}

static void xml_date(const char *iso, char *out, size_t n)
{
    /* 2021-05-01T10:27:17Z -> 2021-05-01T10:27:17+00:00 */
    if (strlen(iso) >= 20 && iso[10] == 'T') {
        snprintf(out, n, "%.19s+00:00", iso);
        return;
    }
    snprintf(out, n, "%s", iso);
}

static void blog_date(const char *iso, char *out, size_t n)
{
    if (strlen(iso) >= 16 && iso[10] == 'T')
        snprintf(out, n, "%.10s %.5s", iso, iso + 11);
    else
        snprintf(out, n, "%s", iso);
}

static void long_date(const char *iso, char *out, size_t n)
{
    int y = 0, m = 0, d = 0;
    if (sscanf(iso, "%d-%d-%d", &y, &m, &d) == 3 && m >= 1 && m <= 12)
        snprintf(out, n, "%s %02d, %d", MONTHS[m - 1], d, y);
    else
        out[0] = 0;
}

static void tag_date(const char *iso, char *out, size_t n)
{
    int y = 0, m = 0, d = 0;
    if (sscanf(iso, "%d-%d-%d", &y, &m, &d) == 3 && m >= 1 && m <= 12)
        snprintf(out, n, "%s %02d", MONTHS_S[m - 1], d);
    else
        out[0] = 0;
}

static char *build_meta(Doc *d, int with_analytics)
{
    int is_post = d->kind && !strcmp(d->kind, "post");
    const char *social = d->title[0] ? d->title : SITE_TITLE;
    char document[512];
    if (d->url && !strcmp(d->url, "/"))
        snprintf(document, sizeof document, "%s", social);
    else if (d->title[0])
        snprintf(document, sizeof document, "%s | %s", d->title, SITE_TITLE);
    else
        snprintf(document, sizeof document, "%s", SITE_TITLE);

    char desc[1024];
    desc[0] = 0;
    if (strlen(d->description) > 20)
        snprintf(desc, sizeof desc, "%s", d->description);
    else if (strlen(d->summary) > 20)
        snprintf(desc, sizeof desc, "%s", d->summary);
    else if (is_post) {
        char para[2048];
        first_p(d->html, para, sizeof para);
        if (strlen(para) > 40)
            snprintf(desc, sizeof desc, "%s", para);
    }
    if (!desc[0] && d->raw && d->html && d->kind && !strcmp(d->kind, "mail")) {
        char line[512];
        size_t i = 0;
        const char *s = d->html;
        while (*s == '\n')
            s++;
        for (; *s && *s != '\n' && i + 1 < sizeof line; s++)
            line[i++] = *s;
        line[i] = 0;
        if (strlen(line) > 20)
            snprintf(desc, sizeof desc, "%s", line);
    }
    if (!desc[0]) {
        if (strlen(d->excerpt) > 20)
            snprintf(desc, sizeof desc, "%s", d->excerpt);
        else {
            char para[2048];
            first_p(d->html, para, sizeof para);
            if (strlen(para) > 20)
                snprintf(desc, sizeof desc, "%s", para);
            else
                snprintf(desc, sizeof desc, "%s", SITE_DESC);
        }
    }
    char norm[1024];
    norm_ws(desc, norm, sizeof norm);
    truncate_200(norm);
    free(d->blurb);
    d->blurb = xstrdup(norm);
    char *edoc = html_escape(document);
    char *esoc = html_escape(social);
    char *edesc = html_escape(norm);
    char *etitle = html_escape(SITE_TITLE);
    const char *img = d->image[0] ? d->image : SITE_IMAGE;
    char canon[512], image[512], published[64];
    snprintf(canon, sizeof canon, "%s%s", SITE_URL, d->url);
    if (!strncmp(img, "http", 4))
        snprintf(image, sizeof image, "%s", img);
    else
        snprintf(image, sizeof image, "%s%s", SITE_URL, img);
    published[0] = 0;
    if (is_post && d->date[0])
        xml_date(d->date, published, sizeof published);

    Buf b = {0};
    bputs(&b, "<title>");
    bputs(&b, edoc);
    bputs(&b, "</title>\n<link rel=\"canonical\" href=\"");
    bputs(&b, canon);
    bputs(&b, "\">\n<meta name=\"description\" content=\"");
    bputs(&b, edesc);
    bputs(&b, "\">\n<meta property=\"og:title\" content=\"");
    bputs(&b, esoc);
    bputs(&b, "\">\n<meta property=\"og:description\" content=\"");
    bputs(&b, edesc);
    bputs(&b, "\">\n<meta property=\"og:url\" content=\"");
    bputs(&b, canon);
    bputs(&b, "\">\n<meta property=\"og:type\" content=\"");
    bputs(&b, is_post ? "article" : "website");
    bputs(&b, "\">\n<meta property=\"og:image\" content=\"");
    bputs(&b, image);
    bputs(&b, "\">\n");
    if (!d->image[0])
        bputs(&b, "<meta property=\"og:image:width\" content=\"1200\">\n<meta property=\"og:image:height\" content=\"630\">\n");
    bputs(&b, "<meta property=\"og:site_name\" content=\"");
    bputs(&b, etitle);
    bputs(&b, "\">\n");
    if (published[0]) {
        bputs(&b, "<meta property=\"article:published_time\" content=\"");
        bputs(&b, published);
        bputs(&b, "\">\n");
    }
    bputs(&b, "<meta name=\"twitter:card\" content=\"summary_large_image\">\n");
    bputs(&b, "<meta name=\"twitter:site\" content=\"@BioAlessandro\">\n");
    bputs(&b, "<meta name=\"twitter:creator\" content=\"@BioAlessandro\">\n");
    bputs(&b, "<meta name=\"twitter:title\" content=\"");
    bputs(&b, esoc);
    bputs(&b, "\">\n<meta name=\"twitter:description\" content=\"");
    bputs(&b, edesc);
    bputs(&b, "\">\n<meta name=\"twitter:image\" content=\"");
    bputs(&b, image);
    bputs(&b, "\">\n");
    if (with_analytics)
        bputs(&b, ANALYTICS);
    free(edoc);
    free(esoc);
    free(edesc);
    free(etitle);
    return b.d;
}

/* A line that is only a void tag (<img>, <br>, <hr>). The next markdown line
 * must not stay inside the HTML block CommonMark opens for it. */
/* Kramdown parses markdown after a raw HTML block without requiring a blank
 * line, and it does not treat "1)" as a list marker. Tabs in fences stay tabs. */
/* ---- documents -------------------------------------------------------- */

static int is_md(const char *name)
{
    size_t n = strlen(name);
    return (n > 3 && !strcmp(name + n - 3, ".md")) || (n > 9 && !strcmp(name + n - 9, ".markdown"));
}

static void load_doc(const char *path, const char *kind)
{
    if (ndocs >= MAX_DOCS)
        die("too many documents");
    char *text = read_file(path);
    if (!text)
        die(path);
    Doc *d = &docs[ndocs++];
    memset(d, 0, sizeof *d);
    d->src = xstrdup(path);
    d->kind = xstrdup(kind);
    char slug[256];
    slug_of(path, slug, sizeof slug);
    d->slug = xstrdup(slug);
    const char *body = text;
    if (!strncmp(text, "---\n", 4)) {
        const char *end = strstr(text + 4, "\n---\n");
        if (end) {
            size_t fn = (size_t)(end - (text + 4));
            char *fm = xmalloc(fn + 1);
            memcpy(fm, text + 4, fn);
            fm[fn] = 0;
            parse_front(d, fm);
            free(fm);
            body = end + 5;
        }
    }
    if (!d->title)
        d->title = xstrdup("");
    if (!d->title[0] && (!strcmp(kind, "mail") || !strcmp(kind, "post"))) {
        char t[256];
        titleize(d->slug, t, sizeof t);
        free(d->title);
        d->title = xstrdup(t);
    }
    if (!d->layout || !d->layout[0]) {
        free(d->layout);
        if (!strcmp(kind, "post"))
            d->layout = xstrdup("post");
        else if (!strcmp(kind, "work"))
            d->layout = xstrdup("work_detail");
        else if (!strcmp(kind, "mail"))
            d->layout = xstrdup("mail");
        else
            d->layout = xstrdup("page");
    }
    if (!strcmp(d->layout, "post") && !strcmp(kind, "post"))
        d->show_date = 1;
    if (d->permalink[0]) {
        if (!strcmp(d->permalink, "/resume.html") || !strcmp(d->permalink, "resume.html"))
            d->url = xstrdup("/resume");
        else
            d->url = xstrdup(d->permalink);
    } else if (!strcmp(kind, "post")) {
        char u[300];
        snprintf(u, sizeof u, "/%s/", d->slug);
        d->url = xstrdup(u);
    } else if (!strcmp(kind, "work")) {
        char u[300];
        snprintf(u, sizeof u, "/work_experience/%s/", d->slug);
        d->url = xstrdup(u);
    } else if (!strcmp(kind, "mail")) {
        char u[300];
        snprintf(u, sizeof u, "/mail/%s/", d->slug);
        d->url = xstrdup(u);
    } else {
        char u[300];
        snprintf(u, sizeof u, "/%s/", d->slug);
        d->url = xstrdup(u);
    }
    d->html = d->raw ? xstrdup(body) : render_md(body);
    if (d->raw && !d->words_set)
        d->words = word_count(d->html);
    free(text);
}

static void scan(const char *dir, const char *kind)
{
    DIR *dp = opendir(dir);
    if (!dp)
        return;
    struct dirent *de;
    while ((de = readdir(dp))) {
        if (de->d_name[0] == '.')
            continue;
        char path[1024];
        snprintf(path, sizeof path, "%s/%s", dir, de->d_name);
        struct stat st;
        if (stat(path, &st) != 0)
            continue;
        if (S_ISDIR(st.st_mode))
            scan(path, kind);
        else if (is_md(de->d_name))
            load_doc(path, kind);
    }
    closedir(dp);
}

static int cmp_date_desc(const void *a, const void *b)
{
    const Doc *x = *(const Doc **)a, *y = *(const Doc **)b;
    return strcmp(y->date, x->date);
}

static int cmp_date_asc(const void *a, const void *b)
{
    const Doc *x = *(const Doc **)a, *y = *(const Doc **)b;
    return strcmp(x->date, y->date);
}

static int cmp_slug(const void *a, const void *b)
{
    const Doc *x = *(const Doc **)a, *y = *(const Doc **)b;
    return strcmp(x->slug, y->slug);
}

static void rel_path(const char *url, char *out, size_t n)
{
    if (!strcmp(url, "/")) {
        snprintf(out, n, "index.html");
        return;
    }
    const char *u = url[0] == '/' ? url + 1 : url;
    size_t len = strlen(u);
    if (len >= 5 && !strcmp(u + len - 5, ".html"))
        snprintf(out, n, "%s", u);
    else if (len && u[len - 1] == '/')
        snprintf(out, n, "%sindex.html", u);
    else
        snprintf(out, n, "%s.html", u);
}

static char *year_now(void)
{
    time_t t = time(NULL);
    struct tm *tm = gmtime(&t);
    char *s = xmalloc(8);
    snprintf(s, 8, "%d", tm->tm_year + 1900);
    return s;
}

static const char *K_COMMON[] = {"META", "YEAR", "SITETITLE", "SITEURL", "CANONICAL", "TITLE", "DATE", "BODY", "LIST", "NAV"};

static char *fill(const char *tmpl, const char *meta, const char *year, const char *canon,
                  const char *title, const char *date, const char *body, const char *list, const char *nav)
{
    const char *vals[] = {meta, year, SITE_TITLE, SITE_URL, canon, title, date, body, list, nav};
    return subst(tmpl, K_COMMON, vals, 10);
}

static char *nav_html(const char *url)
{
    static const struct {
        const char *title, *href;
        int ext;
    } menu[] = {
        {"home", "/", 0},
        {"writing", "/blog/", 0},
        {"reading", "https://books.alessandroferrari.live", 0},
        {"contact me", "https://contact.alessandroferrari.live", 0},
        {"github", "https://github.com/Ferryistaken", 1},
        {"resume", "/resume/", 0},
    };
    Buf b = {0};
    for (size_t i = 0; i < sizeof menu / sizeof menu[0]; i++) {
        int active = url && !strcmp(url, menu[i].href);
        if (active)
            bputs(&b, "<a class=\"menu-link active\" href=\"");
        else if (menu[i].ext)
            bputs(&b, "<a class=\"menu-link\" href=\"");
        else
            bputs(&b, "<a class=\"menu-link\" href=\"");
        bputs(&b, menu[i].href);
        bputs(&b, "\"");
        if (menu[i].ext)
            bputs(&b, " target=\"_blank\" rel=\"noopener\"");
        bputs(&b, ">");
        bputs(&b, menu[i].title);
        bputs(&b, "</a>\n");
    }
    return b.d;
}

static char *legacy_page(const Doc *d, const char *inner, const char *year, int theme)
{
    char canon[512];
    snprintf(canon, sizeof canon, "%s%s", SITE_URL, d->url);
    char *meta = build_meta(d, 0);
    char *nav = nav_html(d->url);
    char *head = fill(tmpl_header, meta, year, canon, "", "", "", "", nav);
    char *navbar = fill(tmpl_nav, meta, year, canon, "", "", "", "", nav);
    char *footer = fill(tmpl_footer, meta, year, canon, "", "", "", "", nav);
    Buf b = {0};
    bputs(&b, "<!DOCTYPE html>\n<html lang=\"en-US\">\n");
    bputs(&b, head);
    bputs(&b, "<script src=\"/assets/js/lazysizes.min.js\" async=\"\"></script>\n");
    if (theme)
        bputs(&b, "<body data-theme=\"light\">\n");
    else
        bputs(&b, "<body>\n");
    bputs(&b, navbar);
    bputs(&b, "<div class=\"wrapper\">\n<main aria-label=\"Content\">\n");
    bputs(&b, inner ? inner : "");
    bputs(&b, "\n</main>\n");
    bputs(&b, footer);
    bputs(&b, "</div>\n</body>\n</html>\n");
    free(meta);
    free(nav);
    free(head);
    free(navbar);
    free(footer);
    return b.d;
}

static void emit(const char *root, const char *url, const char *html)
{
    char rel[512], path[1024];
    rel_path(url, rel, sizeof rel);
    snprintf(path, sizeof path, "%s/%s", root, rel);
    char *out = html;
    if (strstr(url, "/mail/") && html && strstr(html, "<pre")) {
        char *cut = nested_pre(html);
        write_file(path, cut);
        free(cut);
        return;
    }
    write_file(path, out);
}

static char *anchor_h4(const char *html)
{
    Buf b = {0};
    const char *s = html ? html : "";
    while (*s) {
        if (!strncmp(s, "<h4", 3) && (s[3] == '>' || s[3] == ' ')) {
            const char *gt = strchr(s, '>');
            if (!gt) {
                bputc(&b, *s++);
                continue;
            }
            char id[128] = {0};
            const char *idp = strstr(s, " id=\"");
            if (idp && idp < gt) {
                idp += 5;
                const char *e = strchr(idp, '"');
                if (e && e < gt) {
                    size_t n = (size_t)(e - idp);
                    if (n > sizeof id - 1)
                        n = sizeof id - 1;
                    memcpy(id, idp, n);
                }
            }
            bput(&b, s, (size_t)(gt - s + 1));
            if (id[0]) {
                bputs(&b, "<a href=\"#");
                bputs(&b, id);
                bputs(&b, "\" class=\"anchor-head\"></a>");
            }
            s = gt + 1;
            continue;
        }
        bputc(&b, *s++);
    }
    if (!b.d)
        bputs(&b, "");
    return b.d;
}

static int cmp_url(const void *a, const void *b)
{
    const Doc *x = *(const Doc *const *)a;
    const Doc *y = *(const Doc *const *)b;
    return strcmp(x->url ? x->url : "", y->url ? y->url : "");
}

static int cmp_date(const void *a, const void *b)
{
    const Doc *x = *(const Doc *const *)a;
    const Doc *y = *(const Doc *const *)b;
    return strcmp(x->date ? x->date : "", y->date ? y->date : "");
}

static void sitemap_url(Buf *sm, const Doc *d)
{
    bputs(sm, "<url>\n<loc>");
    bputs(sm, SITE_URL);
    bputs(sm, d->url);
    bputs(sm, "</loc>\n");
    if (d->date && d->date[0] && d->kind && strcmp(d->kind, "page") != 0) {
        char xd[40];
        xml_date(d->date, xd, sizeof xd);
        bputs(sm, "<lastmod>");
        bputs(sm, xd);
        bputs(sm, "</lastmod>\n");
    }
    bputs(sm, "</url>\n");
}

static void render_all(const char *root)
{
    char *year = year_now();
    Doc *posts[MAX_DOCS];
    int np = 0;
    for (int i = 0; i < ndocs; i++)
        if (!strcmp(docs[i].kind, "post"))
            posts[np++] = &docs[i];
    qsort(posts, (size_t)np, sizeof *posts, cmp_date_desc);

    for (int i = 0; i < ndocs; i++) {
        Doc *d = &docs[i];
        char canon[512], datestr[64];
        snprintf(canon, sizeof canon, "%s%s", SITE_URL, d->url);
        datestr[0] = 0;
        if (d->show_date)
            long_date(d->date, datestr, sizeof datestr);
        if (!strcmp(d->layout, "new")) {
            char *meta = build_meta(d, 0);
            char *page = fill(tmpl_home, meta, year, canon, d->title, "", "", "", "");
            emit(root, "/", page);
            free(meta);
            free(page);
        } else if (!strcmp(d->layout, "blog")) {
            Buf list = {0};
            for (int p = 0; p < np; p++) {
                if (has_tag(posts[p], "noshow"))
                    continue;
                char bd[32];
                blog_date(posts[p]->date, bd, sizeof bd);
                char line[1024];
                snprintf(line, sizeof line,
                         "<li>\n<div><a href=\"%s\">%s</a></div>\n<div>%s</div>\n<div>%d</div>\n</li>\n",
                         posts[p]->url, posts[p]->title, bd, posts[p]->words);
                bputs(&list, line);
            }
            char *meta = build_meta(d, 0);
            char *page = fill(tmpl_blog, meta, year, canon, d->title, "", "", list.d, "");
            emit(root, d->url, page);
            free(meta);
            free(page);
            free(list.d);
        } else if (!strcmp(d->layout, "post")) {
            char *meta = build_meta(d, 1);
            char *page = fill(tmpl_post, meta, year, canon, d->title, datestr, d->html ? d->html : "", "", "");
            emit(root, d->url, page);
            free(meta);
            free(page);
        } else if (!strcmp(d->layout, "404")) {
            const char *inner =
                "<div class=\"not-found\"><div class=\"container\">"
                "<div class=\"title\">404</div>"
                "<p class=\"phrase\">😕 Hmm... Did you get lost?</p>"
                "<a class=\"solution\" href=\"https://alessandroferrari.live\">back home</a>"
                "</div></div>";
            char *page = legacy_page(d, inner, year, 0);
            emit(root, "/404.html", page);
            free(page);
        } else if (!strcmp(d->layout, "page")) {
            char *anch = anchor_h4(d->html);
            char *esc = html_escape(d->title);
            Buf inner = {0};
            bputs(&inner, "<header class=\"header\"><h1 class=\"header-title center\" itemprop=\"headline\">");
            bputs(&inner, esc);
            bputs(&inner, ".</h1></header>\n<main class=\"page-content\" aria-label=\"Content\">\n");
            bputs(&inner, anch ? anch : "");
            bputs(&inner, "\n</main>");
            /* legacy_page wraps main; page layout has header outside main. Build manually. */
            free(inner.d);
            char canon[512];
            snprintf(canon, sizeof canon, "%s%s", SITE_URL, d->url);
            char *meta = build_meta(d, 0);
            char *nav = nav_html(d->url);
            char *head = fill(tmpl_header, meta, year, canon, "", "", "", "", nav);
            char *navbar = fill(tmpl_nav, meta, year, canon, "", "", "", "", nav);
            char *footer = fill(tmpl_footer, meta, year, canon, "", "", "", "", nav);
            Buf page = {0};
            bputs(&page, "<!DOCTYPE html>\n<html lang=\"en-US\">\n");
            bputs(&page, head);
            bputs(&page, "<body data-theme=\"light\">\n");
            bputs(&page, navbar);
            bputs(&page, "<div class=\"wrapper\">\n<header class=\"header\"><h1 class=\"header-title center\" itemprop=\"headline\">");
            bputs(&page, esc);
            bputs(&page, ".</h1></header>\n<main class=\"page-content\" aria-label=\"Content\">\n");
            bputs(&page, anch ? anch : "");
            bputs(&page, "\n</main>\n");
            bputs(&page, footer);
            bputs(&page, "</div>\n</body>\n</html>\n");
            emit(root, d->url, page.d);
            free(meta);
            free(nav);
            free(head);
            free(navbar);
            free(footer);
            free(page.d);
            free(anch);
            free(esc);
        } else if (!strcmp(d->layout, "inbox")) {
            Doc *mails[16];
            int nm = 0;
            for (int j = 0; j < ndocs; j++)
                if (!strcmp(docs[j].kind, "mail"))
                    mails[nm++] = &docs[j];
            qsort(mails, (size_t)nm, sizeof *mails, cmp_slug);
            Buf inner = {0};
            bputs(&inner,
                  "<style>body{font-family:'Courier New',Courier,monospace;margin:0;padding:20px;background-color:#f9f9f9;}"
                  "#inbox{margin-left:30px;margin-right:30px;}ul{border-top:1px solid #000;list-style:none;padding:0;padding-top:20px;margin:0;min-width:500px;max-width:750px;}"
                  "li{padding:7px 0;display:flex;}li>div{flex-grow:1;white-space:nowrap;}li>div:nth-child(1){min-width:300px;}li>div:nth-child(2){min-width:200px;}li>div:nth-child(3){min-width:100px;text-align:right;}"
                  "a:hover{text-decoration:none;}</style>\n<div id=\"inbox\"><h1>Index of /var/spool/mail/ferry</h1><ul>\n"
                  "<li><div><a href=\"/\">../</a></div></li>\n");
            for (int m = 0; m < nm; m++) {
                char bd[32];
                blog_date(mails[m]->date, bd, sizeof bd);
                char line[1024];
                snprintf(line, sizeof line,
                         "<li><div><a href=\"%s\">%s</a></div><div>%s</div><div>%d</div></li>\n",
                         mails[m]->url, mails[m]->subject, bd, mails[m]->words);
                bputs(&inner, line);
            }
            bputs(&inner, "</ul></div>\n");
            char *page = legacy_page(d, inner.d, year, 1);
            emit(root, d->url, page);
            free(inner.d);
            free(page);
        } else if (!strcmp(d->layout, "mail")) {
            char md[32];
            xml_date(d->date, md, sizeof md); /* unused, keep date format below */
            (void)md;
            char when[40];
            if (strlen(d->date) >= 19)
                snprintf(when, sizeof when, "%.10s %.8s", d->date, d->date + 11);
            else
                when[0] = 0;
            char *low = xstrdup(d->title);
            for (char *c = low; *c; c++)
                *c = (char)tolower((unsigned char)*c);
            Buf inner = {0};
            bputs(&inner, "<style>body{font-family:'Courier New',Courier,monospace;font-size:16px;color:#000;background:#fff;margin:0;padding:20px;}.email-content{white-space:pre-wrap;}</style>\n");
            /* setcolors is included so the live page still picks a scheme */
            char *colors = read_file("templates/setcolors.html");
            if (colors)
                bputs(&inner, colors);
            free(colors);
            bputs(&inner, "<div>[ferry@alessandroferrari.live]$ cat /var/spool/mail/ferry/");
            bputs(&inner, low);
            bputs(&inner, ".md</div><br>\n<div class=\"email-header\"><div><b>From:</b> ");
            bputs(&inner, d->from);
            bputs(&inner, "</div><div><b>Date:</b> ");
            bputs(&inner, when);
            bputs(&inner, "</div><div><b>To:</b> ");
            bputs(&inner, d->to);
            bputs(&inner, "</div><div><b>Subject:</b> ");
            bputs(&inner, d->subject);
            bputs(&inner, "</div></div><hr>\n<pre id=\"emailContent\" class=\"email-content\">");
            bputs(&inner, d->html ? d->html : "");
            bputs(&inner, "</pre>\n<a style=\"text-decoration: none; color: inherit;\" href=\"/inbox\">[ferry@alessandroferrari.live]$ <span style=\"text-decoration: underline;\">clear</span></a>");
            char *cur = read_file("templates/cursor.html");
            if (cur)
                bputs(&inner, cur);
            free(cur);
            bputs(&inner,
                  "<script>document.addEventListener(\"DOMContentLoaded\",function(){var e=document.getElementById('emailContent');if(!e)return;var t=e.textContent.split('\\n').map(function(l){return '> '+l;}).join('\\n');e.textContent=t;});</script>\n");
            char *page = legacy_page(d, inner.d, year, 1);
            emit(root, d->url, page);
            free(inner.d);
            free(page);
            free(low);
        } else if (!strcmp(d->layout, "work_detail")) {
            Buf inner = {0};
            bputs(&inner, "<article style=\"margin-top: 30px;\"><div style=\"display: flex; flex-direction: row; align-items: flex-start;\"><div style=\"flex: 1;\"><div style=\"display: flex; justify-content: space-between; align-items: center;\"><h1>");
            bputs(&inner, d->title);
            bputs(&inner, "</h1><div style=\"flex: 0 0 100px; margin-left: 20px;\"><img src=\"");
            bputs(&inner, d->logo);
            bputs(&inner, "\" alt=\"");
            bputs(&inner, d->title);
            bputs(&inner, " Logo\" style=\"width: 100px; height: auto;\" /></div></div><div class=\"admonition note\"><p class=\"admonition-title\">Note</p><p>My website is currently under construction.</p><p>Different sections of the website will have wildly different styles and layouts.</p></div><p><strong>Location:</strong> ");
            bputs(&inner, d->location);
            bputs(&inner, "</p><p><strong>Role:</strong> ");
            bputs(&inner, d->role);
            bputs(&inner, "</p><p><strong>Duration:</strong> ");
            bputs(&inner, d->duration);
            bputs(&inner, "</p></div></div><div style=\"margin-top: 20px;\">");
            bputs(&inner, d->html ? d->html : "");
            bputs(&inner, "</div></article>\n");
            char *page = legacy_page(d, inner.d, year, 1);
            emit(root, d->url, page);
            free(inner.d);
            free(page);
        }
    }

    /* tags */
    Doc *chron[MAX_DOCS];
    for (int i = 0; i < np; i++)
        chron[i] = posts[i];
    qsort(chron, (size_t)np, sizeof *chron, cmp_date_asc);
    const char *order[128];
    Doc *group[128][MAX_DOCS];
    int ng[128];
    int norder = 0;
    for (int i = 0; i < np; i++) {
        for (int t = 0; t < chron[i]->ntags; t++) {
            const char *name = chron[i]->tags[t];
            int g = -1;
            for (int k = 0; k < norder; k++)
                if (!strcmp(order[k], name))
                    g = k;
            if (g < 0 && norder < 128) {
                g = norder;
                order[norder] = name;
                ng[norder++] = 0;
            }
            if (g >= 0 && ng[g] < MAX_DOCS)
                group[g][ng[g]++] = chron[i];
        }
    }
    Buf tags = {0};
    for (int g = 0; g < norder; g++) {
        char slug[128];
        slugify(order[g], slug, sizeof slug);
        bputs(&tags, "<h4 class=\"post-header\" id=\"");
        bputs(&tags, slug);
        bputs(&tags, "\"><a href=\"#");
        bputs(&tags, slug);
        bputs(&tags, "\" class=\"anchor-head\"></a>\n");
        bputs(&tags, order[g]);
        bputs(&tags, "\n</h4>\n");
        /* newest first */
        for (int a = 0; a < ng[g]; a++)
            for (int b = a + 1; b < ng[g]; b++)
                if (strcmp(group[g][a]->date, group[g][b]->date) < 0) {
                    Doc *tmp = group[g][a];
                    group[g][a] = group[g][b];
                    group[g][b] = tmp;
                }
        for (int j = 0; j < ng[g]; j++) {
            char td[16], *esc = html_escape(group[g][j]->title);
            tag_date(group[g][j]->date, td, sizeof td);
            bputs(&tags, "<article class=\"posts\"><span class=\"posts-date\">");
            bputs(&tags, td);
            bputs(&tags, "</span><header class=\"posts-header\"><h4 class=\"posts-title\"><a href=\"");
            bputs(&tags, group[g][j]->url);
            bputs(&tags, "\">");
            bputs(&tags, esc);
            bputs(&tags, "</a></h4></header></article>\n");
            free(esc);
        }
    }
    Doc tagdoc;
    memset(&tagdoc, 0, sizeof tagdoc);
    tagdoc.kind = "page";
    tagdoc.title = "Tags";
    tagdoc.url = "/tags/";
    tagdoc.date = "";
    tagdoc.description = "";
    tagdoc.summary = "";
    tagdoc.excerpt = "Sorted article by tags.";
    tagdoc.image = "";
    tagdoc.html = tags.d;
    char canon[512];
    snprintf(canon, sizeof canon, "%s/tags/", SITE_URL);
    char *meta = build_meta(&tagdoc, 0);
    char *nav = nav_html("/tags/");
    char *head = fill(tmpl_header, meta, year, canon, "", "", "", "", nav);
    char *navbar = fill(tmpl_nav, meta, year, canon, "", "", "", "", nav);
    char *footer = fill(tmpl_footer, meta, year, canon, "", "", "", "", nav);
    Buf page = {0};
    bputs(&page, "<!DOCTYPE html>\n<html lang=\"en-US\">\n");
    bputs(&page, head);
    bputs(&page, "<body data-theme=\"light\">\n");
    bputs(&page, navbar);
    bputs(&page, "<div class=\"wrapper\">\n<header class=\"header\"><h1 class=\"header-title center\" itemprop=\"headline\">Tags.</h1></header>\n<main class=\"page-content\" aria-label=\"Content\">\n");
    bputs(&page, tags.d);
    bputs(&page, "</main>\n");
    bputs(&page, footer);
    bputs(&page, "</div>\n</body>\n</html>\n");
    emit(root, "/tags/", page.d);
    free(meta);
    free(nav);
    free(head);
    free(navbar);
    free(footer);
    free(page.d);

    /* feed: 10 newest posts */
    Buf feed = {0};
    char nowx[40];
    time_t now = time(NULL);
    struct tm *tm = gmtime(&now);
    snprintf(nowx, sizeof nowx, "%04d-%02d-%02dT%02d:%02d:%02d+00:00",
             tm->tm_year + 1900, tm->tm_mon + 1, tm->tm_mday, tm->tm_hour, tm->tm_min, tm->tm_sec);
    bputs(&feed, "<?xml version=\"1.0\" encoding=\"utf-8\"?><feed xmlns=\"http://www.w3.org/2005/Atom\" xml:lang=\"en-US\">");
    bputs(&feed, "<generator uri=\"https://alessandroferrari.live/\">ssg</generator>");
    bputs(&feed, "<link href=\"" SITE_URL "/feed.xml\" rel=\"self\" type=\"application/atom+xml\" />");
    bputs(&feed, "<link href=\"" SITE_URL "/\" rel=\"alternate\" type=\"text/html\" hreflang=\"en-US\" />");
    bputs(&feed, "<updated>");
    bputs(&feed, nowx);
    bputs(&feed, "</updated><id>" SITE_URL "/feed.xml</id>");
    bputs(&feed, "<title type=\"html\">Alessandro Ferrari\xE2\x80\x99s Website</title>");
    bputs(&feed, "<subtitle>" SITE_DESC "</subtitle><author><name>Alessandro Ferrari</name><email>alessandroferrari@gatech.edu</email></author>");
    int fed = 0;
    for (int i = 0; i < np && fed < 10; i++) {
        Doc *p = posts[i];
        char pub[40], id[512];
        xml_date(p->date, pub, sizeof pub);
        snprintf(id, sizeof id, "%s%s", SITE_URL, p->url);
        if (id[strlen(id) - 1] == '/')
            id[strlen(id) - 1] = 0;
        bputs(&feed, "<entry><title type=\"html\">");
        /* Jekyll's feed turns straight quotes in titles into curly quotes. */
        {
            int dq = 1;
            for (const char *c = p->title; *c; c++) {
                if (*c == '"') {
                    bputs(&feed, dq ? "\xE2\x80\x9C" : "\xE2\x80\x9D");
                    dq = !dq;
                } else if (*c == '&')
                    bputs(&feed, "&amp;");
                else if (*c == '<')
                    bputs(&feed, "&lt;");
                else
                    bputc(&feed, *c);
            }
        }
        bputs(&feed, "</title><link href=\"");
        bputs(&feed, SITE_URL);
        bputs(&feed, p->url);
        bputs(&feed, "\" rel=\"alternate\" type=\"text/html\" title=\"");
        {
            int dq = 1;
            for (const char *c = p->title; *c; c++) {
                if (*c == '"') {
                    bputs(&feed, dq ? "\xE2\x80\x9C" : "\xE2\x80\x9D");
                    dq = !dq;
                } else if (*c == '&')
                    bputs(&feed, "&amp;");
                else if (*c == '<')
                    bputs(&feed, "&lt;");
                else
                    bputc(&feed, *c);
            }
        }
        bputs(&feed, "\" /><published>");
        bputs(&feed, pub);
        bputs(&feed, "</published><updated>");
        bputs(&feed, pub);
        bputs(&feed, "</updated><id>");
        bputs(&feed, id);
        bputs(&feed, "</id><content type=\"html\" xml:base=\"");
        bputs(&feed, SITE_URL);
        bputs(&feed, p->url);
        bputs(&feed, "\"><![CDATA[");
        bputs(&feed, p->html ? p->html : "");
        bputs(&feed, "]]></content><author><name>Alessandro Ferrari</name><email>alessandroferrari@gatech.edu</email></author>");
        for (int t = 0; t < p->ntags; t++) {
            bputs(&feed, "<category term=\"");
            bputs(&feed, p->tags[t]);
            bputs(&feed, "\" />");
        }
        if (p->blurb && p->blurb[0] && strcmp(p->blurb, SITE_DESC) != 0) {
            bputs(&feed, "<summary type=\"html\"><![CDATA[");
            bputs(&feed, p->blurb);
            bputs(&feed, "]]></summary>");
        } else if (p->description[0]) {
            bputs(&feed, "<summary type=\"html\"><![CDATA[");
            bputs(&feed, p->description);
            bputs(&feed, "]]></summary>");
        }
        bputs(&feed, "</entry>");
        fed++;
    }
    bputs(&feed, "</feed>\n");
    char fpath[1024];
    snprintf(fpath, sizeof fpath, "%s/feed.xml", root);
    write_file(fpath, feed.d);
    free(feed.d);

    /* sitemap, in the same order jekyll-sitemap emitted */
    Buf sm = {0};
    bputs(&sm, "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n");
    bputs(&sm, "<urlset xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\" xsi:schemaLocation=\"http://www.sitemaps.org/schemas/sitemap/0.9 http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd\" xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n");
    Doc *mail[8], *postd[MAX_DOCS], *workd[16];
    int nm = 0, npo = 0, nw = 0;
    for (int i = 0; i < ndocs; i++) {
        if (!strcmp(docs[i].layout, "404"))
            continue;
        if (!strcmp(docs[i].kind, "mail") && nm < 8)
            mail[nm++] = &docs[i];
        else if (!strcmp(docs[i].kind, "post") && npo < MAX_DOCS)
            postd[npo++] = &docs[i];
        else if (!strcmp(docs[i].kind, "work") && nw < 16)
            workd[nw++] = &docs[i];
    }
    qsort(mail, (size_t)nm, sizeof mail[0], cmp_url);
    qsort(postd, (size_t)npo, sizeof postd[0], cmp_date);
    qsort(workd, (size_t)nw, sizeof workd[0], cmp_url);
    for (int i = 0; i < nm; i++)
        sitemap_url(&sm, mail[i]);
    for (int i = 0; i < npo; i++)
        sitemap_url(&sm, postd[i]);
    for (int i = 0; i < nw; i++)
        sitemap_url(&sm, workd[i]);
    const char *pages[] = {"/contact/", "/urls/", "/inbox/", "/blog/", "/", "/resume"};
    for (int i = 0; i < 6; i++) {
        for (int j = 0; j < ndocs; j++) {
            if (docs[j].url && !strcmp(docs[j].url, pages[i]))
                sitemap_url(&sm, &docs[j]);
        }
    }
    bputs(&sm, "<url>\n<loc>" SITE_URL "/tags/</loc>\n</url>\n");
    bputs(&sm, "<url>\n<loc>" SITE_URL "/assets/af-resume.pdf</loc>\n</url>\n");
    bputs(&sm, "</urlset>\n");
    snprintf(fpath, sizeof fpath, "%s/sitemap.xml", root);
    write_file(fpath, sm.d);
    free(sm.d);
    free(year);
}

int main(int argc, char **argv)
{
    const char *root = argc > 1 ? argv[1] : "out";
    tmpl_post = read_file("templates/post.html");
    tmpl_home = read_file("pages/home.html");
    tmpl_blog = read_file("templates/blog.html");
    tmpl_header = read_file("templates/header.html");
    tmpl_nav = read_file("templates/navbar.html");
    tmpl_footer = read_file("templates/footer.html");
    if (!tmpl_post || !tmpl_home || !tmpl_blog || !tmpl_header || !tmpl_nav || !tmpl_footer)
        die("missing template");
    /* setcolors and cursor used by mail; copy into templates if not already */
    scan("posts", "post");
    scan("work", "work");
    scan("mail", "mail");
    scan("pages", "page");
    render_all(root);
    return 0;
}
