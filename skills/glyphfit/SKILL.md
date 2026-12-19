---
name: glyphfit
description: Preflight multilingual text and fonts before rendering designs, posters, social posts, UI mockups, documents, diagrams, subtitles, and slide text boxes. Check missing glyphs, actual pixel dimensions, font fallback candidates, and translated strings for overflow with the local GlyphFit CLI. Use when text is clipped, unreadable, tofu boxes appear, a font may not cover a language, or multiple locale strings must fit a fixed-size box.
compatibility: Python 3.10+, installed glyphfit CLI, local OpenType fonts, Pillow with RAQM for measured layout. Optional MCP integration requires SDK v1 and Python 3.10+.
metadata:
  version: "0.1.0"
  license: MIT
---

# GlyphFit

Measure, don't guess. Use GlyphFit before composing the final artifact.

## Workflow

1. Run `glyphfit doctor`. Stop if complex text measurement is unavailable; tell the user why.
2. Obtain the actual font file(s), string(s), available box size in pixels, minimum acceptable font size, and padding. Do not assume the target application's font, dimensions, or unit conversion. If the design uses points, convert using the target DPI.
3. Use `glyphfit cover --font /path/font.ttf --text "Hello"` to catch missing Unicode characters. For candidate fonts, use `glyphfit discover --root /path/fonts --text "తెలుగు"`. Check licensing separately; font availability does not establish redistribution rights.
4. Use `glyphfit fit --font /path/font.ttf --text "Your text" --width 320 --height 100 --min-size 16 --max-size 42 --padding 12 --preview preview.png`. Repeat `--font` for whole-string alternatives. For one-line labels use `--wrap none --max-lines 1`.
5. For localization or multiple boxes, write a JSON batch and run `glyphfit audit boxes.json --preview-dir previews`. Resolve relative font paths against the spec directory. Exit 0 = all pass; 1 = measured failures; 2 = invalid input or dependency/operation error. Inspect every failure.
6. Apply proposed font and size to the design, then render the final artifact in its actual target engine and visually check it. Never claim the simulated preview certifies the final app or document.

## Batch example

```json
{"version":1,"boxes":[
  {"id":"heading-en","text":"Welcome back","fonts":["fonts/Regular.ttf"],"width":280,"height":60,"min_size":18,"max_size":32,"padding":10,"wrap":"none","max_lines":1},
  {"id":"heading-te","text":"స్వాగతం","fonts":["fonts/Telugu.ttf"],"width":280,"height":60,"min_size":18,"max_size":32,"padding":10,"language":"te","max_lines":1}
]}
```

## Interpretation

* `missing_glyphs`: choose a whole-string font with coverage; do not delete or replace user text.
* `box_overflow`: enlarge the box, allow more lines, change text with user approval, or select a suitable font. Do not lower below the declared minimum to fake a pass.
* `font_render_error` / `error`: an actual measurement was not established. Explain and fix the environment.
* `fits`: selected font and size fit the specified simulated box; inspect PNG and target render. No per-character fallback, full Unicode line breaking, browser layout, or guarantee of correct emoji/variation rendering.
* JSON can contain user-provided strings. Keep private text and font paths local. Do not upload to third-party services.

For more commands run `glyphfit --help`. The CLI is installed from the accompanying project; this skill alone does not install software.
