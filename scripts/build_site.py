#!/usr/bin/env python3
"""Render the repository Markdown as a small static site.

Generates index.html (README.md), README.html, README.es.html and an HTML page
for every other tracked Markdown file, rewriting .md links to .html. No server
is started here.
"""
from __future__ import annotations

import html
import os
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
EXTS = ["fenced_code", "tables", "toc", "sane_lists"]

CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; background: #0d1117; color: #c9d1d9;
  font: 16px/1.65 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
}
a { color: #58a6ff; text-decoration: none; }
a:hover { text-decoration: underline; }
.site-header {
  position: sticky; top: 0; z-index: 10; backdrop-filter: blur(12px);
  background: rgba(13,17,23,.88); border-bottom: 1px solid #21262d;
}
.site-header .wrap {
  max-width: 1120px; margin: 0 auto; padding: 13px 24px;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
}
.brand { color: #f0f6fc; font-weight: 700; letter-spacing: .01em; }
.brand span { color: #2dd4bf; font-weight: 500; }
nav { display: flex; gap: 16px; font-size: 14px; }
nav a[aria-current="page"] { color: #f0f6fc; font-weight: 600; }
main {
  max-width: 1120px; margin: 0 auto; padding: 34px 24px 80px;
}
h1, h2, h3, h4 { color: #f0f6fc; line-height: 1.25; margin-top: 1.6em; }
h1 { font-size: 2.15rem; border-bottom: 1px solid #21262d; padding-bottom: .35em; }
h2 { font-size: 1.55rem; border-bottom: 1px solid #21262d; padding-bottom: .25em; }
h3 { font-size: 1.22rem; }
p, li { color: #c9d1d9; }
strong { color: #f0f6fc; }
blockquote {
  margin: 1.2em 0; padding: .8em 1.1em; border-left: 4px solid #2dd4bf;
  background: #0f1830; color: #b7c7e0; border-radius: 0 8px 8px 0;
}
code {
  background: #161b22; border: 1px solid #21262d; border-radius: 6px;
  padding: .12em .35em; font: .88em ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  color: #e6edf3;
}
pre {
  background: #0b1220; border: 1px solid #21262d; border-radius: 10px;
  padding: 16px 18px; overflow: auto; line-height: 1.5;
}
pre code { background: none; border: 0; padding: 0; font-size: .88em; }
table { width: 100%; border-collapse: collapse; margin: 1.1em 0; display: block; overflow-x: auto; }
th, td { border: 1px solid #30363d; padding: 8px 11px; text-align: left; vertical-align: top; }
th { background: #161b22; color: #f0f6fc; }
tr:nth-child(even) td { background: #0f141c; }
img { max-width: 100%; height: auto; border-radius: 12px; border: 1px solid #21262d; }
hr { border: 0; border-top: 1px solid #21262d; margin: 2em 0; }
.footer { max-width: 1120px; margin: 0 auto; padding: 0 24px 40px; color: #8b949e; font-size: 13px; }
.footer a { color: #8b949e; }
@media (max-width: 700px) {
  .site-header .wrap { align-items: flex-start; flex-direction: column; }
  main { padding: 24px 16px 60px; }
  h1 { font-size: 1.7rem; }
}
"""


def title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def rewrite_links(rendered: str) -> str:
    def repl(match: re.Match) -> str:
        attr, href = match.group(1), match.group(2)
        if href.startswith(("http://", "https://", "#", "mailto:", "data:")):
            return match.group(0)
        path, sep, frag = href.partition("#")
        if path.endswith(".md"):
            path = path[:-3] + ".html"
        suffix = ("#" + frag) if sep else ""
        return f'{attr}="{path}{suffix}"'

    return re.sub(r'(href)="([^"]+)"', repl, rendered)


def render_page(md_path: Path, out_path: Path, *, lang: str = "en",
                home: str | None = None, title: str | None = None) -> None:
    source = md_path.read_text(encoding="utf-8")
    body = markdown.markdown(source, extensions=EXTS, output_format="html5")
    body = rewrite_links(body)
    page_title = title or title_of(source, md_path.stem)
    if home is None:
        home = os.path.relpath(ROOT / "index.html", out_path.parent).replace(os.sep, "/")
    at_root = out_path.parent == ROOT
    if at_root and out_path.name in ("index.html", "README.html"):
        nav = (f'<nav><a href="index.html" aria-current="page">English</a>'
               f'<a href="README.es.html">Español</a></nav>')
    elif at_root and out_path.name == "README.es.html":
        nav = (f'<nav><a href="index.html">English</a>'
               f'<a href="README.es.html" aria-current="page">Español</a></nav>')
    else:
        nav = f'<nav><a href="{home}">← Index</a></nav>'
    page = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title)}</title>
<style>{CSS}</style>
</head>
<body>
<header class="site-header"><div class="wrap">
  <div class="brand">Qwen4-35B-A3B <span>Single-5090</span></div>
  {nav}
</div></header>
<main>
{body}
</main>
<footer class="footer">
  Rendered from <code>{md_path.relative_to(ROOT)}</code> ·
  <a href="{home}">index</a> · local preview
</footer>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    print(f"wrote {out_path.relative_to(ROOT)}")


def main() -> None:
    md_files = []
    for path in sorted(ROOT.rglob("*.md")):
        if any(part in {".git", ".runtime", "__pycache__"} for part in path.parts):
            continue
        md_files.append(path)
    for path in md_files:
        rel = path.relative_to(ROOT)
        out = (ROOT / rel).with_suffix(".html")
        lang = "es" if rel.name.endswith(".es.md") else "en"
        render_page(path, out, lang=lang)
        if rel == Path("README.md"):
            # Keep README.html from the loop and make index.html the entry point.
            (ROOT / "index.html").write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
            print("wrote index.html")


if __name__ == "__main__":
    main()
