"""Converts docs/<lang>/MANUAL.md to build/manual/<lang>/MANUAL.html (shipped
with the program and opened by Help › User manual).

A small converter for the Markdown used in the manual: headings, paragraphs,
lists, tables, fenced code, images, links, bold, italics and inline code.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_URL = "https://github.com/giutr909/Curator"
LANGS = ("pt-BR", "en", "es")

CSS = """
body{font-family:"Segoe UI",system-ui,sans-serif;max-width:980px;margin:2em auto;padding:0 1.2em;line-height:1.55;color:#222}
h1{border-bottom:2px solid #2d7dd2;padding-bottom:.3em}h2{margin-top:2em;border-bottom:1px solid #ddd;padding-bottom:.2em}
img{max-width:100%;border:1px solid #ccc;border-radius:4px;box-shadow:0 1px 4px rgba(0,0,0,.15);margin:.5em 0}
table{border-collapse:collapse;margin:1em 0}th,td{border:1px solid #ccc;padding:.35em .7em;text-align:left;vertical-align:top}
th{background:#eef3fa}tr:nth-child(even) td{background:#f7f7f7}
code{background:#f1f1f1;padding:.1em .3em;border-radius:3px;font-family:Consolas,monospace}
pre{background:#f4f4f4;padding:.8em;overflow:auto;border-radius:4px}pre code{background:none;padding:0}
a{color:#1d65b3}hr{border:none;border-top:1px solid #ddd;margin:2em 0}
@media (prefers-color-scheme:dark){body{background:#1e1e1e;color:#ddd}th{background:#2a3a50}
tr:nth-child(even) td{background:#262626}code,pre{background:#2b2b2b}a{color:#6cb0ff}}
"""


def slug(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def inline(text: str, lang: str) -> str:
    codes: list[str] = []

    def keep_code(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = html.escape(text, quote=False)

    def image(m):
        return f'<img alt="{m.group(1)}" src="{m.group(2)}">'

    def link(m):
        label, target = m.group(1), m.group(2)
        if target.endswith("MANUAL.md"):
            target = target[:-3] + ".html"
        elif target.endswith(".md") and not target.startswith("http"):
            target = f"{PROJECT_URL}/blob/main/docs/{lang}/{target}"
        return f'<a href="{target}">{label}</a>'

    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", image, text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)
    text = re.sub(r"(https?://[^\s<)]+)(?![^<]*</a>)(?![^<]*\">)", r'<a href="\1">\1</a>', text) \
        if "<a " not in text else text
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def convert(md: str, lang: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    para: list[str] = []
    title = "Curator"

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para), lang) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
        elif m := re.match(r"(#{1,6})\s+(.*)", s):
            flush()
            n, text = len(m.group(1)), m.group(2)
            if n == 1:
                title = text
            out.append(f'<h{n} id="{slug(text)}">{inline(text, lang)}</h{n}>')
        elif s == "---":
            flush()
            out.append("<hr>")
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append("<table><tr>" + "".join(f"<th>{inline(c, lang)}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c, lang)}</td>" for c in r) + "</tr>" for r in body)
                       + "</table>")
        elif re.match(r"(\s*)([-*]|\d+\.)\s+", line):
            flush()
            ordered = bool(re.match(r"\s*\d+\.", line))
            tag = "ol" if ordered else "ul"
            items: list[tuple[int, str]] = []
            while i < len(lines) and (m2 := re.match(r"(\s*)([-*]|\d+\.)\s+(.*)", lines[i])):
                items.append((len(m2.group(1)), m2.group(3)))
                i += 1
            i -= 1
            html_items, depth = [f"<{tag}>"], 0
            for indent, text in items:
                level = 1 if indent >= 2 else 0
                while depth < level:
                    html_items.append("<ul>")
                    depth += 1
                while depth > level:
                    html_items.append("</ul>")
                    depth -= 1
                html_items.append(f"<li>{inline(text, lang)}</li>")
            html_items += ["</ul>"] * depth + [f"</{tag}>"]
            out.append("".join(html_items))
        elif not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()
    body = "\n".join(out)
    return (f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8">'
            f"<title>{html.escape(re.sub(r'<[^>]+>', '', title))}</title><style>{CSS}</style></head>"
            f"<body>\n{body}\n</body></html>\n")


def main() -> int:
    for lang in LANGS:
        src = ROOT / "docs" / lang / "MANUAL.md"
        if not src.is_file():
            print("missing", src)
            return 1
        dst = ROOT / "build" / "manual" / lang / "MANUAL.html"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(convert(src.read_text(encoding="utf-8"), lang), encoding="utf-8")
        print("wrote", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
