"""Build the picture in the email signature (templates/email-signature-table.jpg).

    python3 scripts/build_signature.py --website ../website

The wordmark on Night beside the website's first screen, the long table seen
from above, three times the 480 x 116 px it takes in an email. The table comes
from a checkout of chronosleb/chronos-website (its development branch).

Every signature already sent loads this file from GitHub, so a new picture
also changes old emails. For a different design, add a file with a new name.

Needs: rsvg-convert (librsvg), and Python 3 with Pillow.
"""

import argparse
import io
import json
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "templates" / "email-signature-table.jpg"
TABLE = "src/assets/home/table-wide-3180.webp"
NIGHT = json.loads((ROOT / "colours" / "colours.json").read_text())["colours"]["night-background"]["hex"]

SCALE = 3
WIDTH, HEIGHT = 480, 116  # in the email
LOGO_BLOCK, LOGO = 164, 130  # the Night block's width, and the wordmark's in it
# The part of the table to show: its left edge, top and bottom, as shares of
# the picture's width. Both rows of people, and the drawing on the table.
LEFT, TOP, BOTTOM = 352 / 1200, 112 / 1200, 322 / 1200


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--website", required=True, help="a chronos-website checkout")
    website = parser.parse_args().website

    webp = subprocess.run(["git", "-C", website, "show", f"origin/development:{TABLE}"],
                          check=True, capture_output=True).stdout
    table = Image.open(io.BytesIO(webp)).convert("RGB")
    w = table.width
    shown = (BOTTOM - TOP) * (WIDTH - LOGO_BLOCK) / HEIGHT
    table = table.crop(tuple(round(v * w) for v in (LEFT, TOP, LEFT + shown, BOTTOM)))
    table = table.resize(((WIDTH - LOGO_BLOCK) * SCALE, HEIGHT * SCALE), Image.Resampling.LANCZOS)

    png = subprocess.run(["rsvg-convert", "-w", str(LOGO * SCALE), ROOT / "logo/svg/chronos-wordmark-white.svg"],
                         check=True, capture_output=True).stdout
    logo = Image.open(io.BytesIO(png)).convert("RGBA")

    picture = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), NIGHT)
    picture.paste(table, (LOGO_BLOCK * SCALE, 0))
    picture.paste(logo, ((LOGO_BLOCK * SCALE - logo.width) // 2, (picture.height - logo.height) // 2), logo)
    picture.save(OUT, quality=88, optimize=True, subsampling=0)
    print(OUT.relative_to(ROOT), picture.size, f"{OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
