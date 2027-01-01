"""Build the brand guide, Chronos-brand-guide.pdf (15 A4 pages).

    python3 scripts/build_guide.py               # the PDF
    python3 scripts/build_guide.py --html PATH   # only its page, to look at in a browser

Every colour, logo, font and template picture in it is this kit's own, so run
it after scripts/build.py, build_slides.py and build_documents.py when any of
them changes.

Sources (edit these): the pages below and scripts/guide-template.html (their
styles). Generated (don't edit by hand): Chronos-brand-guide.pdf.

Needs: Python 3 with Pillow, fontTools and brotli, pdftoppm (poppler-utils),
and google-chrome or chromium.

On a shared machine, set CHRONOS_RENDER_PREFIX to a command that wraps Chrome,
as for scripts/build_documents.py.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from build import picture  # a part of the red table

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Chronos-brand-guide.pdf"
C = {k: v["hex"] for k, v in json.loads((ROOT / "colours" / "colours.json").read_text())["colours"].items()}


def path_of(svg):
    text = (ROOT / "logo" / "svg" / svg).read_text()
    return re.search(r' d="([^"]+)"', text).group(1)


WORDMARK = path_of("chronos-wordmark-red.svg")
MARK = path_of("chronos-mark-red.svg")
WM_VB = "0 0 1919 511.75"
MK_VB = "0 0 497 511.75"


def wm(cls="", extra=""):
    return f'<svg class="logo wm {cls}" viewBox="{WM_VB}" {extra} aria-label="Chronos"><use href="#wm"/></svg>'


def mk(cls="", extra=""):
    return f'<svg class="logo mk {cls}" viewBox="{MK_VB}" {extra} aria-label="Chronos gear"><use href="#mk"/></svg>'


# Contrast (WCAG 2)
def lum(hexc):
    h = hexc.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def rgb(hexc):
    h = hexc.lstrip("#")
    return " ".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


RED, DEEP, NIGHT, SLATE = C["red"], C["day-red-text"], C["night-background"], C["night-surface-2"]
BLUE, FOG, CREAM, DAY = C["day-accent"], C["day-border"], C["cream"], C["day-background"]
WHITE = C["day-surface"]
# The red table's two inks, dark to light: nine flat tones each, with a fine
# spray between two tones. The print uses these and nothing else.
INK_SLATE = "#0b161d #11202a #1a2e3a #243b49 #38515f #5d727c #939f9f #c9ccc4 #f6f1e6".split()
INK_RED = "#1c0b0e #390f13 #5b1518 #7d1d1f #9c2b2a #b8322f #d25143 #ea9a80 #f6f1e6".split()

PAGES = []


def page(body, cls="white"):
    PAGES.append((body, cls))


def cols(items):
    """Flat columns from the top of the page to the bottom: (ground, ink, art, name, note)."""
    return '<div class="cols">' + "".join(
        f'<figure style="background:{ground};color:{ink}"><div class="art">{art}</div>'
        f"<figcaption><b>{name}</b>{note}</figcaption></figure>"
        for ground, ink, art, name, note in items
    ) + "</div>"


# 1 Cover
page(f"""
<img class="full" src="{{{{COVER}}}}" alt="">
<h1>Brand guide</h1>
<p class="sub">The logo, the colours and the type</p>
{wm("cream foot-wm")}
<p class="date">January 2027</p>
""", "table")

# 2 The short version
page("""
<h2>The short version</h2>
<dl class="short">
  <div><dt>Name</dt><dd><b>Chronos</b>, always written like that. Only the logo sets it in capitals. Not Chronos Lab.</dd></div>
  <div><dt>What we are</dt><dd>Lebanese engineering lab and startup incubator.</dd></div>
  <div><dt>Logo</dt><dd>Red on light grounds, white on dark and red ones, cream on the red table.</dd></div>
  <div><dt>Colours</dt><dd>Red, Night and Day, in large flat areas with square corners.</dd></div>
  <div><dt>Type</dt><dd>Bricolage Grotesque for titles, Figtree for everything else. No italics.</dd></div>
  <div><dt>Picture</dt><dd>The red table. The words lie on the red.</dd></div>
  <div><dt>Words</dt><dd>Plain and short, in sentence case. Say what is true today, and nothing you cannot show.</dd></div>
</dl>
""")

# 3 The logo
page("<h2>The logo</h2>" + cols([
    (DAY, NIGHT, wm("red"), "Red on Day", "The usual one: documents, light pages"),
    (NIGHT, WHITE, wm("white"), "White on Night", "And on every dark ground or photo"),
    (DEEP, WHITE, wm("white"), "White on red", "Plain red: slides, merch"),
    (INK_RED[5], CREAM, wm("cream"), "Cream on the table", "Banners, covers, cards"),
    (WHITE, NIGHT, wm("black"), "Black on white", "One-colour print, stamps"),
]), "white logos")

# 4 The gear
page(cols([
    (NIGHT, WHITE, mk("red"), "Profile pictures", "The one place for the red gear on Night"),
    (RED, WHITE, mk("white"), "Stickers, merch", "White on Chronos Red"),
    (C["day-surface-2"], NIGHT, mk("red"), "Browser tabs", "Red on a light tile"),
]) + f'<h2 style="color:{WHITE}">The gear</h2>'
  f'<p class="lead" style="color:{WHITE}">Where the full name does not fit.</p>', "bleed gears")

# 5 Space and size
TOOTH = (
    f'<svg viewBox="0 0 720 511.75" aria-label="x is one gear tooth"><use href="#mk" fill="{RED}"/>'
    f'<g stroke="{NIGHT}" stroke-width="6" fill="none"><path d="M470 425.75H640M300 511.25H640M625 425.75V511.25"/></g></svg>'
)
page(f"""
<h2>Give it room</h2>
<div class="room">
  <figure>
    <div class="clear">{wm("red")}<i class="t">x</i><i class="r">x</i><i class="b">x</i><i class="l">x</i></div>
    <figcaption><b>Free space</b>At least x on every side: no text, no edge, no other logo.</figcaption>
  </figure>
  <div class="sizes">
    <figure><div class="art tooth">{TOOTH}<i>x</i></div><figcaption><b>x is one tooth of the gear</b>About a sixth of the logo&rsquo;s height.</figcaption></figure>
    <figure><div class="art">{wm("red", 'style="width:25mm"')}</div><figcaption><b>Smallest wordmark</b>25 mm in print, 120 px on a screen.</figcaption></figure>
    <figure><div class="art">{mk("red", 'style="width:4.23mm"')}</div><figcaption><b>Smallest gear</b>16 px, a browser tab.</figcaption></figure>
  </div>
</div>
""", "day")

# 6 Misuse
donts = [
    (wm("red", 'style="transform:scaleX(1.3)"'), "Stretched"),
    (wm("red", 'style="transform:rotate(-12deg)"'), "Tilted"),
    (wm("", f'style="fill:{C["night-secondary"]}"'), "In another colour"),
    (wm("outline"), "As an outline"),
    (wm("red shadow"), "With a shadow or glow"),
    ('<span class="fake">CHRONOS</span>', "Typed in a font"),
    (f'<div class="on-night">{wm("red")}</div>', "Red on Night"),
    (f'<div class="crowd">{wm("red")}<span>Engineering lab</span></div>', "With something too close"),
]
page('<h2>Never like this</h2><div class="donts">' + "".join(
    f'<figure><div class="art">{art}</div><figcaption>{cap}</figcaption></figure>' for art, cap in donts) + "</div>")

# 7 Colours
blocks = [
    ("Chronos Red", RED, 19, WHITE, "Logo, buttons"), ("Deep red", DEEP, 17, WHITE, "Red grounds, a red word"),
    ("Night", NIGHT, 19, WHITE, "Dark grounds, titles"), ("Slate", SLATE, 13, WHITE, "The picture, text"),
    ("Blue", BLUE, 9, WHITE, "Now and then"), ("Fog", FOG, 8, NIGHT, "Rules"),
    ("Cream", CREAM, 8, NIGHT, "Words on the table"), ("Day", DAY, 8, NIGHT, "Light grounds"),
]
page('<h2>Colours</h2><div class="blocks">' + "".join(
    f'<figure style="background:{hexc};color:{ink};flex-grow:{width}"><b>{name}</b><span>{use}</span>'
    f'<figcaption>{hexc}<br>{rgb(hexc)}</figcaption></figure>' for name, hexc, width, ink, use in blocks) + "</div>")

# 8 Words on colour
pairs = [
    ("Cream on the red table", CREAM, INK_RED[5]), ("White on deep red", WHITE, DEEP),
    ("White on Chronos Red", WHITE, RED), ("White on Night", WHITE, NIGHT),
    ("White on Blue", WHITE, BLUE), ("Night on Day", NIGHT, DAY),
    ("Deep red on Day, for one word", DEEP, DAY), ("Light red on Night, for one word", C["night-red-text"], NIGHT),
]
page('<h2>Words on colour</h2><div class="pairs">' + "".join(
    f'<p style="background:{ground};color:{ink}"><b>{name}</b><span>{ratio(ink, ground):.1f} : 1</span></p>'
    for name, ink, ground in pairs) + "</div>")

# 9 Every colour
ROWS = [
    ("Page", "background"), ("Panels", "surface"), ("Raised", "surface-2"), ("Rules", "border"), ("Text", "text"),
    ("Small text", "muted"), ("Red words", "red-text"), ("Red grounds", "red-deep"), ("Poster blue", "secondary"),
    ("Accent", "accent"), ("Success", "success"), ("Warning", "warning"), ("Information", "info"),
]


DAY_ROWS = {"red-text": "Red words, red grounds", "red-deep": "Red under the pointer"}


def palette(look, name):
    rows = "".join(
        f'<tr><td><i style="background:{C[f"{look}-{key}"]}"></i></td><th>{DAY_ROWS.get(key, use) if look == "day" else use}</th>'
        f'<td>{C[f"{look}-{key}"]}</td><td>{rgb(C[f"{look}-{key}"])}</td></tr>' for use, key in ROWS)
    return f'<section class="{look}"><h2>{name}</h2><table>{rows}</table></section>'


page(f"""<div class="two">{palette("night", "On dark")}{palette("day", "On light")}</div>""", "bleed")

# 10 Type
page("""
<div class="aa"><span class="display">Aa</span><div><h2>Bricolage<br>Grotesque</h2><p>Titles. Extra bold, never italic.</p></div></div>
<hr>
<div class="aa fig"><span>Aa</span><div><h3>Figtree</h3><p>Text, and everything small.</p></div></div>
""", "red type")

# 11 Setting type
page("""
<div class="setting">
  <div>
    <h2>Time and effort, <b>accumulated</b>.</h2>
    <p class="lead">A title is short, in sentence case and set tight. One word in it may be red, in the same letters.</p>
    <p>Text is Figtree, medium, in short paragraphs. Write small lines the same way: no capitals, no wide spacing, nothing in a pill.</p>
    <p class="go">Talk to us</p>
  </div>
  <table>
    <tr><th>Title</th><td>Bricolage Grotesque 800<br>Line height 0.93, spacing &minus;3.3%<br>43 to 100 px on a screen</td></tr>
    <tr><th>Small title</th><td>Bricolage Grotesque 800<br>Line height 1.1, spacing &minus;2%<br>22 to 34 px</td></tr>
    <tr><th>First lines</th><td>Figtree 600<br>18 to 24 px</td></tr>
    <tr><th>Text</th><td>Figtree 500<br>17 px, line height 1.5</td></tr>
    <tr><th>Button</th><td>Figtree 800, white on Chronos Red<br>Square, 50 px high</td></tr>
  </table>
</div>
""", "day")

# 12 The picture
page("""
<img class="full" src="{{PICTURE}}" alt="">
<h2>The red table</h2>
<div class="rules">
  <p><b>Words lie on the red.</b> Never on a person, a hand or a paper.</p>
  <p><b>In cream.</b> Small words sit low, where the red is deep.</p>
  <p><b>Two inks, nine tones each.</b> Nothing over it: no filter, no shadow, no fade.</p>
</div>
<div class="inks">""" + "".join(f'<i style="background:{t}"></i>' for t in INK_SLATE + INK_RED) + """</div>
""", "table picture")

# 13 Online
page("""
<h2>Online</h2>
<div class="uses online">
  <img src="{{ROOT}}/templates/linkedin-page-cover-1584x268.png" alt="">
  <img src="{{ROOT}}/templates/link-preview-1200x630.png" alt="">
  <img src="{{ROOT}}/templates/social-post-1080x1080.png" alt="">
</div>
""", "slate")

# 14 On paper and on a screen
page("""
<h2>Slides and paper</h2>
<div class="uses paper">
  <img src="{{ROOT}}/templates/slides/preview/night-01-title.png" alt="">
  <img src="{{ROOT}}/templates/slides/preview/day-04-two-columns.png" alt="">
  <img src="{{ROOT}}/templates/slides/preview/night-08-steps.png" alt="">
  <img src="{{DOC:one-pager.pdf:1}}" alt="">
  <img src="{{DOC:certificate-sample.pdf:1}}" alt="">
  <img src="{{DOC:business-card-sample.pdf:1}}" alt="">
  <img src="{{DOC:business-card-sample.pdf:2}}" alt="">
</div>
""", "fog")

# 15 Files
page("""
<h2>Everything is in the kit</h2>
<p class="lead">github.com/chronosleb/brand</p>
<dl class="short">
  <div><dt>logo/</dt><dd>The wordmark and the gear in red, white, black and cream; profile pictures and icons.</dd></div>
  <div><dt>colours/</dt><dd>Every colour with its use, as JSON and as CSS variables.</dd></div>
  <div><dt>fonts/</dt><dd>The website&rsquo;s font files. For your computer: fonts.google.com, Bricolage Grotesque and Figtree.</dd></div>
  <div><dt>templates/</dt><dd>The red table, banners, posts, link previews, email signatures, slides and documents.</dd></div>
  <div><dt>Print</dt><dd>The colours are RGB. There are no CMYK or Pantone values yet: ask the print shop for a proof of the red.</dd></div>
</dl>
<p class="reach">team@chronosleb.com</p>
""", "night")


# Static copies of the kit's variable fonts, so Chrome embeds them as TrueType.
FONTS = [
    # (file, {axis: value}, family, style, name)
    ("bricolage-grotesque-latin.woff2", {"opsz": 72, "wght": 800}, "Bricolage Grotesque", "ExtraBold",
     "BricolageGrotesque-ExtraBold"),
    ("bricolage-grotesque-latin.woff2", {"opsz": 18, "wght": 800}, "Bricolage Grotesque Small", "ExtraBold",
     "BricolageGrotesque18pt-ExtraBold"),
    ("figtree-latin.woff2", {"wght": 500}, "Figtree", "Medium", "Figtree-Medium"),
    ("figtree-latin.woff2", {"wght": 600}, "Figtree", "SemiBold", "Figtree-SemiBold"),
    ("figtree-latin.woff2", {"wght": 700}, "Figtree", "Bold", "Figtree-Bold"),
    ("figtree-latin.woff2", {"wght": 800}, "Figtree", "ExtraBold", "Figtree-ExtraBold"),
]


def static_fonts(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for file, axes, family, style, ps_name in FONTS:
        font = instantiateVariableFont(TTFont(ROOT / "fonts" / file), axes)
        name = font["name"]
        for rec in list(name.names):
            if rec.nameID in (16, 17, 25) or rec.nameID >= 256:
                name.removeNames(nameID=rec.nameID)
        for name_id, value in ((1, family), (2, style), (4, f"{family} {style}"), (6, ps_name)):
            name.setName(value, name_id, 3, 1, 0x409)
        font.flavor = None
        font.save(folder / f"{ps_name}.ttf")


def assemble(folder):
    """The guide as one HTML page; its pictures go in the folder."""
    html = (ROOT / "scripts" / "guide-template.html").read_text()
    html = html.replace("{{WORDMARK}}", WORDMARK).replace("{{MARK}}", MARK)
    html = html.replace("{{PAGES}}", "\n".join(f'<section class="page {cls}">{body}</section>' for body, cls in PAGES))
    # The two full pages of the red table: where it sits, in pixels of a 1188 x 840 page.
    for name, place in (("COVER", (0.99, 628, 262)), ("PICTURE", (0.99, 800, 262))):
        out = folder / f"{name.lower()}.jpg"
        picture(1188, 840, place, scale=1.7).save(out, "JPEG", quality=82, subsampling=0, optimize=True)
        html = html.replace("{{" + name + "}}", out.as_uri())
    # Pages of the documents.
    for mark, pdf, number in set(re.findall(r"(\{\{DOC:([^:}]+):(\d+)\}\})", html)):
        out = folder / f"{Path(pdf).stem}-{number}"
        subprocess.run(["pdftoppm", "-png", "-r", "130", "-f", number, "-l", number, "-singlefile",
                        str(ROOT / "templates" / "documents" / pdf), str(out)], check=True)
        html = html.replace(mark, out.with_suffix(".png").as_uri())
    html = html.replace("{{ROOT}}", ROOT.as_uri())
    for key, value in C.items():
        html = html.replace("{{" + key + "}}", value)
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--html", metavar="PATH", help="write only the guide's HTML page (and its fonts) here")
    args = parser.parse_args()
    if args.html:
        page = Path(args.html).resolve()
        static_fonts(page.parent / "fonts-static")
        page.write_text(assemble(page.parent))
        return
    chrome = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
                   if shutil.which(c)), None)
    if not chrome:
        sys.exit("needs Google Chrome or Chromium")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        static_fonts(tmp / "fonts-static")
        (tmp / "guide.html").write_text(assemble(tmp))
        prefix = shlex.split(os.environ.get("CHRONOS_RENDER_PREFIX", ""))
        subprocess.run(prefix + [
            chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
            f"--user-data-dir={tmp / 'chrome'}", f"--print-to-pdf={OUT}", (tmp / "guide.html").as_uri(),
        ], check=True, capture_output=True)
    print(f"wrote {OUT.relative_to(ROOT)}, {len(PAGES)} pages")


if __name__ == "__main__":
    main()
