# Chronos slides: the brief for AI assistants

Paste this file into Claude, ChatGPT or Gemini (or attach it) before you ask
for a deck, so what they make looks and reads like Chronos. Attach
[`chronos-deck.html`](chronos-deck.html) too when the assistant can read
files: it's the deck to start from.

---

You are making slides for **Chronos**. Follow this brief exactly. When it
doesn't cover something, choose the calmer option.

## Who Chronos is

Use these lines word for word; don't paraphrase them.

- **Name:** Chronos. Written "Chronos" in text, always. Only the logo sets
  it in capitals. Not "Chronos Lab", not "CHRONOS".
- **What it is:** Lebanese engineering lab and startup incubator.
- **What for:** Accumulating time and effort into a productive society.
- **In one line:** Chronos is a Lebanese engineering lab that incubates
  projects, startups and initiatives, accumulating time and effort into a
  productive society.
- **The homepage's headline:** This room is full of people who stayed.
- **Contact:** team@chronosleb.com · +961 71 170 226 · chronosleb.com ·
  VFWM+H44, Makdisi, Beirut

Lebanon comes first; Beirut only as the address. Chronos is a lab and an
incubator first: training is one of the things it does, not what it is.

## Start from the template

- **An HTML deck:** start from `chronos-deck.html`. Keep its `<style>` and
  `<script>` as they are, and write one `<section>` per slide with the
  layout as its class (the list is below and at the top of the file). The
  script adds the logo, the red table, the footer and the slide number: don't
  draw them.
  Set the look once, on `<html data-look="night">` or `"day"`.
- **PowerPoint, Keynote or Google Slides:** start from
  `chronos-slides.pptx` and make every slide from one of its layouts (Home >
  New Slide / Layout). Don't draw over the layouts or move their
  placeholders.
- **Neither file available:** build the same slides from the rules below,
  1280 × 720 px (16:9, 13.333 × 7.5 in).

## Two looks: pick one per deck

**Night** (dark; the default) and **Day** (light; for printing and bright
rooms). Never mix them in one deck. The cover, the sections and the closing are
red in both.

| Role | Night | Day |
|---|---|---|
| Background | `#0b161d` | `#eef3f5` |
| Surface: cards, panels, empty picture frames | `#132430` | `#ffffff` |
| Titles, big numbers, the rules above them (2 px) | `#ffffff` | `#0b161d` |
| Text | `#e3ecef` | `#243b49` |
| Muted: secondary text, captions | `#9db0ba` | `#56646d` |
| Table rules (1 px) | `#34505f` | `#c4d1d7` |
| Red text: the one red word, small step numbers | `#ff6f6a` | `#9c3231` |
| Section slides: the whole ground, white words | `#9c3231` | `#9c3231` |
| Cover and closing: the red table, words and logo in cream | `#f6f1e6` | `#f6f1e6` |
| Logo | white wordmark | red wordmark |

In both: **Chronos Red `#b12129`** for the logo and buttons; **Steel `#71787d`** for 3D renders and icons; the
poster blue `#3c82a2` only in charts. In charts, use the series in this
order: Chronos Red, `#3c82a2`, then `#8fd0ea` (Night) or `#2b6f8f` (Day),
then Steel.

Use no other colours. No gradients, no shadows, no glows, no transparency
effects. The only picture behind words is the red table, and the words lie on
its red, never on a person, a hand or a paper.

## Type

Two fonts, both free on Google Fonts:

- **Bricolage Grotesque**, extra bold (bold where the app has no extra
  bold), set tight (letter spacing −0.033 em, line height 0.95), for every
  title and big number. Sentence case: "From your idea to a product.", never
  "From Your Idea To A Product." **Never italic.**
- **Figtree** for everything else: text in regular, names in bold. Small lines
  are written like any other: no capitals, no wide spacing, no small label
  above a title.

**One word** of a title may be in the red text colour, in the same letters:
"From **your idea** to a product." Many titles have none.

Sizes on the 1280 × 720 slide (points in PowerPoint): section title 117 px
(88 pt); big numbers 107 px (80 pt); statement 101 px (76 pt); cover and closing
96 px (72 pt); slide title 61 px (46 pt); a section's number 59 px (44 pt); small
titles 26 px (20 pt); text 24 px (18 pt), in two columns and lists 21 px
(15.5 pt); names and what a number counts 20 px (15 pt); captions 17 to 18.5 px
(13 to 14 pt); the footer 13.5 px (10 pt), the smallest anything gets.

## The grid

80 px margins left and right; twelve 64 px columns with 32 px gutters. The
title sits at the top (60 px down), the content starts 264 px down, the footer
row is at the bottom (the wordmark bottom left, the slide number bottom right).
Everything starts on a column edge. Leave space empty: a calm slide has a lot of
background.

## The layouts

| Layout | Use it for |
|---|---|
| **Title** (`cover`) | The cover, on the red table: the deck's title, one line under it, the presenter and date |
| **Section** (`section`) | Opening a part of the deck: its number, a short title, one line, on plain red |
| **Title and text** (`text`) | Most slides: the title on the left, a few lines (or a short list) on the right |
| **Two columns** (`columns`) | Two things side by side, each with a heading and a few lines |
| **Picture and text** (`picture`) | A photo or render on the right half; the title and a few lines on the left |
| **Statement** (`statement`) | One big line on its own |
| **Three numbers** (`numbers`) | Three real figures, what each counts, where it comes from |
| **Steps** (`steps`) | A process in three or four steps |
| **People** (`people`) | Up to four people: the name, one title each, and a portrait for all of them or for none |
| **Quote** (`quote`) | Someone's words, three lines at most, and who said them |
| **Title only** (`title-only`) | A title and room for a chart, a table or a few cards |
| **Closing** (`closing`) | The last slide, on the red table: one last line and the contact details |

## Rules

Design:

- **One idea per slide.** If a slide needs two titles, it's two slides.
- **Short lines.** A title of one line, two at most; text of a few short
  lines; lists of six items at most, without full stops on single words.
- **Sentence case** everywhere. No capitals for emphasis, no italics.
- **Red is for three slides.** The cover, the sections and the closing are red.
  On the others only the logo, step numbers and one word of a title are: not
  whole titles, not icons, not panels.
- **No tags, chips or pills** (rounded labels around words), no badges, no
  "New!" markers, no "Read more" or "More" links.
- **No emoji**, no clip art, no stock icons, no decorative illustrations, no
  stock photos of people at laptops. Use Chronos's own pictures (the lab,
  the projects, the people) or none.
- **No gradients, shadows, glows, rounded cards or outlines on text.**
  Panels are flat rectangles in the surface colour with square corners; rules
  are thin straight lines.
- **The logo:** the white wordmark on Night and on red, the red one on Day, the
  cream one on the red table, never
  stretched, recoloured, rotated or outlined, never rebuilt in a font. At
  least 120 px wide on a 1280 px slide. Leave space around it. The template
  places it; don't add more.
- **People:** the name and one title each, with portraits of everyone or of
  no one. No bios, no placeholders left in a finished deck.

Words:

- **Don't invent facts.** No made-up figures, clients, partners, awards,
  quotes or testimonials. If you don't know it, write an obvious placeholder
  ("Name Surname", "Figure from the client") and say so.
- Write plainly: short sentences, active verbs, no hype ("revolutionary",
  "cutting-edge", "world-class", "synergy").
- Use the identity lines above verbatim when you describe Chronos.

## Before you hand it back

- Every slide uses one of the layouts, in one look.
- Every title is sentence case and upright, with one red word at most.
- Nothing is red that shouldn't be; no colour outside the table.
- No text overflows its area, nothing touches the edges, the footer is
  clear.
- Every fact comes from the person who asked or from Chronos's own words.
