"""Build the brand guide, Chronos-brand-guide.pdf (13 A4 pages).

    python3 scripts/build_guide.py               # the PDF
    python3 scripts/build_guide.py --html PATH   # only its page, to look at in a browser

Every colour, logo, font and template picture in it is this kit's own, so run
it after scripts/build.py when any of them changes.

Sources (edit these): the pages below and scripts/guide-template.html (their
styles). Generated (don't edit by hand): Chronos-brand-guide.pdf.

Needs: Python 3 with fontTools and brotli, and google-chrome or chromium.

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


def grade(r):
    if r >= 4.5:
        return "Text"
    if r >= 3:
        return "Large text, icons"
    return "Grounds only"


# name, key, use, contrast: "bg" (against the page), "white" (white text on it) or None
ROWS = [
    ("Background", "background", "The page", None),
    ("Surface", "surface", {"night": "Cards and panels; red text sits here", "day": "Cards and panels"}, None),
    ("Surface 2", "surface-2", "Raised elements, toned sections", None),
    ("Border", "border", "Borders and rules", None),
    ("Text", "text", "Text", "bg"),
    ("Muted", "muted", "Secondary text and labels", "bg"),
    ("Red text", "red-text", {"night": "Red words and links", "day": "Red words, links and the headline box"}, "bg"),
    ("Red deep", "red-deep", {"night": "Red grounds: the headline box", "day": "A red ground under the pointer"}, "white"),
    ("Secondary", "secondary", "The poster blue", "bg"),
    ("Accent", "accent", "Accent", "bg"),
    ("Success", "success", "Messages", "bg"),
    ("Warning", "warning", "Messages", "bg"),
    ("Info", "info", "Messages", "bg"),
]


def palette_rows(look):
    bg = C[f"{look}-background"]
    out = []
    for name, key, use, against in ROWS:
        hexc = C[f"{look}-{key}"]
        if isinstance(use, dict):
            use = use[look]
        if against == "bg":
            r = ratio(hexc, bg)
            con = f"<b>{r:.1f}:1</b> on Background<small>{grade(r)}</small>"
        elif against == "white":
            r = ratio("#ffffff", hexc)
            con = f"<b>{r:.1f}:1</b> white on it<small>{grade(r)}</small>"
        else:
            con = ""
        out.append(
            f'<tr><td><i class="chip" data-hex="{hexc}"></i></td><th>{name}</th>'
            f'<td class="mono">{hexc.upper()}</td><td class="mono">{rgb(hexc)}</td>'
            f"<td>{use}</td><td class=\"con\">{con}</td></tr>"
        )
    return "\n".join(out)


def core_swatch(name, hexc, note, cls=""):
    return (
        f'<div class="sw {cls}" data-hex="{hexc}"><span class="sw-name">{name}</span>'
        f'<span class="sw-val"><b>{hexc.upper()}</b>RGB {rgb(hexc)}</span>'
        f'<span class="sw-note">{note}</span></div>'
    )


RED = C["red"]
white_on_red = ratio("#ffffff", RED)
white_on_deep = ratio("#ffffff", C["day-red-text"])
red_on_night = ratio(RED, C["night-background"])

PAGES = []


def page(body, cls="day", label=None, n=True):
    PAGES.append((body, cls, label, n))


# 1 Cover
page(f"""
<div class="cover">
  {wm("white cover-wm")}
  {mk("cover-gear")}
  <div class="cover-copy">
    <p class="label"><i></i>Lebanese engineering lab and startup incubator</p>
    <h1 class="boxed">Brand guide</h1>
    <p class="cover-sub">The logo, colours and type, for anyone designing for Chronos.</p>
  </div>
  <div class="cover-foot"><span>chronosleb.com</span><span>December 2026</span></div>
</div>
""", cls="night cover-page", n=False)

# 2 The essentials
page(f"""
<h2 class="display">The short <em>version</em>.</h2>
<div class="ess">
  <section><h3>Who we are</h3>
    <p>Chronos is a Lebanese engineering lab that incubates projects, startups and initiatives, accumulating time and effort into a productive society.</p></section>
  <section><h3>The name</h3>
    <p>Always <b>Chronos</b> in text, never CHRONOS or Chronos Lab. Only the logo sets it in capitals.</p></section>
  <section><h3>The logo</h3>
    <div class="ess-logo">{wm("red")}</div>
    <p>Red on light grounds, white on dark ones, white or black on photos. Never redrawn.</p></section>
  <section><h3>The colours</h3>
    <div class="ess-chips"><i data-hex="{C['night-background']}"></i><i data-hex="{C['day-background']}"></i><i data-hex="{RED}"></i><i data-hex="{C['night-red-deep']}"></i><i data-hex="{C['steel']}"></i><i data-hex="{C['night-secondary']}"></i></div>
    <p>Two looks, Night and Day, with Chronos Red as the one loud colour.</p></section>
  <section><h3>The type</h3>
    <p class="ess-type"><span class="f-display">Bricolage</span> <span class="f-text">Figtree</span> <span class="f-serif">Newsreader</span></p>
    <p>Bricolage Grotesque for headlines, Figtree for text, Newsreader italic for one word.</p></section>
  <section><h3>The words</h3>
    <p>Plain, present tense, sentence case. Say what's true today; no hype, no stock claims.</p></section>
</div>
""", label="Before you start")

# 3 The logo
page(f"""
<h2 class="display">One wordmark, one <em>gear</em>.</h2>
<div class="logo-hero">
  <figure class="card big">{wm("red")}
    <figcaption><b>The wordmark</b> CHRONOS, with the gear as its O. The main logo: documents, slides, the website, anything with room for the name.<span class="file">logo/svg/chronos-wordmark-red.svg</span></figcaption></figure>
  <figure class="card small">{mk("red")}
    <figcaption><b>The gear</b> Where the full name doesn't fit: icons, profile pictures, stamps, merch.<span class="file">logo/svg/chronos-mark-red.svg</span></figcaption></figure>
</div>
""", label="The logo")

# 4 Versions
tiles = [
    ("t-day", "red", "Red on Day", "The default, on light grounds"),
    ("t-night", "white", "White on Night", f"Dark grounds, where the red logo reaches only {red_on_night:.1f}:1"),
    ("t-red", "white", "White on Chronos Red", "Red grounds, merch, stickers"),
    ("t-white", "black", "Black on white", "One-colour printing, stamps, engraving"),
]
tiles_html = "".join(
    f'<figure class="vt {t}"><div class="vt-art">{wm(col)}{mk(col)}</div>'
    f"<figcaption><b>{a}</b>{b}</figcaption></figure>" for t, col, a, b in tiles
)
page(f"""
<h2 class="display">Red on light, white on <em>dark</em>.</h2>
<div class="versions">{tiles_html}</div>
<p class="note">On photos, use the white logo where the picture is dark and the black one where it's light. Each version has an SVG and PNGs at several sizes in the kit.</p>
""", label="Logo versions")

# 5 Space and size
TOOTH = (
    '<svg viewBox="0 0 720 511.75" aria-label="x is one gear tooth">'
    '<use href="#mk" fill="{red}"/>'
    '<g stroke="{acc}" stroke-width="7" fill="none">'
    '<path d="M300 425.75H640M300 511.25H640" stroke-dasharray="14 10"/>'
    '<path d="M625 425.75V511.25M610 425.75H640M610 511.25H640"/></g>'
    '</svg>'
).format(red=RED, acc=C["day-red-text"])
page(f"""
<h2 class="display">Give it <em>room</em>.</h2>
<div class="space">
  <figure class="clear">
    <div class="clear-box">
      <div class="clear-zone"></div>
      {wm("red")}
      <span class="x x-t">x</span><span class="x x-r">x</span><span class="x x-b">x</span><span class="x x-l">x</span>
    </div>
    <figcaption><b>Clear space</b> Keep at least <span class="xv">x</span> free on every side: no text, edges or other logos inside it.</figcaption>
  </figure>
  <div class="mins">
    <figure class="tooth"><div class="min-art">{TOOTH}<span class="xv tooth-x">x</span></div>
      <figcaption><b>What <span class="xv">x</span> is</b> The height of one gear tooth, about a sixth of the logo&rsquo;s height. It scales with the logo.</figcaption></figure>
    <figure><div class="min-art">{wm("red", 'style="width:25mm"')}</div>
      <figcaption><b>Smallest wordmark</b> 25 mm wide in print, 120 px on screen. Shown here at 25 mm.</figcaption></figure>
    <figure><div class="min-art">{mk("red", 'style="height:4.23mm"')}</div>
      <figcaption><b>Smallest gear</b> 16 px on screen, a browser tab&rsquo;s icon.</figcaption></figure>
  </div>
</div>
""", label="Space and size")

# 6 Misuse
donts = [
    (wm("red", 'style="width:36mm;transform:scaleX(1.3)"'), "Stretch or squash it"),
    (wm("red", 'style="transform:rotate(-12deg)"'), "Rotate or tilt it"),
    (wm("red", f'style="fill:{C["night-secondary"]}"'), "Recolour it"),
    (wm("outline"), "Outline it"),
    (wm("red shadow"), "Add shadows, glows or gradients"),
    ('<span class="fake">CHRONOS</span>', "Retype it in another font"),
    (f'<div class="on-night">{wm("red")}</div>', "Put the red logo on Night"),
    (f'<div class="crowd">{wm("red")}<span>Engineering lab</span></div>', "Crowd it inside its clear space"),
]
donts_html = "".join(
    f'<figure class="dont"><div class="dont-art">{art}</div><figcaption><i></i>{cap}</figcaption></figure>'
    for art, cap in donts
)
page(f"""
<h2 class="display">Leave it as it <em>is</em>.</h2>
<div class="donts">{donts_html}</div>
""", label="Misuse")

# 7 Colour: the core
page(f"""
<h2 class="display">Night, Day and Chronos <em>Red</em>.</h2>
<div class="core">
  {core_swatch("Night", C["night-background"], "The dark look. The navbar, the homepage film and the footer are Night in both looks.", "c-night")}
  {core_swatch("Day", C["day-background"], "The light look, the website's default.", "c-day")}
  {core_swatch("Chronos Red", RED, f"The logo and buttons. White text on it: {white_on_red:.1f}:1.", "c-red")}
  {core_swatch("Red deep", C["night-red-deep"], "Red grounds, such as the headline's box.", "c-deep")}
  {core_swatch("Steel", C["steel"], "3D renders and icons.", "c-steel")}
  {core_swatch("Poster blue", C["night-secondary"], "The secondary colour, from the posters.", "c-blue")}
</div>
<p class="note">The palette comes from the team's printed &ldquo;Explore your future&rdquo; posters. Red is the one loud colour: the logo, buttons, the headline box and one word per headline. Everything else is Night or Day.</p>
""", label="Colour")

# 8 Night
page(f"""
<h2 class="display">Night, the dark <em>look</em>.</h2>
<table class="pal"><thead><tr><th></th><th>Name</th><th>Hex</th><th>RGB</th><th>Use</th><th>Contrast</th></tr></thead>
<tbody>{palette_rows("night")}</tbody></table>
<p class="note">Put Night's red text on Surface rather than Surface 2, where it drops under 4.5:1.</p>
""", cls="night", label="The Night palette")

# 9 Day
page(f"""
<h2 class="display">Day, the light <em>look</em>.</h2>
<table class="pal"><thead><tr><th></th><th>Name</th><th>Hex</th><th>RGB</th><th>Use</th><th>Contrast</th></tr></thead>
<tbody>{palette_rows("day")}</tbody></table>
<p class="note">On Day, the red text colour is also the red ground, such as the headline&rsquo;s box: white on it reaches {white_on_deep:.1f}:1.</p>
""", label="The Day palette")

# 10 Typefaces
page("""
<h2 class="display">Three typefaces, three <em>jobs</em>.</h2>
<div class="faces">
  <section class="face">
    <div class="glyph f-display">Aa</div>
    <h3>Bricolage Grotesque</h3>
    <p class="role">Headlines</p>
    <p>ExtraBold (800), set tight, in sentence case. A variable font with an optical size axis: let it follow the size.</p>
    <p class="set f-display">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp;?!.,</p>
  </section>
  <section class="face">
    <div class="glyph f-text">Aa</div>
    <h3>Figtree</h3>
    <p class="role">Text and labels</p>
    <p>Medium (500) for text. ExtraBold (800) in capitals with wide spacing for small labels and buttons.</p>
    <p class="set f-text">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp;?!.,</p>
  </section>
  <section class="face">
    <div class="glyph f-serif red">Aa</div>
    <h3>Newsreader Italic</h3>
    <p class="role">One word</p>
    <p>Regular (400) italic, in red, for one word in a headline, usually the last. Never for whole lines or body text.</p>
    <p class="set f-serif">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp;?!.,</p>
  </section>
</div>
<p class="note">All three are free under the SIL Open Font License, from Google Fonts.</p>
""", label="Type")

# 11 Setting type
page("""
<div class="setting">
  <div class="sample">
    <p class="label"><i></i>The lab</p>
    <h2 class="display">Put to <em>work</em>.</h2>
    <p class="lead">A lead paragraph in Figtree, in the muted colour, no wider than about 46 characters a line.</p>
    <p class="body">Body text in Figtree Medium, 17 px on screen with a line height of 1.6. Short paragraphs, plain words, sentence case.</p>
    <span class="pill">Talk to us</span>
    <div class="boxed-sample"><span class="boxed">Build it here</span></div>
  </div>
  <table class="scale">
    <thead><tr><th>Role</th><th>Type</th><th>Size on screen</th><th>Line height</th><th>Spacing</th></tr></thead>
    <tbody>
      <tr><th>Hero headline</th><td>Bricolage 800, white on a Red deep box</td><td>up to 106 px</td><td>1</td><td>&minus;3.5%</td></tr>
      <tr><th>Headline</th><td>Bricolage 800</td><td>37&ndash;77 px</td><td>0.95</td><td>&minus;3.5%</td></tr>
      <tr><th>The one word</th><td>Newsreader Italic 400, red text colour</td><td>as the headline</td><td>as the headline</td><td>&minus;1%</td></tr>
      <tr><th>Lead</th><td>Figtree 500, muted</td><td>18 px</td><td>1.6</td><td>0</td></tr>
      <tr><th>Body</th><td>Figtree 500</td><td>17 px</td><td>1.6</td><td>0</td></tr>
      <tr><th>Label</th><td>Figtree 800, capitals</td><td>12.5&ndash;13 px</td><td>&mdash;</td><td>+8 to +12%</td></tr>
      <tr><th>Button</th><td>Figtree 800, capitals, a pill in Chronos Red</td><td>13 px, 46 px tall</td><td>&mdash;</td><td>+8%</td></tr>
    </tbody>
  </table>
</div>
<p class="note">Section headlines end with a full stop; the hero&rsquo;s &ldquo;Build it here&rdquo; doesn&rsquo;t. Cards and photos have rounded corners (16&ndash;28 px); buttons are fully round.</p>
""", label="Setting type")

# 12 In use
page("""
<h2 class="display">The look, <em>applied</em>.</h2>
<div class="uses">
  <div class="row">
    <figure class="lp"><img src="{{ROOT}}/templates/link-preview-1200x630.png" alt=""><figcaption>Link preview, Night</figcaption></figure>
    <figure class="lp"><img src="{{ROOT}}/templates/link-preview-1200x630-light.png" alt=""><figcaption>Link preview, Day</figcaption></figure>
    <figure class="sq"><img src="{{ROOT}}/templates/social-post-1080x1080.png" alt=""><figcaption>Social post, Night</figcaption></figure>
  </div>
  <div class="row">
    <figure class="wide"><img src="{{ROOT}}/templates/linkedin-banner-1584x396.png" alt=""><figcaption>LinkedIn banner, Night</figcaption></figure>
    <figure class="wide"><img src="{{ROOT}}/templates/linkedin-banner-1584x396-light.png" alt=""><figcaption>LinkedIn banner, Day</figcaption></figure>
  </div>
</div>
<p class="note">Every template comes in both looks, as a PNG to post and an SVG to edit. Pick one look per profile and keep to it.</p>
""", label="In use")

# 13 Files
page(f"""
<h2 class="display">Everything is in the <em>kit</em>.</h2>
<div class="files">
  <section>
    <p class="url">github.com/chronosleb/brand</p>
    <ul>
      <li><b>logo/</b> The wordmark and gear in red, white and black, as SVG and PNG; profile pictures and icons</li>
      <li><b>colours/</b> Every colour with its use, as JSON and CSS variables</li>
      <li><b>fonts/</b> The website's font files and their licences</li>
      <li><b>templates/</b> Banners, covers, posts and link previews in both looks, email signatures, slides and documents</li>
    </ul>
    <p>Desktop fonts, every weight: fonts.google.com, Bricolage Grotesque, Figtree and Newsreader.</p>
  </section>
  <section>
    <h3>Two things to know</h3>
    <p><b>Print colour.</b> The kit defines the palette in RGB only, with no CMYK or Pantone values yet. Convert with your print profile and check against the printed posters.</p>
    <p><b>The logo's vectors.</b> The kit's SVGs were traced from a 2170 px PNG. If you have the original vector file (SVG, PDF or AI), please send it to us.</p>
  </section>
</div>
<div class="contact">{wm("white")}<span>team@chronosleb.com</span><span>chronosleb.com</span></div>
""", cls="night", label="Files and contact")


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
    ("newsreader-italic-latin.woff2", {"wght": 400}, "Newsreader", "Italic", "Newsreader-Italic"),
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


def assemble():
    """The guide as one HTML page."""
    pages = []
    for i, (body, cls, label, numbered) in enumerate(PAGES, 1):
        head = f'<p class="label"><i></i>{label}</p>' if label else ""
        foot = (
            f"<footer><span>Chronos brand guide</span><span>{i:02d} / {len(PAGES):02d}</span></footer>"
            if numbered else ""
        )
        pages.append(f'<section class="page {cls}">{head}{body}{foot}</section>')
    html = (ROOT / "scripts" / "guide-template.html").read_text()
    html = html.replace("{{WORDMARK}}", WORDMARK).replace("{{MARK}}", MARK)
    html = html.replace("{{PAGES}}", "\n".join(pages)).replace("{{ROOT}}", ROOT.as_uri())
    for key, value in C.items():
        html = html.replace("{{" + key + "}}", value)
    # Swatches take their colour from --c.
    return re.sub(r'data-hex="(#[0-9a-fA-F]{6})"', r'data-hex="\1" style="--c:\1"', html)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--html", metavar="PATH", help="write only the guide's HTML page (and its fonts) here")
    args = parser.parse_args()
    if args.html:
        page = Path(args.html).resolve()
        static_fonts(page.parent / "fonts-static")
        page.write_text(assemble())
        return
    chrome = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
                   if shutil.which(c)), None)
    if not chrome:
        sys.exit("needs Google Chrome or Chromium")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        static_fonts(tmp / "fonts-static")
        (tmp / "guide.html").write_text(assemble())
        prefix = shlex.split(os.environ.get("CHRONOS_RENDER_PREFIX", ""))
        subprocess.run(prefix + [
            chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
            f"--user-data-dir={tmp / 'chrome'}", f"--print-to-pdf={OUT}", (tmp / "guide.html").as_uri(),
        ], check=True, capture_output=True)
    print(f"wrote {OUT.relative_to(ROOT)}, {len(PAGES)} pages")


if __name__ == "__main__":
    main()
