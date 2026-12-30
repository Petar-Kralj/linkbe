"""Builds the blog. Run: python3 build.py

Each article is one file in posts/, named after its web address:
posts/my-article.html becomes linkbe.co/blog/my-article/

    title: Article title
    description: One or two sentences for Google and the blog page
    date: 2026-12-30

    <p>Article text as HTML. Use <h2> for sections.</p>
"""
import html, json, math, re, shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
SITE = "https://www.linkbe.co"
BRAND = "linkbe.co"
esc = html.escape


def page(title, desc, path, body, schema):
    data = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
    current = ' aria-current="page"' if path == "/blog/" else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)} | {BRAND}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta name="theme-color" content="#000000">
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">{data}</script>
</head>
<body>

<header class="dark">
  <div class="wrap">
    <a class="brand" href="/">{BRAND}</a>
    <a class="navlink" href="/blog/"{current}>Blog</a>
  </div>
</header>

<main>
{body}
  <section class="close dark">
    <div class="wrap">
      <h2>Get more OnlyFans subscribers</h2>
      <p class="lead">Tell us about your page and we will take a look.</p>
      <a class="btn" href="/#apply">Apply Now</a>
    </div>
  </section>
</main>

<footer class="dark">
  <div class="wrap">
    <p>© {date.today().year} {BRAND}. 18+ only.</p>
    <p>Not affiliated with or endorsed by OnlyFans.</p>
  </div>
</footer>

</body>
</html>
"""


def nice(d):
    return f"{d:%B} {d.day}, {d.year}"


def load(f):
    head, _, body = f.read_text(encoding="utf-8").replace("\r\n", "\n").partition("\n\n")
    p = dict(line.split(": ", 1) for line in head.strip().splitlines())
    missing = {"title", "description", "date"} - p.keys()
    if missing or not body.strip():
        raise SystemExit(f"{f.name}: missing {', '.join(sorted(missing)) or 'article text'}")
    p["date"] = date.fromisoformat(p["date"].strip())
    p["path"] = f"/blog/{f.stem}/"
    p["minutes"] = max(1, math.ceil(len(re.sub(r"<[^>]+>", " ", body).split()) / 220))
    p["toc"] = []

    def heading(m):
        text = re.sub(r"<[^>]+>", "", m[1]).strip()
        slug = re.sub(r"[^a-z0-9]+", "-", html.unescape(text).lower()).strip("-") or "section"
        used = [i for i, _ in p["toc"]]
        n, base = 2, slug
        while slug in used:
            slug, n = f"{base}-{n}", n + 1
        p["toc"].append((slug, text))
        return f'<h2 id="{slug}">{m[1]}</h2>'

    body = re.sub(r"<h2>(.*?)</h2>", heading, body, flags=re.S)
    p["body"] = body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>").strip()
    return p


def article(p):
    toc = ""
    if len(p["toc"]) > 1:
        items = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in p["toc"])
        toc = f'<nav class="toc" aria-labelledby="toc-title"><h2 id="toc-title">On this page</h2><ol>{items}</ol></nav>'
    body = f"""  <section class="title article-title dark">
    <div class="wrap">
      <h1>{esc(p["title"])}</h1>
      <p class="meta"><time datetime="{p["date"]}">{nice(p["date"])}</time>, {p["minutes"]} min read</p>
    </div>
  </section>
  <section>
    <div class="wrap article">
      {toc}
      <article class="prose">
{p["body"]}
      </article>
    </div>
  </section>
"""
    org = {"@type": "Organization", "name": BRAND, "url": SITE + "/"}
    return page(p["title"], p["description"], p["path"], body, {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
        "description": p["description"], "datePublished": str(p["date"]),
        "mainEntityOfPage": SITE + p["path"], "author": org, "publisher": org})


def index(posts):
    if posts:
        cards = "".join(f"""
        <li class="card">
          <h2><a href="{p["path"]}">{esc(p["title"])}</a></h2>
          <p>{esc(p["description"])}</p>
          <p class="meta"><time datetime="{p["date"]}">{nice(p["date"])}</time></p>
        </li>""" for p in posts)
        content = f'<ul class="cards">{cards}\n      </ul>'
    else:
        content = '<p class="lead">The first articles are on their way.</p>'
    desc = "Simple guides on promoting your OnlyFans page and getting more subscribers."
    body = f"""  <section class="title dark">
    <div class="wrap">
      <h1>OnlyFans Marketing Blog</h1>
      <p class="lead">{desc}</p>
    </div>
  </section>
  <section>
    <div class="wrap">
      {content}
    </div>
  </section>
"""
    return page("OnlyFans Marketing Blog", desc, "/blog/", body, {
        "@context": "https://schema.org", "@type": "Blog", "name": "OnlyFans Marketing Blog", "url": SITE + "/blog/"})


def write(path, text):
    f = ROOT / path.strip("/") / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


posts = sorted((load(f) for f in (ROOT / "posts").glob("*.html")), key=lambda p: (p["date"], p["path"]), reverse=True)
shutil.rmtree(ROOT / "blog", ignore_errors=True)  # blog/ only ever holds generated pages
write("/blog/", index(posts))
for p in posts:
    write(p["path"], article(p))
urls = "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in ["/", "/blog/"] + [p["path"] for p in posts])
(ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
print(f"Built {len(posts)} article(s)")
