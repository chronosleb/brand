"""Build every generated file in this repo from its sources.

    python3 scripts/build.py

Sources (edit these):
  logo/svg/chronos-wordmark-red.svg, logo/svg/chronos-mark-red.svg
  colours/colours.json (the team's palette)
  fonts/*.woff2
  templates/red-table.png, the picture under the words (README.md says
  how it was made)
  the template designs, in TEMPLATES below

Generated (don't edit by hand; they're overwritten):
  logo/svg/*-white.svg, *-black.svg, *-cream.svg; logo/png/; logo/icons/
  colours/colours.css
  templates/NAME-WIDTHxHEIGHT.svg and .png

Needs: rsvg-convert (librsvg), and Python 3 with Pillow, fontTools and brotli.
"""

import base64
import io
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "logo"
COLOURS = json.loads((ROOT / "colours" / "colours.json").read_text())
C = {k: v["hex"] for k, v in COLOURS["colours"].items()}
RED = C["red"]  # Chronos Red: the logo and buttons
CREAM = C["cream"]  # the words and the logo on the red table


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


# Fonts: rsvg-convert can't read WOFF2 or pick weights of a variable font, so
# the previews use static TTF copies in a temporary folder: the website's
# headline font (Bricolage Grotesque, extra bold, at its display optical
# size) and its text font (Figtree).
FONTS = [
    # (file, family, {axis: value}, weight, style)
    ("bricolage-grotesque-latin.woff2", "Bricolage Grotesque", {"wght": 800, "opsz": 96}, 800, "ExtraBold"),
    ("figtree-latin.woff2", "Figtree", {"wght": 600}, 600, "SemiBold"),
]


def font_env(tmp):
    ttf = Path(tmp) / "fonts"
    ttf.mkdir()
    for file, family, axes, weight, style in FONTS:
        font = TTFont(ROOT / "fonts" / file)
        font.flavor = None
        font = instancer.instantiateVariableFont(font, axes)
        name = font["name"]
        for record in list(name.names):
            if record.nameID in (1, 2, 4, 6, 16, 17, 21, 22):
                name.removeNames(nameID=record.nameID)
        name.setName(family, 1, 3, 1, 0x409)
        name.setName(style, 2, 3, 1, 0x409)
        name.setName(f"{family} {style}", 4, 3, 1, 0x409)
        name.setName(f"{family.replace(' ', '')}-{style}", 6, 3, 1, 0x409)
        font["OS/2"].usWeightClass = weight
        font.save(ttf / f"{family.replace(' ', '-').lower()}-{weight}.ttf")
    conf = Path(tmp) / "fonts.conf"
    conf.write_text(
        '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
        f"<dir>{ttf}</dir><cachedir>{tmp}/cache</cachedir></fontconfig>"
    )
    return {**os.environ, "FONTCONFIG_FILE": str(conf)}


def render(svg_text, env, width=None, height=None):
    args = ["rsvg-convert"]
    if width:
        args += ["-w", str(width)]
    if height:
        args += ["-h", str(height)]
    png = subprocess.run(args, input=svg_text.encode(), capture_output=True, env=env, check=True)
    return Image.open(io.BytesIO(png.stdout)).convert("RGBA")


def save_png(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True)


def logo_parts(name):
    """viewBox size and path data of a master logo."""
    svg = (LOGO / "svg" / f"chronos-{name}-red.svg").read_text()
    w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).group(1, 2))
    d = re.search(r' d="([^"]+)"', svg).group(1)
    return svg, w, h, d


def logos(env):
    for name in ["wordmark", "mark"]:
        svg, w, h, _ = logo_parts(name)
        variants = {"red": RED, "white": "#ffffff", "black": "#000000", "cream": CREAM}
        for colour, value in variants.items():
            text = svg.replace(f'fill="{RED}"', f'fill="{value}"')
            if colour != "red":
                write(LOGO / "svg" / f"chronos-{name}-{colour}.svg", text)
            sizes = [600, 1200, 2400] if name == "wordmark" else [64, 256, 1024]
            for size in sizes:
                if name == "wordmark":
                    image = render(text, env, width=size)
                    out = LOGO / "png" / f"chronos-{name}-{colour}-{size}w.png"
                else:
                    image = render(text, env, height=size)
                    square = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                    square.alpha_composite(image, ((size - image.width) // 2, 0))
                    image = square
                    out = LOGO / "png" / f"chronos-{name}-{colour}-{size}.png"
                save_png(image, out)


def icon_svg(background, size=1024, padding=0.18, radius=0.0):
    """The mark centred on a square background."""
    _, w, h, d = logo_parts("mark")
    inner = size * (1 - 2 * padding)
    scale = inner / max(w, h)
    x = (size - w * scale) / 2
    y = (size - h * scale) / 2
    rect = f'<rect width="{size}" height="{size}" rx="{size * radius:.0f}" fill="{background}"/>' if background else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">'
        f"<title>Chronos</title>{rect}"
        f'<path transform="translate({x:.2f} {y:.2f}) scale({scale:.5f})" fill="{RED}" fill-rule="evenodd" d="{d}"/></svg>\n'
    )


def icons(env):
    icons_dir = LOGO / "icons"
    # Night's background, and the light tile of the website's favicon (Day's
    # surface 2).
    night, paper = C["night-background"], C["day-surface-2"]
    # Profile pictures (GitHub, LinkedIn, WhatsApp...): square, they crop to a circle.
    for name, background in [("dark", night), ("light", paper)]:
        # A bigger gear than before (0.15 padding, was 0.2): platforms show
        # profile pictures as small as 32 px, where a smaller gear blurs.
        svg = icon_svg(background, padding=0.15)
        write(icons_dir / f"avatar-{name}.svg", svg)
        save_png(render(svg, env, width=1024), icons_dir / f"avatar-{name}-1024.png")
    # Browser and phone icons. The favicon is the gear on a light tile, as on
    # the website (approved by the owners, 2026-12-07): it reads in light and
    # dark browser tabs alike.
    favicon = icon_svg(paper, size=64, padding=0.05, radius=0.22)
    write(icons_dir / "favicon.svg", favicon)
    ico = render(favicon, env, width=256)
    ico.save(icons_dir / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    # The same tile at 192 px, which the website declares first for Google
    # (its icons must be a multiple of 48 px, or an SVG).
    save_png(render(favicon, env, width=192), icons_dir / "favicon-192.png")
    save_png(render(icon_svg(night, size=180, padding=0.16), env, width=180), icons_dir / "apple-touch-icon.png")
    for size in [192, 512]:
        save_png(render(icon_svg(night, size=size, padding=0.16), env, width=size), icons_dir / f"icon-{size}.png")


def colours_css():
    lines = ["/* Generated from colours.json by scripts/build.py. Don't edit by hand. */", ":root {"]
    for key, value in COLOURS["colours"].items():
        lines.append(f"  --chronos-{key}: {value['hex']}; /* {value['use']} */")
    lines.append("}")
    write(ROOT / "colours" / "colours.css", "\n".join(lines) + "\n")


# --- Templates -------------------------------------------------------------
# The website's first screen: the long red table seen from above, with only the
# people on its far side, and the words lying on the red. The words are the
# website's own (src/data/identity.js and the table on its homepage): templates
# don't invent taglines. There is one look, as on the website: no light and
# dark pair.

TABLE = ROOT / "templates" / "red-table.png"
TABLE_WIDTH = 2900  # the picture's own units: its table edge is at y = 432,
#                     the drawing on the table spans 1048-1264 x 478-610
KIND = "Lebanese engineering lab and startup incubator"
STAYED = "This room is full of people who stayed."
STAYED_2 = ("This room is full of", "people who stayed.")
STAYED_4 = ("This room", "is full of", "people", "who stayed.")


def title(x, y, size, *lines):
    """A headline: Bricolage Grotesque, extra bold, tight, in cream; y is the
    first line's baseline."""
    return "".join(
        f'<text x="{x}" y="{y + i * size * 0.93:.1f}" font-family="Bricolage Grotesque" font-weight="800" '
        f'font-size="{size}" letter-spacing="{-0.033 * size:.2f}" fill="{CREAM}" xml:space="preserve">{line}</text>'
        for i, line in enumerate(lines)
    )


def small(x, y, size, text=KIND):
    """A line of Figtree under it; y is the baseline."""
    return f'<text x="{x}" y="{y}" font-family="Figtree" font-weight="600" font-size="{size}" fill="{CREAM}">{text}</text>'


def wordmark(x, y, width):
    _, w, _, d = logo_parts("wordmark")
    return f'<path transform="translate({x} {y}) scale({width / w:.5f})" fill="{CREAM}" fill-rule="evenodd" d="{d}"/>'


# name: (width, height, (scale, left, top) of the picture, title, words).
# The scale is output pixels per unit of the picture; left and top say which
# point of it sits in the corner.
TEMPLATES = {
    # Link previews (Open Graph): websites, WhatsApp, LinkedIn, Slack.
    "link-preview-1200x630": (1200, 630, (0.9, 616, 271), "Chronos link preview",
        title(46, 408, 118, *STAYED_2) + small(52, 584, 26) + wordmark(976, 548, 176)),
    # Square posts: Instagram, LinkedIn, X.
    "social-post-1080x1080": (1080, 1080, (1.085, 795, 260), "Chronos social post",
        title(54, 540, 132, *STAYED_4) + small(62, 1016, 31) + wordmark(802, 980, 220)),
    # A team member's personal LinkedIn banner. The profile picture covers
    # the bottom-left corner, and already shows the logo.
    "linkedin-banner-1584x396": (1584, 396, (1.05, 745, 300), "Chronos LinkedIn banner",
        title(560, 292, 54, STAYED) + small(563, 340, 25)),
    # GitHub: the org profile banner, and repos' social preview (Settings > Social preview).
    # The banner is shown as small as 450 px wide (a tablet in portrait, a
    # phone), so its text is large.
    "github-banner-1280x400": (1280, 400, (0.9, 90, 350), "Chronos on GitHub",
        title(46, 262, 92, *STAYED_2) + wordmark(1010, 322, 220)),
    "github-social-preview-1280x640": (1280, 640, (0.9, 616, 271), "Chronos social preview",
        title(50, 412, 124, *STAYED_2) + small(56, 590, 27) + wordmark(1040, 556, 184)),
    # LinkedIn company page cover, at the largest size LinkedIn keeps
    # (1584 wide) and exactly its shape (5.9 : 1, as 1128 x 191), so its
    # cropper changes nothing. Shown about 790 px wide on a desktop, with the
    # page's logo over the bottom-left quarter. On a phone the logo reaches
    # further, to 480 of these pixels (checked 2026-12-26): the text sits to
    # the right of that, large. (linkedin-banner-1584x396 is for personal
    # profiles.)
    "linkedin-page-cover-1584x268": (1584, 268, (0.967, 762, 366), "Chronos LinkedIn page cover",
        title(504, 200, 56, STAYED) + small(507, 239, 24)),
    # X (Twitter) header, at X's size. X shows it about 600 px wide (2.5
    # times smaller), with the round profile picture over the bottom-left. It
    # may crop 60 px off the top and bottom (its help page), or show the
    # header as 5:2 and crop 125 px off each side (seen 2026-12-26, computer
    # and phone): large text, to the right of the picture, inside the middle
    # 380 px and clear of the last 125.
    "x-header-1500x500": (1500, 500, (1.0, 794, 290), "Chronos X header",
        title(484, 340, 94, *STAYED_2)),
    # Facebook page cover, at twice 851 x 315. Facebook also shows it as 16:9
    # and as 2.4:1, keeping the left side (its help page, 2026-12-26): the
    # text sits where a 16:9 crop shows it from the left or from the middle
    # (291 to 1120), above the profile picture.
    "facebook-cover-1702x630": (1702, 630, (1.15, 57, 275), "Chronos Facebook cover",
        title(330, 400, 92, *STAYED_2)),
    # YouTube channel banner. Only the middle 1546 x 423 (x 507 to 2053, y 508
    # to 931) shows on every device; TVs show it all.
    "youtube-banner-2560x1440": (2560, 1440, (1.35, 63, 6), "Chronos YouTube banner",
        title(540, 780, 78, *STAYED_2) + small(544, 902, 31)),
}


def picture(w, h, place, scale=1.0):
    """The part of the red table a template shows, at its own size times scale."""
    with Image.open(TABLE) as table:
        k = table.width / TABLE_WIDTH
        s, left, top = place
        box = [left * k, top * k, (left + w / s) * k, (top + h / s) * k]
        return table.convert("RGB").resize((round(w * scale), round(h * scale)), Image.LANCZOS, box=box)


def templates(env):
    """Each template as name.svg (the picture inside it, the words as text)
    and name.png."""
    for name, (w, h, place, label, words) in TEMPLATES.items():
        start = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><title>{label}</title>'
        jpeg = io.BytesIO()
        picture(w, h, place).save(jpeg, "JPEG", quality=86, subsampling=0, optimize=True)
        data = base64.b64encode(jpeg.getvalue()).decode()
        write(ROOT / "templates" / f"{name}.svg",
              f'{start}<image width="{w}" height="{h}" href="data:image/jpeg;base64,{data}"/>{words}</svg>\n')
        # The PNG takes the picture from its source, not from the SVG's JPEG.
        image = picture(w, h, place).convert("RGBA")
        image.alpha_composite(render(f"{start}{words}</svg>", env))
        save_png(image.convert("RGB").quantize(256, dither=Image.Dither.NONE), ROOT / "templates" / f"{name}.png")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env = font_env(tmp)
        logos(env)
        icons(env)
        colours_css()
        templates(env)
    print("Built logo/, colours/colours.css and templates/.")


if __name__ == "__main__":
    main()
