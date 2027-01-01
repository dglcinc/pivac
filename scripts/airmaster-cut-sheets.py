#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Build the styled Word cut sheets from their markdown sources.

The wording lives in docs/airmaster/cut-sheets/airmaster-cut-sheet-*.md.
This script lays each one out as a .docx beside it: logo and name at the
top, the tagline (the markdown blockquote), the unit's picture beside the
opening paragraph, shaded tables, and a footer with the copyright line.

    uv run --no-project --with python-docx python scripts/airmaster-cut-sheets.py
"""
import datetime
import pathlib
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

SHEETS = pathlib.Path(__file__).resolve().parent.parent / "docs/airmaster/cut-sheets"
BLUE = RGBColor(0x13, 0x5E, 0xA8)
INK = RGBColor(0x22, 0x26, 0x2B)
GREY = RGBColor(0x5B, 0x64, 0x6E)
BLUE_HEX, BAND_HEX, RULE_HEX = "135EA8", "EEF4FA", "C9D6E3"
FONT = "Helvetica Neue"
WIDTH = 7.0  # inches of text on a Letter page with 0.75 in margins
NOTICE = ("© {year} David Lewis. Licensed CC BY-NC 4.0; commercial use by separate licence. "
          "Draft for review. AirMaster is an independent design. Unico and S.M.A.R.T. Control "
          "Board are names of Unico, Inc., which has not reviewed or endorsed it.")


def shade(cell, fill):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:color"), "auto")
    el.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(el)


def borders(table, colour=None):
    """Horizontal rules only, or none when colour is None."""
    el = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        ruled = colour and side in ("top", "bottom", "insideH")
        b.set(qn("w:val"), "single" if ruled else "nil")
        if ruled:
            b.set(qn("w:sz"), "4")
            b.set(qn("w:color"), colour)
        el.append(b)
    table._tbl.tblPr.append(el)


def pad(table, top=70, side=110):
    el = OxmlElement("w:tblCellMar")
    for name, w in (("top", top), ("left", side), ("bottom", top), ("right", side)):
        m = OxmlElement(f"w:{name}")
        m.set(qn("w:w"), str(w))
        m.set(qn("w:type"), "dxa")
        el.append(m)
    table._tbl.tblPr.append(el)


def rule(paragraph, colour=BLUE_HEX, size=12):
    el = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(size))
    b.set(qn("w:space"), "4")
    b.set(qn("w:color"), colour)
    el.append(b)
    paragraph._p.get_or_add_pPr().append(el)


def widths(table, cols):
    """Fixed column widths, stated on the table, its grid and every cell."""
    table.autofit = False
    pr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for old in pr.findall(qn(tag)):
            pr.remove(old)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(round(sum(cols) * 1440)))
    w.set(qn("w:type"), "dxa")
    pr.append(w)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    pr.append(layout)
    for g, c in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), cols):
        g.set(qn("w:w"), str(round(c * 1440)))
    for row in table.rows:
        for cell, c in zip(row.cells, cols):
            cell.width = Inches(c)


def runs(paragraph, text, size=10, colour=INK, bold=False, italic=False):
    """Add text, honouring **bold** and `code` spans."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        r = paragraph.add_run(part.strip("*") if part.startswith("**") else part.strip("`"))
        r.font.name = "Menlo" if part.startswith("`") else FONT
        r.font.size = Pt(size - 1 if part.startswith("`") else size)
        r.font.color.rgb = colour
        r.bold = bold or part.startswith("**")
        r.italic = italic
    return paragraph


def para(doc, text="", size=10, colour=INK, before=0, after=6, **kw):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.12
    if text:
        runs(p, text, size, colour, **kw)
    return p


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
            out.append(("table", [rows[0]] + rows[2:]))
        elif re.match(r"\d+\. ", l):
            items = []
            while i < len(lines) and (m := re.match(r"\d+\. (.*)", lines[i])):
                items.append(m[1]); i += 1
            out.append(("list", items))
        else:
            out.append(("p", l)); i += 1
    return out


def table(doc, rows):
    n = len(rows[0])
    longest = [max(len(r[c]) for r in rows) for c in range(n)]
    weight = [min(max(x, 8), 60) for x in longest]
    cols = [WIDTH * w / sum(weight) for w in weight]
    t = doc.add_table(rows=len(rows), cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t, RULE_HEX); pad(t); widths(t, cols)
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            cell = t.cell(r, c)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            if r == 0:
                shade(cell, BLUE_HEX)
                runs(p, text, 9.5, RGBColor(0xFF, 0xFF, 0xFF), bold=True)
            else:
                if r % 2 == 0:
                    shade(cell, BAND_HEX)
                first = c == 0 and n > 1
                runs(p, text, 9.5, BLUE if first else INK, bold=first)
    para(doc, after=2)


def masthead(doc, audience):
    t = doc.add_table(rows=1, cols=2)
    borders(t); widths(t, [4.6, 2.4])
    left = t.cell(0, 0).paragraphs[0]
    left.add_run().add_picture(str(SHEETS / "airmaster-logo.png"), height=Inches(0.55))
    r = left.add_run("  AirMaster")
    r.font.name, r.font.size, r.bold = FONT, Pt(26), True
    r.font.color.rgb = BLUE
    right = t.cell(0, 1).paragraphs[0]
    right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    right.paragraph_format.space_before = Pt(14)
    runs(right, audience.upper(), 9, GREY, bold=True)
    rule(para(doc, after=8))


def footer(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.add_run().add_picture(str(SHEETS / "airmaster-logo.png"), height=Inches(0.2))
    runs(p, "  " + NOTICE.format(year=datetime.date.today().year), 7, GREY)


def build(src):
    blocks = parse(src.read_text())
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.left_margin = s.right_margin = Inches(0.75)
    s.top_margin, s.bottom_margin = Inches(0.6), Inches(0.75)
    footer(s)

    kinds = [k for k, _ in blocks]
    title = blocks[kinds.index("h1")][1]
    head = blocks[:kinds.index("h2")]
    audience = next((t for k, t in head if k == "p" and t.startswith("Cut sheet for")), "")
    lead = [t for k, t in head if k == "p" and not t.startswith("Cut sheet for")]
    image = next((t for k, t in head if k == "image"), None)

    masthead(doc, audience.split(".")[0])
    para(doc, title, 17, INK, after=4, bold=True)
    for k, t in head:
        if k == "quote":
            para(doc, t, 13, BLUE, after=10, italic=True)
    hero = doc.add_table(rows=1, cols=2)
    borders(hero); widths(hero, [3.9, 3.1])
    cell = hero.cell(0, 0)
    for n, t in enumerate(lead):
        p = cell.paragraphs[0] if n == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        runs(p, t, 11)
    if image:
        pic = hero.cell(0, 1).paragraphs[0]
        pic.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        pic.add_run().add_picture(str(SHEETS / image), width=Inches(2.9))

    for kind, payload in blocks[kinds.index("h2"):]:
        if kind == "h2":
            p = para(doc, payload, 13, BLUE, before=10, after=6, bold=True)
            p.paragraph_format.keep_with_next = True
            rule(p, RULE_HEX, 6)
        elif kind == "h3":
            para(doc, payload, 11, INK, before=6, after=4, bold=True).paragraph_format.keep_with_next = True
        elif kind == "table":
            table(doc, payload)
        elif kind == "list":
            for n, item in enumerate(payload, 1):
                p = para(doc, after=3)
                p.paragraph_format.left_indent = Inches(0.25)
                p.paragraph_format.first_line_indent = Inches(-0.25)
                runs(p, f"{n}.", 10, BLUE, bold=True)
                runs(p, "  " + item, 10)
        elif kind == "p":
            para(doc, payload)
    out = src.with_suffix(".docx")
    doc.save(out)
    return out


if __name__ == "__main__":
    for src in sorted(SHEETS.glob("airmaster-cut-sheet-*.md")):
        print(build(src).relative_to(SHEETS.parent.parent.parent))
