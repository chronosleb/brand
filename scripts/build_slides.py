"""Build the Chronos slide template, templates/slides/chronos-slides.pptx.

    python3 scripts/build_slides.py              # the .pptx
    python3 scripts/build_slides.py --previews   # and templates/slides/preview/

The .pptx is a real template: two slide masters, Chronos Night (dark slides)
and Chronos Day (light ones), each with its own theme (the palette's
colours, Bricolage Grotesque for headings and Figtree for text) and the same
twelve layouts. The cover and the closing lie on the red table, and a section
opens on plain red, in both. The layouts are named "Night · Title", "Day · Title" and so on. Every layout
has real placeholders, so a new slide from the layout menu works in
PowerPoint, Keynote and Google Slides, and the file holds one example slide
per layout. Google Slides opens the same file (Drive > Upload > Open with
Google Slides), so the layouts stick to what it keeps: placeholders, plain
rectangles, solid fills and PNG logos.

Sources (edit these): colours/colours.json, the logos in logo/, the fonts in
fonts/, templates/red-table.png, the example pictures in
templates/documents/assets/work/ (the website's), and the layouts and example
slides below.

Generated (don't edit by hand): templates/slides/chronos-slides.pptx and
templates/slides/preview/. Written by hand: everything else in
templates/slides/ (the HTML deck, the AI brief, the README).

Needs: Python 3 with python-pptx, Pillow, fontTools and brotli
(pip install python-pptx pillow fonttools brotli) and rsvg-convert.
--previews also needs LibreOffice (soffice), pdftoppm (poppler-utils) and the
two fonts installed, or LibreOffice draws the slides in other fonts.
"""

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.opc.constants import CONTENT_TYPE as CT
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml
from pptx.parts.slide import SlideLayoutPart, SlideMasterPart

from build import picture  # a part of the red table

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "templates" / "slides"
PPTX = OUT / "chronos-slides.pptx"
PREVIEW = OUT / "preview"
ASSETS = OUT / "assets"
PALETTE = json.loads((ROOT / "colours" / "colours.json").read_text())["colours"]
C = {k: v["hex"] for k, v in PALETTE.items()}

NS = (
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
)
LANG = "en-GB"
HEAD = "Bricolage Grotesque"  # headlines: bold, tight, sentence case, never italic
TEXT = "Figtree"  # text, and everything small
CREAM = C["cream"]  # words on the red table

# --- The grid ----------------------------------------------------------------
# A 16:9 slide, 13.333 x 7.5 in, drawn in pixels of a 1280 x 720 slide (one px
# is 9525 EMU). Twelve columns of 64 px with 32 px gutters between 80 px
# margins; the title on top at 60 px, the footer row at 648-680 px.
W, H = 1280, 720
M = 80
TOP = 60
FOOT = 648


def emu(v):
    return int(round(v * 9525))


def col(i):
    """The left edge of column i (0-11)."""
    return M + i * 96


def span(n):
    """The width of n columns."""
    return n * 96 - 32


# --- The two looks --------------------------------------------------------------
# Night: dark slides, with the white wordmark. Day: light ones, with the red
# wordmark. The theme slots mean
# the same in both: background 1 is the page, text 1 the text, background 2
# the surface (cards), text 2 the muted text.


LOOKS = {
    "night": dict(
        name="Night",
        bg=C["night-background"],
        surface=C["night-surface"],
        surface2=C["night-surface-2"],
        rule=C["night-border"],
        head=C["day-surface"],  # titles, big numbers and the rules under them
        text=C["night-text"],
        muted=C["night-muted"],
        red_text=C["night-red-text"],
        accent=C["night-accent"],
        wordmark="white",
        theme=dict(
            dk1=C["night-background"], lt1=C["night-text"], dk2=C["night-surface"], lt2=C["night-muted"],
            accent1=C["red"], accent2=C["night-secondary"], accent3=C["night-accent"], accent4=C["steel"],
            accent5=C["night-red-text"], accent6=C["night-surface-2"],
            hlink=C["night-red-text"], folHlink=C["night-muted"],
        ),
        # Night is a dark master: background 1 is dark 1, text 1 is light 1.
        clrmap='bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2"',
    ),
    "day": dict(
        name="Day",
        bg=C["day-background"],
        surface=C["day-surface"],
        surface2=C["day-surface-2"],
        rule=C["day-border"],
        head=C["night-background"],
        text=C["day-text"],
        muted=C["day-muted"],
        red_text=C["day-red-text"],
        accent=C["day-accent"],
        wordmark="red",
        theme=dict(
            dk1=C["day-text"], lt1=C["day-background"], dk2=C["day-muted"], lt2=C["day-surface"],
            accent1=C["red"], accent2=C["day-secondary"], accent3=C["day-accent"], accent4=C["steel"],
            accent5=C["day-red-text"], accent6=C["day-border"],
            hlink=C["day-red-text"], folHlink=C["day-muted"],
        ),
        clrmap='bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2"',
    ),
}
WHITE = C["day-surface"]  # #ffffff: text on red
RED_GROUND = C["day-red-text"]  # #9c3231: a section's ground


def hexv(colour):
    return colour.lstrip("#").upper()


# --- Text styles ---------------------------------------------------------------
# Sizes in points (a 1280 px slide is 960 pt wide). Headlines are Bricolage
# Grotesque bold, set tight (-0.033 em, as on the website); everything small is
# Figtree in sentence case: no labels in capitals.

STYLES = {
    # name: font, size, bold, colour key, line spacing, tracking (em)
    "cover": (HEAD, 72, True, "cream", 0.84, -0.033),
    "covertext": (TEXT, 18, True, "cream", 1.25, 0),
    "section": (HEAD, 88, True, "white", 0.84, -0.033),
    "sectionnum": (HEAD, 44, True, "white", 0.9, -0.033),
    "sectiontext": (TEXT, 18, True, "white", 1.3, 0),
    "statement": (HEAD, 76, True, "head", 0.84, -0.033),
    "title": (HEAD, 46, True, "head", 0.86, -0.033),
    "number": (HEAD, 80, True, "head", 0.9, -0.033),
    "subhead": (HEAD, 20, True, "head", 1.0, -0.02),
    "quote": (HEAD, 46, True, "head", 0.9, -0.033),
    "lead": (TEXT, 16, False, "muted", 1.35, 0),
    "body": (TEXT, 18, False, "text", 1.3, 0),
    "column": (TEXT, 15.5, False, "text", 1.35, 0),
    "small": (TEXT, 14, False, "muted", 1.4, 0),
    "label": (TEXT, 15, True, "head", 1.2, 0),
    "caption": (TEXT, 13, False, "muted", 1.4, 0),
    "stepnum": (HEAD, 20, True, "red_text", 1.0, -0.02),
    "footer": (TEXT, 10, True, "muted", 1.0, 0),
    "contact": (TEXT, 15, True, "cream", 1.3, 0),
}


def colour_of(look, key):
    return {"white": WHITE, "cream": CREAM}.get(key) or look[key]


def rpr(look, name, tag="a:defRPr", colour=None, size=None):
    font, base, bold, ckey, _, track = STYLES[name]
    size = size or base
    attrs = f'lang="{LANG}" ' if tag == "a:rPr" else ""
    attrs += f'sz="{round(size * 100)}" b="{int(bold)}" i="0"'
    if track:
        attrs += f' spc="{round(track * size * 100)}"'
    fill = hexv(colour or colour_of(look, ckey))
    return f'<{tag} {attrs}><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:latin typeface="{font}"/></{tag}>'


def ppr(look, name, level=1, align="l", after=0, before=0, bullet=None, marl=0, indent=0, size=None, colour=None):
    """A lstStyle level: paragraph spacing, an optional bullet, the run style.
    bullet: (character, colour, size %)."""
    line = STYLES[name][4]
    if bullet:
        char, colour, percent = bullet
        bu = (
            f'<a:buClr><a:srgbClr val="{hexv(colour)}"/></a:buClr><a:buSzPct val="{percent * 1000}"/>'
            f'<a:buFont typeface="Arial"/><a:buChar char="{char}"/>'
        )
    else:
        bu = "<a:buNone/>"
    return (
        f'<a:lvl{level}pPr marL="{emu(marl)}" indent="{emu(indent)}" algn="{align}">'
        f'<a:lnSpc><a:spcPct val="{round(line * 100000)}"/></a:lnSpc>'
        f'<a:spcBef><a:spcPts val="{round(before * 100)}"/></a:spcBef>'
        f'<a:spcAft><a:spcPts val="{round(after * 100)}"/></a:spcAft>'
        f"{bu}{rpr(look, name, size=size, colour=colour)}</a:lvl{level}pPr>"
    )


def lst(look, name, align="l"):
    """The lstStyle of a placeholder in one style."""
    if name == "body":
        # First level: paragraphs. Second: an en-dash list in muted colour.
        # Third: smaller.
        return (
            ppr(look, "body", after=9)
            + ppr(look, "body", level=2, after=6, bullet=("–", look["muted"], 100), marl=24, indent=-24,
                  size=15.5)
            + ppr(look, "small", level=3, after=4, bullet=("–", look["muted"], 100), marl=48, indent=-24)
        )
    return ppr(look, name, align=align)


# --- Paragraphs and runs ---------------------------------------------------------
# Text is a list of paragraphs; a paragraph is a string, or a list of strings
# and ("red", word) pairs (the one red word of a title), optionally with
# ("lvl", n) first for a list level.


def runs(look, para, size=None):
    out = []
    for part in para:
        if isinstance(part, tuple) and part[0] == "red":
            # The one red word: the same letters in the look's red text colour.
            out.append(
                f'<a:r><a:rPr lang="{LANG}" dirty="0">'
                f'<a:solidFill><a:srgbClr val="{hexv(look["red_text"])}"/></a:solidFill>'
                f'</a:rPr><a:t>{escape(part[1])}</a:t></a:r>'
            )
        else:
            # A line break (Shift+Enter) where the text has "\n".
            out.append(f'<a:br><a:rPr lang="{LANG}"/></a:br>'.join(
                f'<a:r><a:rPr lang="{LANG}" dirty="0"/><a:t>{escape(line)}</a:t></a:r>' for line in part.split("\n")
            ))
    return "".join(out)


def paragraphs(look, paras):
    out = []
    for para in paras:
        if isinstance(para, str):
            para = [para]
        level = 0
        if para and isinstance(para[0], tuple) and para[0][0] == "lvl":
            level, para = para[0][1], para[1:]
        ppr_xml = f'<a:pPr lvl="{level}"/>' if level else ""
        out.append(f"<a:p>{ppr_xml}{runs(look, para)}</a:p>")
    return "".join(out) or "<a:p/>"


# --- Shapes ----------------------------------------------------------------------


class Tree:
    """The shapes of one layout or slide, as XML, with their ids."""

    def __init__(self, first_id=2):
        self.next_id = first_id
        self.xml = []

    def sid(self):
        self.next_id += 1
        return self.next_id - 1

    def xfrm(self, box):
        x, y, w, h = box
        return f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'

    def placeholder(self, look, kind, idx, name, box, style, prompt, anchor="t", fill=None, align="l",
                    insets=(0, 0, 0, 0), wrap=True, autofit=True, lst_xml=None):
        """A placeholder. kind: title, ctrTitle, subTitle, body, pic, ftr, sldNum."""
        ph_attrs = f'type="{kind}"'
        if kind not in ("title", "ctrTitle"):
            ph_attrs += f' sz="quarter" idx="{idx}"' if kind != "subTitle" else f' idx="{idx}"'
        fill_xml = f'<a:solidFill><a:srgbClr val="{hexv(fill)}"/></a:solidFill>' if fill else "<a:noFill/>"
        l, t, r, b = (emu(v) for v in insets)
        if STYLES[style][0] == HEAD:
            autofit = False  # headlines keep their size; write fewer words instead
        fit = "<a:normAutofit/>" if autofit else "<a:noAutofit/>"
        body = (
            f'<a:bodyPr vert="horz" wrap="{"square" if wrap else "none"}" lIns="{l}" tIns="{t}" rIns="{r}" '
            f'bIns="{b}" rtlCol="0" anchor="{anchor}" anchorCtr="0">{fit}</a:bodyPr>'
        )
        if kind == "sldNum":
            text = (
                f'<a:p><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum">'
                f'<a:rPr lang="{LANG}"/><a:t>‹#›</a:t></a:fld></a:p>'
            )
        else:
            text = paragraphs(look, prompt if isinstance(prompt, list) else [prompt])
        self.xml.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self.sid()}" name="{escape(name)}"/>'
            f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph {ph_attrs}/></p:nvPr></p:nvSpPr>'
            f'<p:spPr>{self.xfrm(box)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill_xml}<a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody>{body}<a:lstStyle>{lst_xml or lst(look, style, align)}</a:lstStyle>{text}</p:txBody></p:sp>'
        )

    def rect(self, box, colour, name="Rule"):
        self.xml.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self.sid()}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>'
            f'<p:spPr>{self.xfrm(box)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{hexv(colour)}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p><a:endParaRPr lang="{LANG}"/></a:p></p:txBody></p:sp>'
        )

    def text(self, look, box, paras, style, name="Text", fill=None, anchor="t", insets=(0, 0, 0, 0), wrap=True,
             align="l", colour=None, size=None, gap=0):
        """A plain text box (not a placeholder): fixed words in a layout, or a card on a slide.
        paras: strings in `style`, or (style, string) pairs; gap: points after each paragraph."""
        fill_xml = f'<a:solidFill><a:srgbClr val="{hexv(fill)}"/></a:solidFill>' if fill else "<a:noFill/>"
        l, t, r, b = (emu(v) for v in insets)
        body = ""
        for p in paras:
            pstyle, ptext = p if isinstance(p, tuple) else (style, p)
            line = STYLES[pstyle][4]
            body += (
                f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPct val="{round(line * 100000)}"/></a:lnSpc>'
                f'<a:spcAft><a:spcPts val="{round(gap * 100)}"/></a:spcAft></a:pPr>'
                f'<a:r>{rpr(look, pstyle, tag="a:rPr", colour=colour, size=size)}<a:t>{escape(ptext)}</a:t></a:r></a:p>'
            )
        self.xml.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self.sid()}" name="{escape(name)}"/><p:cNvSpPr txBox="1"/>'
            f'<p:nvPr userDrawn="1"/></p:nvSpPr>'
            f'<p:spPr>{self.xfrm(box)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill_xml}<a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr vert="horz" wrap="{"square" if wrap else "none"}" lIns="{l}" tIns="{t}" rIns="{r}" '
            f'bIns="{b}" rtlCol="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>'
        )

    def picture(self, rid, box, name, descr=""):
        self.xml.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{self.sid()}" name="{escape(name)}" descr="{escape(descr)}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr>{self.xfrm(box)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
        )

    def sp_tree(self):
        return (
            '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/>'
            f'<a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>{"".join(self.xml)}</p:spTree>'
        )


# --- Pictures ----------------------------------------------------------------------

WORDMARK_RATIO = 1919.0 / 511.75  # the wordmark's viewBox


# Where the red table sits on a slide: (scale, left, top), slide pixels per unit
# of the picture and the point of it in the corner (see build.py).
COVER = (0.95, 640, 318)


def make_pictures(tmp):
    """The pictures the layouts and examples use: {key: path}."""
    work = ROOT / "templates" / "documents" / "assets" / "work"
    pics = {
        "wordmark-white": ROOT / "logo" / "png" / "chronos-wordmark-white-1200w.png",
        "wordmark-red": ROOT / "logo" / "png" / "chronos-wordmark-red-1200w.png",
        "wordmark-cream": ROOT / "logo" / "png" / "chronos-wordmark-cream-1200w.png",
        "drone": work / "fpv-drone.jpg",
        "robot": work / "landmine-robot.jpg",
    }
    pics["table"] = tmp / "table.jpg"
    picture(W, H, COVER, scale=2).save(pics["table"], "JPEG", quality=82, subsampling=0, optimize=True)
    return pics


# --- The layouts ------------------------------------------------------------------------
# Each layout is a function (tree, look, pics) that adds its shapes. Placeholder
# indexes: 0 the title, 14 onwards the layout's own; 11 the footer text, 12 the
# slide number.


def footer(t, look, pics, number_right=1200, text=True):
    """The small wordmark bottom left, the footer text and the slide number bottom right."""
    ww = 120
    t.picture(pics[f"wordmark-{look['wordmark']}"], (M, FOOT, ww, ww / WORDMARK_RATIO), "Chronos wordmark", "Chronos")
    if text:
        t.placeholder(look, "ftr", 11, "Footer", (col(6), FOOT, number_right - 48 - col(6), 32), "footer",
                      "chronosleb.com", anchor="ctr", align="r", autofit=False)
    t.placeholder(look, "sldNum", 12, "Slide number", (number_right - 40, FOOT, 40, 32), "footer", "",
                  anchor="ctr", align="r", autofit=False)


def title_ph(t, look, box=None, prompt="Slide title in sentence case"):
    t.placeholder(look, "title", 0, "Title", box or (M, TOP, span(11), 124), "title", prompt)


def lay_cover(t, look, pics):
    t.picture(pics["table"], (0, 0, W, H), "The red table", "")
    t.placeholder(look, "ctrTitle", 0, "Title", (60, 300, 1164, 190), "cover", "Title of the talk")
    t.placeholder(look, "subTitle", 1, "Subtitle", (62, 504, span(8), 62), "covertext",
                  "One line that says what this deck is for")
    t.picture(pics["wordmark-cream"], (62, 628, 190, 190 / WORDMARK_RATIO), "Chronos wordmark", "Chronos")
    t.placeholder(look, "body", 14, "Presenter and date", (col(6), 636, 1224 - col(6), 36), "covertext",
                  "Presenter, date", anchor="ctr", align="r", autofit=False)


def lay_section(t, look, pics):
    t.rect((0, 0, W, H), RED_GROUND, "Red ground")
    t.placeholder(look, "body", 14, "Section number", (M, TOP, 160, 64), "sectionnum", "1", autofit=False)
    t.placeholder(look, "title", 0, "Section title", (M, 240, span(12), 220), "section", "Section title", anchor="b")
    t.placeholder(look, "body", 15, "Section summary", (M, 488, span(8), 90), "sectiontext",
                  "One line on what this section covers.")
    ww = 120
    t.picture(pics["wordmark-white"], (M, FOOT, ww, ww / WORDMARK_RATIO), "Chronos wordmark", "Chronos")
    t.placeholder(look, "sldNum", 12, "Slide number", (1160, FOOT, 40, 32), "footer", "", anchor="ctr", align="r",
                  autofit=False, lst_xml=ppr(look, "footer", align="r", colour=WHITE))


def lay_title_text(t, look, pics):
    title_ph(t, look, (M, TOP, span(5) + 32, 420))
    t.placeholder(look, "body", 1, "Text", (col(6), TOP + 8, span(6), 520), "body",
                  ["Text in Figtree. A few short lines, one idea per slide.", [("lvl", 1), "A list item"],
                   [("lvl", 1), "Another list item"]])
    footer(t, look, pics)


def lay_two_columns(t, look, pics):
    title_ph(t, look)
    for i, x in enumerate((M, 688)):
        t.rect((x, 264, 512, 2), look["head"])
        t.placeholder(look, "body", 14 + 2 * i, f"Column {i + 1} heading", (x, 288, 512, 36), "subhead",
                      "Column heading", autofit=False)
        t.placeholder(look, "body", 15 + 2 * i, f"Column {i + 1} text", (x, 340, 512, 260), "column",
                      "A few lines of text for this column.")
    footer(t, look, pics)


def lay_picture(t, look, pics):
    t.placeholder(look, "pic", 14, "Picture", (640, 0, 640, 720), "caption", "Picture", fill=look["surface"],
                  anchor="ctr", align="ctr")
    title_ph(t, look, (M, TOP, span(5) + 32, 300))
    t.placeholder(look, "body", 1, "Text", (M, 392, span(5), 200), "small",
                  "A few lines about the picture.", anchor="b")
    footer(t, look, pics, number_right=560, text=False)


def lay_statement(t, look, pics):
    t.placeholder(look, "title", 0, "Statement", (M, TOP, span(12), 528), "statement",
                  [["One big line, with one ", ("red", "word"), " in red."]], anchor="ctr")
    footer(t, look, pics)


def lay_numbers(t, look, pics):
    title_ph(t, look)
    for i in range(3):
        x = col(4 * i)
        t.rect((x, 264, span(4), 2), look["head"])
        t.placeholder(look, "body", 14 + 3 * i, f"Number {i + 1}", (x, 284, span(4), 122), "number", "00",
                      autofit=False)
        t.placeholder(look, "body", 15 + 3 * i, f"Number {i + 1} label", (x, 424, span(4), 28), "label",
                      "What the number counts", autofit=False)
        t.placeholder(look, "body", 16 + 3 * i, f"Number {i + 1} note", (x, 458, span(4), 130), "caption",
                      "A short note: where it comes from.")
    footer(t, look, pics)


def lay_steps(t, look, pics):
    title_ph(t, look)
    t.rect((M, 264, span(12), 2), look["head"])
    for i in range(4):
        x = col(3 * i)
        t.placeholder(look, "body", 14 + 3 * i, f"Step {i + 1} number", (x, 288, span(3), 32), "stepnum",
                      f"{i + 1}", autofit=False)
        t.placeholder(look, "body", 15 + 3 * i, f"Step {i + 1} title", (x, 332, span(3), 62), "subhead",
                      "Step title", autofit=False)
        t.placeholder(look, "body", 16 + 3 * i, f"Step {i + 1} text", (x, 402, span(3), 190), "small",
                      "One or two short lines.")
    footer(t, look, pics)


def lay_people(t, look, pics):
    title_ph(t, look)
    for i in range(4):
        x = col(3 * i)
        t.rect((x, 264, span(3), 2), look["head"])
        t.placeholder(look, "body", 15 + 3 * i, f"Name {i + 1}", (x, 286, span(3), 58), "subhead", "Name Surname",
                      autofit=False)
        t.placeholder(look, "body", 16 + 3 * i, f"Title {i + 1}", (x, 348, span(3), 28), "small", "Title",
                      autofit=False)
        t.placeholder(look, "pic", 14 + 3 * i, f"Portrait {i + 1}", (x, 392, span(3), 220), "caption", "Portrait",
                      fill=look["surface"], anchor="ctr", align="ctr")
    footer(t, look, pics)


def lay_quote(t, look, pics):
    # The quote is the slide's title, so the outline and accessibility
    # checkers see it.
    t.placeholder(look, "title", 0, "Quote", (M, TOP, span(12), 390), "quote",
                  "“A short quote, in the speaker’s own words.”")
    t.placeholder(look, "body", 14, "Name", (M, 492, span(6), 28), "label", "Name Surname", autofit=False)
    t.placeholder(look, "body", 15, "Title", (M, 522, span(6), 28), "caption", "Title, organisation", autofit=False)
    footer(t, look, pics)


def lay_title_only(t, look, pics):
    title_ph(t, look)
    footer(t, look, pics)


CONTACTS = ["team@chronosleb.com", "+961 71 170 226", "chronosleb.com", "VFWM+H44, Makdisi, Beirut"]


def lay_closing(t, look, pics):
    t.picture(pics["table"], (0, 0, W, H), "The red table", "")
    t.placeholder(look, "title", 0, "Last line", (60, 300, 1164, 190), "cover", "One last line")
    t.picture(pics["wordmark-cream"], (62, 540, 190, 190 / WORDMARK_RATIO), "Chronos wordmark", "Chronos")
    for value, (x, w) in zip(CONTACTS, [(62, 260), (350, 200), (560, 200), (880, 344)]):
        t.text(look, (x, 636, w, 30), [value], "contact", name=value, align="r" if x == 880 else "l")


LAYOUTS = [
    # key, name, layout type, builder
    ("title", "Title", "title", lay_cover),
    ("section", "Section", "secHead", lay_section),
    ("title-and-text", "Title and text", "tx", lay_title_text),
    ("two-columns", "Two columns", None, lay_two_columns),
    ("picture-and-text", "Picture and text", "picTx", lay_picture),
    ("statement", "Statement", None, lay_statement),
    ("three-numbers", "Three numbers", None, lay_numbers),
    ("steps", "Steps", None, lay_steps),
    ("people", "People", None, lay_people),
    ("quote", "Quote", None, lay_quote),
    ("title-only", "Title only", "titleOnly", lay_title_only),
    ("closing", "Closing", None, lay_closing),
]


# --- Theme and master ---------------------------------------------------------------------


def theme_xml(look):
    th = look["theme"]
    slots = "".join(
        f'<a:{k}><a:srgbClr val="{hexv(th[k])}"/></a:{k}>'
        for k in ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6",
                  "hlink", "folHlink"]
    )
    solid = "<a:solidFill><a:schemeClr val=\"phClr\"/></a:solidFill>"
    lines = "".join(
        f'<a:ln w="{w}" cap="flat" cmpd="sng" algn="ctr">{solid}<a:prstDash val="solid"/></a:ln>'
        for w in (9525, 19050, 28575)
    )
    # No gradients, no shadows: every fill style is solid, every effect empty.
    fmt = (
        f'<a:fmtScheme name="Chronos"><a:fillStyleLst>{solid * 3}</a:fillStyleLst>'
        f"<a:lnStyleLst>{lines}</a:lnStyleLst>"
        "<a:effectStyleLst>" + "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3 + "</a:effectStyleLst>"
        f"<a:bgFillStyleLst>{solid * 3}</a:bgFillStyleLst></a:fmtScheme>"
    )
    # New shapes: the surface colour, no outline, text in the text colour.
    # New lines: muted. New text boxes: Figtree in the text colour.
    defaults = (
        "<a:objectDefaults>"
        '<a:spDef><a:spPr><a:solidFill><a:schemeClr val="bg2"/></a:solidFill><a:ln><a:noFill/></a:ln></a:spPr>'
        '<a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle><a:defPPr algn="ctr"><a:defRPr>'
        '<a:solidFill><a:schemeClr val="tx1"/></a:solidFill></a:defRPr></a:defPPr></a:lstStyle>'
        '<a:style><a:lnRef idx="0"><a:schemeClr val="tx2"/></a:lnRef><a:fillRef idx="1"><a:schemeClr val="bg2"/></a:fillRef>'
        '<a:effectRef idx="0"><a:schemeClr val="bg2"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr val="tx1"/></a:fontRef>'
        "</a:style></a:spDef>"
        '<a:lnDef><a:spPr><a:ln w="9525"><a:solidFill><a:schemeClr val="tx2"/></a:solidFill></a:ln></a:spPr>'
        '<a:bodyPr/><a:lstStyle/><a:style><a:lnRef idx="1"><a:schemeClr val="tx2"/></a:lnRef>'
        '<a:fillRef idx="0"><a:schemeClr val="tx2"/></a:fillRef><a:effectRef idx="0"><a:schemeClr val="tx2"/></a:effectRef>'
        '<a:fontRef idx="minor"><a:schemeClr val="tx1"/></a:fontRef></a:style></a:lnDef>'
        '<a:txDef><a:spPr><a:noFill/></a:spPr><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0">'
        '<a:spAutoFit/></a:bodyPr><a:lstStyle><a:defPPr><a:defRPr><a:solidFill><a:schemeClr val="tx1"/></a:solidFill>'
        "</a:defRPr></a:defPPr></a:lstStyle></a:txDef>"
        "</a:objectDefaults>"
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Chronos {look["name"]}">'
        f'<a:themeElements><a:clrScheme name="Chronos {look["name"]}">{slots}</a:clrScheme>'
        f'<a:fontScheme name="Chronos"><a:majorFont><a:latin typeface="{HEAD}"/><a:ea typeface=""/><a:cs typeface=""/>'
        f'</a:majorFont><a:minorFont><a:latin typeface="{TEXT}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
        f"</a:fontScheme>{fmt}</a:themeElements>{defaults}<a:extraClrSchemeLst/></a:theme>"
    ).encode()


def master_xml(look):
    t = Tree()
    t.placeholder(look, "title", 0, "Title", (M, TOP, span(11), 124), "title", "Slide title in sentence case")
    t.placeholder(look, "body", 1, "Text", (M, 260, span(10), 340), "body",
                  ["Text in Figtree", [("lvl", 1), "Second level"], [("lvl", 2), "Third level"]])
    t.placeholder(look, "ftr", 3, "Footer", (col(6), FOOT, 1200 - 48 - col(6), 32), "footer", "chronosleb.com",
                  anchor="ctr", align="r", autofit=False)
    t.placeholder(look, "sldNum", 4, "Slide number", (1160, FOOT, 40, 32), "footer", "", anchor="ctr", align="r",
                  autofit=False)
    title_style = ppr(look, "title")
    body_levels = lst(look, "body")
    # Levels 4-9 repeat level 3.
    lvl3 = re.search(r"<a:lvl3pPr.*?</a:lvl3pPr>", body_levels).group(0)
    for n in range(4, 10):
        body_levels += lvl3.replace("a:lvl3pPr", f"a:lvl{n}pPr").replace(f'marL="{emu(48)}"', f'marL="{emu(24 * n - 24)}"')
    other = ppr(look, "small")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sldMaster {NS}><p:cSld name="Chronos {look["name"]}"><p:bg><p:bgPr><a:solidFill>'
        f'<a:srgbClr val="{hexv(look["bg"])}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>{t.sp_tree()}</p:cSld>'
        f'<p:clrMap {look["clrmap"]} accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" '
        'accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        "<p:sldLayoutIdLst/>"
        f'<p:txStyles><p:titleStyle>{title_style}</p:titleStyle><p:bodyStyle>{body_levels}</p:bodyStyle>'
        f"<p:otherStyle>{other}</p:otherStyle></p:txStyles></p:sldMaster>"
    ).encode()


def layout_xml(look, name, kind, tree):
    type_attr = f' type="{kind}"' if kind else ""
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sldLayout {NS} preserve="1"{type_attr}><p:cSld name="{look["name"]} · {escape(name)}">'
        f"{tree.sp_tree()}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"
    ).encode()


# What the example photos show, for screen readers.
PHOTOS = {
    "drone": "The drone Chronos built, held over a workbench",
    "robot": "The landmine robot on its tracks, on the floor of a workshop",
}


# --- Example slides ---------------------------------------------------------------------------
# One per layout in each look, in the website's own words (src/data/identity.js,
# services.js, programs.js, work.js, people.js and its headlines) or in plain
# instructions. Each says how to use its layout in the speaker notes.

RED_ = "red"

EXAMPLES = {
    "night": {
        "title": dict(
            ph={0: ["Title of the talk"], 1: ["One line that says what this deck is for"], 14: ["Presenter, date"]},
        ),
        "section": dict(
            ph={14: ["1"], 0: ["Programs"],
                15: ["Pre-University Program, Applied Skills Training and Product Development."]},
        ),
        "title-and-text": dict(
            ph={0: ["What we build in the lab"],
                1: ["The lab is a working environment for electronics, design, fabrication and assembly.",
                    [("lvl", 1), "Software"], [("lvl", 1), "Mechanics"], [("lvl", 1), "Electronics"],
                    [("lvl", 1), "3D printing"]]},
        ),
        "two-columns": dict(
            ph={0: ["Two complementary paths"],
                14: ["University Project Incubation"],
                15: ["University students bring their own projects to Chronos. We help develop them beyond their "
                     "original academic requirements, connecting technical work with the realities of production."],
                16: ["Development of New Productive Enterprises"],
                17: ["Chronos identifies productive opportunities and initiates product-development projects. "
                     "Multidisciplinary teams build the required expertise and develop products with the explicit "
                     "goal of establishing new productive companies in Lebanon."]},
        ),
        "picture-and-text": dict(
            ph={0: ["A drone, flight-tested under GPS jamming"],
                1: ["Designed, built and tuned from first principles. GPS, radio link and flight tested."]},
            pic={14: "drone"},
        ),
        "statement": dict(
            ph={0: [["From ", (RED_, "your idea"), " to a product."]]},
        ),
        "three-numbers": dict(
            ph={0: ["Flight software for drones\nthat lose a rotor"],
                14: ["200"], 15: ["Faults detected, of 200"], 16: ["In simulation."],
                17: ["30 ms"], 18: ["Median time to detect a fault"], 19: ["In simulation."],
                20: ["56"], 21: ["Lost rotors recovered, of 56"], 22: ["In simulation."]},
        ),
        "steps": dict(
            ph={0: ["Development of new productive enterprises"],
                14: ["1"], 15: ["Identify opportunity"],
                16: ["Identifying product opportunities. Assessing technical and economic feasibility."],
                17: ["2"], 18: ["Research & develop"],
                19: ["Building multidisciplinary development teams. Research and engineering."],
                20: ["3"], 21: ["Design & prototype"], 22: ["Designing and prototyping products."],
                23: ["4"], 24: ["Assess production"],
                25: ["Studying production processes and costs. Identifying potential markets."]},
        ),
        "people": dict(
            ph={0: ["The people who run the lab"],
                15: ["Razan Hmede"], 16: ["Robotics Engineer"],
                18: ["Rami Kronbi"], 19: ["Robotics & Perception Engineer"],
                21: ["Mohammad Younes"], 22: ["Mechanical Engineer"],
                24: ["Mohammad El Hajj Hassan"], 25: ["Electronics Engineer"]},
        ),
        "quote": dict(
            ph={0: ["Lebanon does not lack talent; it lacks institutions that let expertise compound instead of "
                    "leaving."],
                14: ["Chronos"], 15: ["Lebanese engineering lab and startup incubator"]},
        ),
        "title-only": dict(
            ph={0: ["Four services"]},
            cards=[
                ("Software", "Web and mobile apps, internal tools, data and AI."),
                ("Mechanics", "Machines, jigs and mechanical parts, designed in CAD."),
                ("Electronics", "Circuits, PCBs, firmware, sensors and robots, on seven soldering stations."),
                ("3D printing", "Prototypes, spare parts and enclosures, on three printers."),
            ],
        ),
        "closing": dict(ph={0: ["Time and effort, accumulated."]}),
    },
    "day": {
        "title": dict(
            ph={0: ["Explore your future."],
                1: ["Pre-University Program, grades 11–12"], 14: ["10 sessions"]},
        ),
        "section": dict(
            ph={14: ["2"], 0: ["Services"],
                15: ["Software, mechanics, electronics and 3D printing."]},
        ),
        "title-and-text": dict(
            ph={0: ["One idea per slide"],
                1: ["Text in Figtree, large enough to read from the back of the room: a few short lines.",
                    [("lvl", 1), "Press Tab for a list item"],
                    [("lvl", 1), "Shift and Tab to go back to plain text"],
                    [("lvl", 1), "Long lists belong on two slides"]]},
        ),
        "two-columns": dict(
            ph={0: ["Knowledge into practice"],
                14: ["Pre-University Program"],
                15: ["Grades 11–12. Connect different technical skills in one project you design, build, and "
                     "test."],
                16: ["Applied Skills Training"],
                17: ["University students & recent graduates. Specialized expertise connected to the realities of "
                     "productive work."]},
        ),
        "picture-and-text": dict(
            ph={0: ["From ideas to production"],
                1: ["We develop products and incubate startups: university projects we turn into viable products, "
                    "and our own ideas that become new startups in Lebanon, for local and export markets."]},
            pic={14: "robot"},
        ),
        "statement": dict(
            ph={0: [["This room is full of people who ", (RED_, "stayed"), "."]]},
        ),
        "three-numbers": dict(
            ph={0: ["The lab in numbers"],
                14: ["8"], 15: ["People"], 16: ["Engineers and developers who run the lab."],
                17: ["7"], 18: ["Soldering stations"], 19: ["For circuits, PCBs, sensors and robots."],
                20: ["3"], 21: ["3D printers"], 22: ["For prototypes, spare parts and enclosures."]},
        ),
        "steps": dict(
            ph={0: ["Three or four steps, one line each"],
                14: ["1"], 15: ["Say what happens"], 16: ["One short line for each step, two at most."],
                17: ["2"], 18: ["Keep it to four"], 19: ["For a longer process, split it over two slides."],
                20: ["3"], 21: ["Leave the rest empty"],
                22: ["An empty step doesn’t show when you present or print."]},
        ),
        "people": dict(
            ph={0: ["The people who run the lab"],
                15: ["Hawraa AlHellani"], 16: ["Electrical Systems Engineer"],
                18: ["Raghad Hmede"], 19: ["Software Developer"],
                21: ["Hadi Hosni"], 22: ["Software Developer"],
                24: ["Najib Kheireddine"], 25: ["Electronics Engineer"]},
        ),
        "quote": dict(
            ph={0: ["“A short quote from a student, a client or a partner, in their own words: three lines at "
                    "most.”"],
                14: ["Name Surname"], 15: ["Title, organisation"]},
        ),
        "title-only": dict(
            ph={0: ["Three programs for students"]},
            table=[
                ("Program", "For", "Length"),
                ("Pre-University Program", "Grades 11–12", "10 sessions"),
                ("Applied Skills Training", "University students & recent graduates", "2–3 months per module"),
                ("Product Development", "University teams & Chronos-initiated development teams", "Project development"),
            ],
        ),
        "closing": dict(ph={0: ["From your idea to a product."]}),
    },
}

NOTES = {
    "title": "The cover, on the red table: the deck's title in sentence case, two lines at most; one line under it; "
             "who presents and when at the bottom.",
    "section": "Opens a part of the deck, on plain red: its number, a short title, one line on what the part covers.",
    "title-and-text": "The everyday slide: the title on the left, a few short lines on the right. Tab makes a list "
                      "item, Shift+Tab goes back. One idea per slide.",
    "two-columns": "Two things side by side: a heading and a few lines in each column.",
    "picture-and-text": "A picture on the right half (right-click > Change Picture, or drop one onto the "
                        "placeholder); the title and a few lines on the left.",
    "statement": "One line, big: three lines at most. One word may be red (the fifth accent colour), never italic.",
    "three-numbers": "Three figures with what each counts and where it comes from. Only real figures: no "
                     "estimates dressed up as facts.",
    "steps": "A process in three or four steps. Leave a step empty and it doesn't show when you present or print.",
    "people": "Up to four people: a portrait in the frame (Insert > Picture), the name and one title each. Use all "
              "the portraits or none: the example has none.",
    "quote": "A quote in the speaker's own words, in quotation marks, three lines at most, then who said it.",
    "title-only": "A title and an empty area for a chart, a table or a diagram. Keep to the palette: the surface "
                  "colour for panels, the border colour for rules, Chronos Red for a chart's first series.",
    "closing": "The last slide, on the red table: one last line and the contact details.",
}


def set_text(look, shape, paras):
    """Replace a placeholder's paragraphs, keeping its bodyPr and lstStyle."""
    tx = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}txBody")
    a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for p in tx.findall(f"{a}p"):
        tx.remove(p)
    frag = parse_xml(f"<p:txBody {NS}>{paragraphs(look, paras)}</p:txBody>")
    for p in list(frag):
        tx.append(p)


def footer_placeholders(slide, number):
    """The footer text and slide number placeholders, which new slides from
    python-pptx don't copy from the layout."""
    tree = slide.shapes._spTree
    ids = [int(e.get("id")) for e in tree.iter() if e.tag.endswith("}cNvPr")]
    next_id = max(ids) + 1
    layout_types = {
        ph.placeholder_format.type: ph for ph in slide.slide_layout.placeholders
    }
    out = []
    if PP_PLACEHOLDER.FOOTER in layout_types:
        out.append(
            f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{next_id}" name="Footer"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="ftr" sz="quarter" idx="11"/></p:nvPr></p:nvSpPr><p:spPr/>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="{LANG}" dirty="0"/><a:t>chronosleb.com</a:t>'
            "</a:r></a:p></p:txBody></p:sp>"
        )
        next_id += 1
    if PP_PLACEHOLDER.SLIDE_NUMBER in layout_types:
        out.append(
            f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{next_id}" name="Slide number"/><p:cNvSpPr><a:spLocks noGrp="1"/>'
            '</p:cNvSpPr><p:nvPr><p:ph type="sldNum" sz="quarter" idx="12"/></p:nvPr></p:nvSpPr><p:spPr/>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:fld id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum">'
            f'<a:rPr lang="{LANG}"/><a:t>{number}</a:t></a:fld></a:p></p:txBody></p:sp>'
        )
    for xml in out:
        tree.append(parse_xml(xml))


def add_cards(slide, look, cards):
    """The services as flat panels on the surface colour (Title only, Night)."""
    t = Tree(first_id=100)
    for i, (name, text) in enumerate(cards):
        x = col(3 * i)
        t.text(look, (x, 264, span(3), 328), [("subhead", name), ("small", text)], "small", name=f"Panel {i + 1}",
               fill=look["surface"], insets=(24, 24, 24, 20), gap=8)
    for xml in t.xml:
        slide.shapes._spTree.append(parse_xml(xml.replace("<p:sp>", f"<p:sp {NS}>", 1)))


def add_table(slide, look, rows):
    """The programs as a table: rules between rows, no fills (Title only, Day)."""
    widths = [span(4) + 32, span(4) + 32]
    widths.append(span(12) - sum(widths))
    heights = [40] + [84] * (len(rows) - 1)
    gf = slide.shapes.add_table(len(rows), 3, emu(M), emu(252), emu(sum(widths)), emu(sum(heights)))
    tbl = gf.table
    a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    # No table style: the plain grid, styled cell by cell below.
    style_id = tbl._tbl.find(f"{a}tblPr/{a}tableStyleId")
    if style_id is not None:
        style_id.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    tbl.first_row = False
    tbl.horz_banding = False
    for i, w in enumerate(widths):
        tbl.columns[i].width = emu(w)
    for r, h in enumerate(heights):
        tbl.rows[r].height = emu(h)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            style = "caption" if r == 0 else ("label" if c == 0 else "small")
            cell.text = ""
            tc = cell._tc
            txbody = tc.find(f"{a}txBody")
            for p in txbody.findall(f"{a}p"):
                txbody.remove(p)
            txbody.append(parse_xml(
                f'<a:p {NS}><a:r>{rpr(look, style, tag="a:rPr")}<a:t>{escape(value)}</a:t></a:r></a:p>'
            ))
            tcpr = tc.get_or_add_tcPr()
            for child in list(tcpr):
                tcpr.remove(child)
            tcpr.set("marL", "0")
            tcpr.set("marR", str(emu(16)))
            tcpr.set("marT", "0")
            tcpr.set("marB", "0")
            tcpr.set("anchor", "ctr")
            rule = f'<a:solidFill><a:srgbClr val="{hexv(look["rule"])}"/></a:solidFill>'
            none = "<a:noFill/>"
            borders = (
                f'<a:lnL w="0">{none}</a:lnL><a:lnR w="0">{none}</a:lnR>'
                f'<a:lnT w="{9525 if r == 1 else 0}">{rule if r == 1 else none}</a:lnT>'
                f'<a:lnB w="9525">{rule}</a:lnB>'
            )
            for el in parse_xml(f"<a:tcPr {NS}>{borders}<a:noFill/></a:tcPr>"):
                tcpr.append(el)


# --- Building the file -------------------------------------------------------------------------


def build(tmp):
    pics = make_pictures(tmp)
    prs = Presentation()
    prs.slide_width, prs.slide_height = emu(W), emu(H)
    pres = prs.part._element
    sld_sz = pres.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz")
    sld_sz.attrib.pop("type", None)
    package = prs.part.package

    # Drop what the default template brings that we don't want: its layouts,
    # its thumbnail and its printer settings.
    master1 = prs.part.part_related_by(RT.SLIDE_MASTER)
    for rid, rel in list(master1.rels.items()):
        if rel.reltype == RT.SLIDE_LAYOUT:
            master1.rels.pop(rid)
    for rid, rel in list(prs.part.rels.items()):
        if rel.reltype == RT.PRINTER_SETTINGS:
            prs.part.rels.pop(rid)
    for rid, rel in list(package._rels.items()):
        if rel.reltype == RT.THUMBNAIL:
            package._rels.pop(rid)

    next_id = 2147483648
    layout_parts = {}
    n_layout = 0
    for n, (key, look) in enumerate(LOOKS.items()):
        look["key"] = key
        if n == 0:
            master = master1
            master._element = parse_xml(master_xml(look))
            theme = master.part_related_by(RT.THEME)
            theme._blob = theme_xml(look)
            ids = pres.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldMasterIdLst")
            ids[0].set("id", str(next_id))
        else:
            master = SlideMasterPart(PackURI(f"/ppt/slideMasters/slideMaster{n + 1}.xml"), CT.PML_SLIDE_MASTER,
                                     package, parse_xml(master_xml(look)))
            theme = Part(PackURI(f"/ppt/theme/theme{n + 1}.xml"), CT.OFC_THEME, package, theme_xml(look))
            master.relate_to(theme, RT.THEME)
            rid = prs.part.relate_to(master, RT.SLIDE_MASTER)
            ids.append(parse_xml(
                f'<p:sldMasterId {NS} id="{next_id}" r:id="{rid}"/>'
            ))
        next_id += 1
        id_list = master._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldLayoutIdLst")
        for lkey, name, kind, builder in LAYOUTS:
            n_layout += 1
            part = SlideLayoutPart(PackURI(f"/ppt/slideLayouts/slideLayout{n_layout}.xml"), CT.PML_SLIDE_LAYOUT,
                                   package, parse_xml(f"<p:sldLayout {NS}/>"))
            # Related to the master first, so the package finds its pictures
            # (and names new ones) from the start.
            layout_rid = master.relate_to(part, RT.SLIDE_LAYOUT)
            part.relate_to(master, RT.SLIDE_MASTER)
            rids = {k: part.get_or_add_image_part(str(p))[1] for k, p in pics.items()
                    if k.startswith(("wordmark", "table"))}
            tree = Tree()
            builder(tree, look, rids)
            part._element = parse_xml(layout_xml(look, name, kind, tree))
            # Drop the pictures this layout doesn't show.
            for k, rid in rids.items():
                if f'r:embed="{rid}"' not in tree.sp_tree():
                    part.rels.pop(rid)
            id_list.append(parse_xml(f'<p:sldLayoutId {NS} id="{next_id}" r:id="{layout_rid}"/>'))
            next_id += 1
            layout_parts[(key, lkey)] = part

    # The example slides: every Night layout, then every Day one.
    order = []
    for key, look in LOOKS.items():
        for lkey, name, kind, builder in LAYOUTS:
            slide = prs.slides.add_slide(layout_parts[(key, lkey)].slide_layout)
            names = {ph.placeholder_format.idx: ph.name for ph in slide.slide_layout.placeholders}
            for ph in slide.placeholders:
                ph.name = names[ph.placeholder_format.idx]
            example = EXAMPLES[key][lkey]
            for idx, paras in example.get("ph", {}).items():
                set_text(look, slide.placeholders[idx], paras)
            for idx, pic in example.get("pic", {}).items():
                photo = slide.placeholders[idx].insert_picture(str(pics[pic]))
                photo._element.nvPicPr.cNvPr.set("descr", PHOTOS[pic])
            # Leave out the placeholders an example doesn't fill (an empty
            # step, an unused label), as a person would.
            filled = set(example.get("ph", {})) | set(example.get("pic", {}))
            for ph in list(slide.placeholders):
                if ph.placeholder_format.idx not in filled and ph.placeholder_format.idx not in (11, 12):
                    ph._element.getparent().remove(ph._element)
            if "cards" in example:
                add_cards(slide, look, example["cards"])
            if "table" in example:
                add_table(slide, look, example["table"])
            footer_placeholders(slide, len(prs.slides))
            slide.notes_slide.notes_text_frame.text = f"Layout: {look['name']} · {name}. {NOTES[lkey]}"
            order.append((key, lkey))

    # Sections in PowerPoint's slide sorter: Night, then Day.
    sld_ids = [s.slide_id for s in prs.slides]
    half = len(LAYOUTS)
    sections = "".join(
        f'<p14:section name="{LOOKS[k]["name"]}" id="{{{guid}}}"><p14:sldIdLst>'
        + "".join(f'<p14:sldId id="{i}"/>' for i in sld_ids[n * half:(n + 1) * half])
        + "</p14:sldIdLst></p14:section>"
        for n, (k, guid) in enumerate(zip(LOOKS, ["5C3A1D0E-6E1B-4C1E-9B8A-2F6E0C7D1A01",
                                                  "5C3A1D0E-6E1B-4C1E-9B8A-2F6E0C7D1A02"]))
    )
    pres.append(parse_xml(
        f'<p:extLst {NS}><p:ext uri="{{521415D9-36F7-43E2-AB2F-B90AF26B5E84}}">'
        f'<p14:sectionLst xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main">{sections}'
        "</p14:sectionLst></p:ext></p:extLst>"
    ))

    props = prs.core_properties
    props.title = "Chronos slides"
    props.subject = "The Chronos slide template: Night and Day layouts"
    props.author = "Chronos"
    props.last_modified_by = "Chronos"
    props.keywords = "Chronos; template; slides"
    props.revision = 1
    props.created = props.modified = datetime.datetime(2027, 1, 1)
    props.comments = "Built by scripts/build_slides.py in chronosleb/brand. Don't edit the layouts by hand: rebuild."
    OUT.mkdir(parents=True, exist_ok=True)
    prs.save(PPTX)
    return order


def check_colours():
    """Every colour on the slides, layouts, masters and their two themes is
    from colours/colours.json. (The notes pages keep python-pptx's defaults.)"""
    allowed = {v.lstrip("#").upper() for v in C.values()}
    used = set()
    with zipfile.ZipFile(PPTX) as z:
        for name in z.namelist():
            xml = z.read(name).decode(errors="replace")
            if re.match(r"ppt/(slides|slideLayouts|slideMasters)/[^/]+\.xml$", name) or (
                name.startswith("ppt/theme/") and 'name="Chronos' in xml
            ):
                used |= set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', xml))
    stray = {u.upper() for u in used} - allowed
    if stray:
        sys.exit(f"Colours not in the palette in {PPTX.name}: {sorted(stray)}")
    # The HTML deck, written by hand, keeps to the palette too.
    deck = OUT / "chronos-deck.html"
    if deck.exists():
        used = {h.upper() for h in re.findall(r"#([0-9A-Fa-f]{6})\b", deck.read_text())}
        stray = used - allowed
        if stray:
            sys.exit(f"Colours not in the palette in {deck.name}: {sorted(stray)}")


def previews(order, tmp):
    """Render through LibreOffice: one PNG per layout and a contact sheet."""
    pdf_dir = tmp / "pdf"
    pdf_dir.mkdir()
    profile = tmp / "lo-profile"
    subprocess.run(
        ["soffice", f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
         "--outdir", str(pdf_dir), str(PPTX)],
        check=True, capture_output=True, timeout=300,
    )
    pdf = pdf_dir / "chronos-slides.pdf"
    subprocess.run(["pdftoppm", "-r", "75", "-png", str(pdf), str(tmp / "page")], check=True, timeout=300)
    pages = sorted(tmp.glob("page-*.png"))
    if len(pages) != len(order):
        sys.exit(f"Expected {len(order)} pages, LibreOffice made {len(pages)}")
    if PREVIEW.exists():
        shutil.rmtree(PREVIEW)
    PREVIEW.mkdir()
    images = []
    for n, (page, (key, lkey)) in enumerate(zip(pages, order)):
        number = n % len(LAYOUTS) + 1
        im = Image.open(page).convert("RGB")
        images.append(im)
        im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
            PREVIEW / f"{key}-{number:02d}-{lkey}.png", optimize=True)
    # The contact sheet: Night on the left, Day on the right, a layout a row.
    tw, gap = 480, 16
    th = round(tw * 9 / 16)
    rows = len(LAYOUTS)
    sheet = Image.new("RGB", (2 * tw + 3 * gap, rows * (th + gap) + gap), "#" + hexv(C["day-border"]))
    for n, im in enumerate(images):
        c, r = divmod(n, rows)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (gap + c * (tw + gap), gap + r * (th + gap)))
    sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
        PREVIEW / "contact-sheet.png", optimize=True)
    shutil.copy(pdf, tmp / "last.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--previews", action="store_true", help="also render templates/slides/preview/")
    parser.add_argument("--keep-pdf", metavar="PATH", help="with --previews, keep LibreOffice's PDF here")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        order = build(tmp)
        check_colours()
        print(f"Built {PPTX.relative_to(ROOT)}: {len(LOOKS)} masters, {len(LOOKS) * len(LAYOUTS)} layouts, "
              f"{len(order)} example slides.")
        if args.previews:
            previews(order, tmp)
            if args.keep_pdf:
                shutil.copy(tmp / "last.pdf", args.keep_pdf)
            print(f"Rendered {PREVIEW.relative_to(ROOT)}/.")


if __name__ == "__main__":
    main()
