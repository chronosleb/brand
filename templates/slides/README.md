# Slides

The Chronos slide template, for PowerPoint, Keynote, Google Slides, a
browser, and the AI assistants that make decks. The cover and the last slide
are the website's red table, a section is plain red; the slides between them
come in two versions: **Night** (dark, the default) and **Day** (light, for
printing and bright rooms). Pick one per deck.

![The layouts: Night on the left, Day on the right](preview/contact-sheet.png)

| File | What it is |
|---|---|
| [`chronos-slides.pptx`](chronos-slides.pptx) | The template for PowerPoint, Keynote and Google Slides: two masters (Chronos Night, Chronos Day), twelve layouts in each, one example slide per layout |
| [`chronos-deck.html`](chronos-deck.html) | The same layouts as one HTML file: present it in a browser, print it to PDF, or hand it to an AI to fill in |
| [`AI-BRIEF.md`](AI-BRIEF.md) | The brief to give Claude, ChatGPT or Gemini so their decks are on-brand |
| [`preview/`](preview) | What each layout looks like (rendered by LibreOffice) |

The words on the example slides are the website's own (its headlines,
programs, services, projects and team), or plain instructions where a
layout needs explaining. Replace them with yours; don't keep a figure or a
name you haven't checked.

## The layouts

| Layout | For | Night | Day |
|---|---|---|---|
| Title | The cover | [preview](preview/night-01-title.png) | [preview](preview/day-01-title.png) |
| Section | Opening a part of the deck: its number and a short title on plain red | [preview](preview/night-02-section.png) | [preview](preview/day-02-section.png) |
| Title and text | Most slides: the title on the left, a few lines on the right | [preview](preview/night-03-title-and-text.png) | [preview](preview/day-03-title-and-text.png) |
| Two columns | Two things side by side | [preview](preview/night-04-two-columns.png) | [preview](preview/day-04-two-columns.png) |
| Picture and text | A picture on the right half | [preview](preview/night-05-picture-and-text.png) | [preview](preview/day-05-picture-and-text.png) |
| Statement | One big line | [preview](preview/night-06-statement.png) | [preview](preview/day-06-statement.png) |
| Three numbers | Three real figures | [preview](preview/night-07-three-numbers.png) | [preview](preview/day-07-three-numbers.png) |
| Steps | A process in three or four steps | [preview](preview/night-08-steps.png) | [preview](preview/day-08-steps.png) |
| People | Up to four people: the name, one title each, and a portrait for all of them or for none | [preview](preview/night-09-people.png) | [preview](preview/day-09-people.png) |
| Quote | Someone's words and who said them | [preview](preview/night-10-quote.png) | [preview](preview/day-10-quote.png) |
| Title only | A title and room for a chart, a table or cards | [preview](preview/night-11-title-only.png) | [preview](preview/day-11-title-only.png) |
| Closing | One last line on the red table, and the contact details | [preview](preview/night-12-closing.png) | [preview](preview/day-12-closing.png) |

## First, the fonts

The template uses the website's fonts: **Bricolage Grotesque** (titles) and
**Figtree** (text). Google Slides has them already. For PowerPoint and
Keynote, install them from Google Fonts first:
[Bricolage Grotesque](https://fonts.google.com/specimen/Bricolage+Grotesque)
and [Figtree](https://fonts.google.com/specimen/Figtree) ("Get font",
then "Download all"; on a Mac, open each `.ttf` and click Install; on
Windows, right-click > Install for all users). Without them the slides fall
back to other fonts and the text no longer fits as designed.

## PowerPoint

1. Open `chronos-slides.pptx` and save a copy under your deck's name.
2. **Home > New Slide** (or Layout) lists the layouts in two groups,
   Chronos Night and Chronos Day. Use one group per deck.
3. Look at the example slides to see how each layout is meant to be used
   (the speaker notes say it too), then delete them, or duplicate one and
   change its words.
4. New slides get the footer and the slide number from **Insert > Header &
   Footer > Slide number** (and Footer, if you want the text) **> Apply to
   All**.
5. To make the red word: select it and set its colour to the red in the theme
   colours (the fifth accent). The font stays the same.

To keep it as a template: **File > Save As > PowerPoint Template
(.potx)**; File > New then offers it.

## Keynote

Install the fonts first, then **File > Open** `chronos-slides.pptx`.
Keynote turns the layouts into master slides, the Night ones and the Day
ones; pick one for a slide in the Format sidebar's slide layout list. **File
> Save Theme** keeps it for new decks.

## Google Slides

- **As a new deck:** in Google Drive, **New > File upload** and pick
  `chronos-slides.pptx`, then right-click it > **Open with > Google
  Slides**, and **File > Save as Google Slides**.
- **Into a deck you already have:** **File > Import slides > Upload**, pick
  the slides you want, and tick **Keep original theme**.

**Slide > Edit theme** shows both masters and their layouts; **Slide > Apply
layout** picks one for a slide. Google Slides has no letter spacing, so
the titles come out a little wider. Turn slide numbers on with **Insert > Slide numbers**.

The template keeps to what Google Slides imports: placeholders, plain
rectangles, solid colours, PNG logos and one JPEG (the red table). It hasn't been tested in Google
Slides itself yet; if a layout comes out wrong there, open an issue with a
screenshot.

## The HTML deck

Open `chronos-deck.html` in a browser, from this folder: it loads the fonts
from `../../fonts/`, the logos from `../../logo/svg/` and the red table from
`../red-table.png` and its example photo from `../documents/assets/work/`, and
nothing from the internet.

- **Present:** right arrow, Space or a click for the next slide; left arrow
  or a click on the left third to go back; **F** for full screen.
- **Look:** **L** switches between Night and Day, or open
  `chronos-deck.html?look=day`. For a deck of your own, set
  `data-look="night"` or `"day"` on `<html>`.
- **PDF:** print it (Ctrl+P or Cmd+P), "Save as PDF", margins None,
  background graphics on: one 16:9 slide per page.
- **Edit:** one `<section>` per slide, with the layout as its class. The
  comment at the top of the file lists the layouts and what goes in each;
  the script adds the logo, the red table, the footer and the slide number.

## With Claude, ChatGPT or Gemini

Give the assistant [`AI-BRIEF.md`](AI-BRIEF.md) (paste it, or attach it with
`chronos-deck.html`) and ask for the deck: it will start from the HTML
deck, keep to the palette and the layouts, and use Chronos's own words.

In Claude Code, in this repo, the **chronos-slides** skill
(`.claude/skills/chronos-slides/`) does the same: ask for a deck and it
follows the brief, and builds .pptx files from the template with
python-pptx.

## Changing the template

The .pptx and the previews are built by
[`scripts/build_slides.py`](../../scripts/build_slides.py): edit the layouts
or the example slides there, never in PowerPoint, and rebuild.

```bash
pip install python-pptx pillow fonttools brotli   # once
python3 scripts/build_slides.py                   # the .pptx
python3 scripts/build_slides.py --previews        # and preview/ (needs LibreOffice and the fonts)
```

`chronos-deck.html`, `AI-BRIEF.md` and this README are written by hand:
when a layout changes, change the HTML deck and the brief to match. The
build stops if the .pptx or the HTML deck uses a colour that isn't in
[`colours/colours.json`](../../colours/colours.json).
