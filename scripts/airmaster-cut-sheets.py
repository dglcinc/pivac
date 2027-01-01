#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Build the AirMaster cut sheets as PDFs from their markdown sources.

The wording lives in docs/airmaster/cut-sheets/airmaster-cut-sheet-*.md.
This script lays each one out the way equipment makers lay out a spec
sheet and prints it to a PDF beside the markdown with headless Chrome:
a banner with the product name and the audience, a second band with the
sheet's title, two columns of text, label-and-value rows for every
table, and a footer with the mark and the copyright line on each page.

What the markdown means here:
    # Title             the second band
    > Tagline           the line under the bands
    Cut sheet for X.    the audience, at the right of the banner
    ![alt](file)        the product picture, top of the first column
    ## Heading          a section
    two-column table    label and value rows (the header row is dropped);
                        numbered steps when the first column is numbers
    three-column table  rows grouped under each value of the first column

    python3 scripts/airmaster-cut-sheets.py
"""
import datetime
import html
import pathlib
import re
import subprocess
import tempfile

SHEETS = pathlib.Path(__file__).resolve().parent.parent / "docs/airmaster/cut-sheets"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
NOTICE = ("AirMaster is an independent design. Unico and S.M.A.R.T. Control Board are names of "
          "Unico, Inc., which has not reviewed or endorsed it. Draft for review.")
# The DL mark, drawn as in AirMaster/web/icon.svg, with a ring in place of its white square.
MARK = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="-5.2 -5.2 10.4 10.4">
<circle r="5.1" fill="#fff"/><circle r="4.8" fill="#135ea8"/>
<circle r="4.35" fill="none" stroke="#fff" stroke-width="0.2"/>
<path fill="#fff" fill-rule="evenodd" d="M -2.35 1.01 L -2.35 -2.51 A 0.24 0.24 0 0 1 -2.11 -2.75 L -1.55 -2.75 A 2 2 0 0 1 -1.55 1.25 L -2.11 1.25 A 0.24 0.24 0 0 1 -2.35 1.01 Z M -1.55 -1.95 L -1.55 0.45 A 1.2 1.2 0 0 0 -1.55 -1.95 Z"/>
<path fill="#fff" d="M 0.8 -1.23 A 0.24 0.24 0 0 1 1.04 -1.47 L 1.36 -1.47 A 0.24 0.24 0 0 1 1.6 -1.23 L 1.6 1.59 A 0.14 0.14 0 0 0 1.74 1.73 L 2.793 1.73 A 0.24 0.24 0 0 1 3.033 1.97 L 3.033 2.29 A 0.24 0.24 0 0 1 2.793 2.53 L 1.04 2.53 A 0.24 0.24 0 0 1 0.8 2.29 Z"/>
</svg>"""

CSS = """
@page { size: Letter; margin: 0; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; }
body { font: 9.6pt/1.38 "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1f2328; }
.mast { position: fixed; top: 0; left: 0; right: 0; }
.mast .name { background: #0b2f57; color: #fff; height: 0.72in; padding: 0 0.5in;
  display: flex; align-items: center; justify-content: space-between; }
.mast .name b { font-size: 21pt; letter-spacing: 0.2pt; display: flex; align-items: center; gap: 0.12in; }
.mast .name svg { height: 0.44in; }
.mast .name span { font-size: 10.5pt; letter-spacing: 1.6pt; text-transform: uppercase; font-weight: 300; }
.mast .title { background: #135ea8; color: #fff; height: 0.5in; padding: 0 0.5in;
  display: flex; align-items: center; font-size: 15.5pt; font-weight: 300; }
.foot { position: fixed; bottom: 0; left: 0; right: 0; height: 0.78in; padding: 0 0.5in; }
.foot .in { border-top: 1.6pt solid #135ea8; padding-top: 0.09in; display: flex;
  justify-content: space-between; align-items: center; gap: 0.4in; font-size: 6.8pt; color: #59636e; line-height: 1.35; }
.foot b { color: #1f2328; }
.foot .brand { display: flex; align-items: center; gap: 0.07in; font-size: 13pt; font-weight: 700; color: #135ea8; }
.foot .brand svg { height: 0.3in; }
table.page { width: 100%; border-collapse: collapse; }
table.page td { padding: 0 0.5in; }
.top { height: 1.42in; } .bottom { height: 0.9in; }
.tag { font-size: 13pt; line-height: 1.3; font-style: italic; font-weight: 300; color: #135ea8; margin: 0 0 0.16in; }
.cols { column-count: 2; column-gap: 0.32in; }
.photo { width: 100%; border-radius: 5pt; margin: 0 0 0.12in; display: block; }
p { margin: 0 0 0.09in; }
p.lead { font-size: 10.4pt; }
h2 { font-size: 13pt; font-weight: 500; color: #135ea8; margin: 0.17in 0 0.07in; break-after: avoid; }
h3 { font-size: 9.8pt; font-weight: 600; color: #135ea8; margin: 0.1in 0 0; padding-bottom: 2pt;
  border-bottom: 0.8pt solid #1f2328; break-after: avoid; }
.rows { margin: 0 0 0.1in; border-top: 0.8pt solid #1f2328; }
h3 + .rows { border-top: 0; }
.row { display: grid; grid-template-columns: 1.18in 1fr; column-gap: 0.12in; padding: 3.2pt 0;
  border-bottom: 0.5pt solid #d0d7de; break-inside: avoid; }
.row .k { font-weight: 600; }
ol { margin: 0 0 0.1in; padding: 0; list-style: none; counter-reset: n; }
ol li { counter-increment: n; position: relative; padding-left: 0.2in; margin-bottom: 3pt; break-inside: avoid; }
ol li::before { content: counter(n); position: absolute; left: 0; font-weight: 700; color: #135ea8; }
code { font: 8.6pt Menlo, monospace; }
"""


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def parse(text):
    """Markdown subset → [(kind, payload)]: h1, h2, h3, quote, image, table, list, p."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        l = lines[i].rstrip()
        if not l or l.startswith("<!--"):
            i += 1
        elif m := re.match(r"(#{1,3}) (.*)", l):
            out.append((f"h{len(m[1])}", m[2])); i += 1
        elif l.startswith("> "):
            out.append(("quote", l[2:])); i += 1
        elif m := re.match(r"!\[(.*?)\]\((.*?)\)", l):
            out.append(("image", m[2])); i += 1
        elif l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            out.append(("table", rows[2:]))
        elif re.match(r"\d+\. ", l):
            items = []
            while i < len(lines) and (m := re.match(r"\d+\. (.*)", lines[i])):
                items.append(m[1]); i += 1
            out.append(("list", items))
        else:
            out.append(("p", l)); i += 1
    return out


def rows(pairs):
    return '<div class="rows">' + "".join(
        f'<div class="row"><div class="k">{inline(k)}</div><div>{inline(v)}</div></div>' for k, v in pairs) + "</div>"


def table(body):
    if all(r[0].isdigit() for r in body):
        return "<ol>" + "".join(f"<li>{inline(' '.join(r[1:]))}</li>" for r in body) + "</ol>"
    if len(body[0]) == 2:
        return rows(body)
    groups = {}
    for first, *rest in body:
        groups.setdefault(first, []).append((rest[0], " ".join(rest[1:])))
    return "".join(f"<h3>{inline(g)}</h3>{rows(r)}" for g, r in groups.items())


def page(src):
    blocks = parse(src.read_text())
    title = next(t for k, t in blocks if k == "h1")
    audience = next((t for k, t in blocks if k == "p" and t.startswith("Cut sheet for")), "")
    audience = audience.split(".")[0].removeprefix("Cut sheet ")
    tag = next((t for k, t in blocks if k == "quote"), "")
    body, lead = [], True
    for kind, payload in blocks:
        if kind in ("h1", "quote") or (kind == "p" and payload.startswith("Cut sheet for")):
            continue
        if kind == "h2":
            lead = False
            body.append(f"<h2>{inline(payload)}</h2>")
        elif kind == "h3":
            body.append(f"<h3>{inline(payload)}</h3>")
        elif kind == "image":
            body.append(f'<img class="photo" src="{(SHEETS / payload).as_uri()}">')
        elif kind == "table":
            body.append(table(payload))
        elif kind == "list":
            body.append("<ol>" + "".join(f"<li>{inline(i)}</li>" for i in payload) + "</ol>")
        else:
            body.append(f'<p{" class=lead" if lead else ""}>{inline(payload)}</p>')
    year = datetime.date.today().year
    return f"""<!doctype html><meta charset="utf-8"><style>{CSS}</style>
<div class="mast"><div class="name"><b>{MARK}AirMaster</b><span>{inline(audience)}</span></div>
<div class="title">{inline(title)}</div></div>
<div class="foot"><div class="in"><div><b>© {year} David Lewis.</b> Licensed CC BY-NC 4.0; commercial use by
separate licence.<br>{NOTICE}</div><div class="brand">{MARK}AirMaster</div></div></div>
<table class="page"><thead><tr><td><div class="top"></div></td></tr></thead>
<tfoot><tr><td><div class="bottom"></div></td></tr></tfoot>
<tbody><tr><td><p class="tag">{inline(tag)}</p><div class="cols">{''.join(body)}</div></td></tr></tbody></table>"""


def build(src):
    out = src.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as tmp:
        page_file = pathlib.Path(tmp) / "sheet.html"
        page_file.write_text(page(src))
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={tmp}/profile", f"--print-to-pdf={out}", page_file.as_uri()],
                       check=True, capture_output=True)
    return out


if __name__ == "__main__":
    for src in sorted(SHEETS.glob("airmaster-cut-sheet-*.md")):
        print(build(src).relative_to(SHEETS.parent.parent.parent))
