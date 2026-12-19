# GlyphFit

**Give AI agents a ruler for text.**

Local, measured text preflight for generated designs, slides, posters, subtitles and localized UI copy. Find missing Unicode characters before shipping, measure strings with actual font files, and choose the largest acceptable size that fits a rectangular box.

No LLM calls. No API keys. No accounts. No uploads.

![GlyphFit rendered demo: clip detection and correction, Telugu coverage and Arabic shaping](assets/demo.png)

## Why this exists

AI agents can produce attractive designs yet silently clip long translations, substitute unsupported glyphs, or assume text fits without measuring. GlyphFit supplies a reusable deterministic CLI and an installable Agent Skill; it also exposes six optional read-only MCP tools.

* **Inspect:** name, style, variable font axes, cmap size, font license metadata and embedding flags.
* **Cover:** identify exact missing Unicode code points and report ignored shaping controls.
* **Discover:** rank locally installed fonts by coverage of an actual string.
* **Fit:** use Pillow/FreeType/RAQM to measure candidate fonts and integer sizes in a fixed pixel box. Respects min size, padding, width, height, line count, direction and explicit newlines.
* **Audit:** run many box/locale checks from a versioned JSON specification, with machine-readable results and an optional set of real PNG previews.
* **MCP:** invoke the same engine via six read-only tools with an explicitly configured root directory.

## Install

From this repository, use Python 3.10+:

```sh
python -m pip install .
glyphfit doctor
```

The CLI needs Pillow and fontTools. A Pillow build with RAQM (HarfBuzz and FriBidi) is required to measure and render text, including complex scripts. `doctor` shows the actual installed renderer. The first install may need Internet access to fetch dependencies; processing itself is offline. No fonts are included.

For local development (with dependencies already installed), `python -m glyphfit --help` works directly from the repo root. Python 3.12 on Linux is the tested release environment.

## 30-second quickstart

Use an actual local font path. On macOS/Windows, choose your own font paths; `glyphfit doctor` lists conventional font roots that exist.

```sh
glyphfit cover --font /path/font.ttf --text "తెలుగు"
glyphfit discover --root /path/fonts --text "తెలుగు"
glyphfit fit --font /path/font.ttf --text "Welcome back" --width 320 --height 100 --min-size 18 --max-size 40 --padding 12 --preview heading.png
```

If your text is private or includes shell-special characters, put it in a UTF-8 file and use `--text-file`; alternatively pass it on stdin. Avoid interpolating untrusted strings into shell commands.

```sh
glyphfit fit --font /path/font.ttf --font /path/alternative.ttf --text-file heading.txt --width 320 --height 80 --min-size 18 --max-size 42 --wrap none --max-lines 1
```

Each command outputs JSON. Status and exit codes are stable: **0** successful (doctor may show a warning), **1** measured fit/coverage failure, **2** invalid input or operational error. For audit, **2** takes priority over **1**. CLI argument errors are reported by argparse on stderr.

## Check an entire design or localization set

Write a file called `boxes.json`:

```json
{
  "version": 1,
  "boxes": [
    {
      "id": "checkout-en",
      "text": "Continue to checkout",
      "fonts": ["fonts/Regular.ttf"],
      "width": 300,
      "height": 64,
      "min_size": 18,
      "max_size": 30,
      "padding": 10,
      "wrap": "none",
      "max_lines": 1
    },
    {
      "id": "checkout-te",
      "text": "కొనసాగించండి",
      "fonts": ["fonts/Regular.ttf", "fonts/Telugu.ttf"],
      "width": 300,
      "height": 64,
      "min_size": 18,
      "max_size": 30,
      "language": "te",
      "padding": 10,
      "max_lines": 1
    }
  ]
}
```

```sh
glyphfit audit boxes.json --preview-dir previews > report.json
```

Relative font paths in batch specs resolve relative to the specification file. The preview directory must not already exist. Preview PNGs use numbered filenames matching the JSON box order, and the returned results name the matching output. If a box has missing glyphs, no misleading substitute preview is created.

A version 1 schema is in [examples/boxes.schema.json](examples/boxes.schema.json).

### Reading a result

| Field | Meaning |
| --- | --- |
| `status` / `reason` | pass, fail or error with concrete cause |
| `size` | selected integer pixels; never below minimum |
| `selected_font_index` | whole-string alternative selected from input |
| `layout.width`, `layout.height` | measured logical/ink bounds |
| `overflow_x`, `overflow_y`, `overflow_lines` | violations at smallest permissible size (or zero when passing) |
| `coverage` | cmap inspection for each supplied font |
| `layout.lines` | actual strings, bearings, baselines, and widths |

Font choice maximizes size among candidates that fully cover the text; input order breaks equal-size ties. This is whole-string substitution, not per-glyph merging or shaping across a fallback stack. Font size shrinks only to the explicit lower bound. Long unbroken words are not silently truncated. Word mode wraps on ordinary spaces and collapses repeated ordinary spaces only when wrapping is needed; explicit newlines are preserved. For exact spacing use `--wrap none`.

## Use with agents

Install the CLI first, then copy the **skills/glyphfit** directory into the agent's supported skill location.

| Agent | Project skill directory |
| --- | --- |
| Claude Code | `.claude/skills/glyphfit/` |
| Codex | `.agents/skills/glyphfit/` |
| Other Agent Skills hosts | Use the host's documented skill folder or upload interface |

Example prompt: “Before exporting this multilingual poster, use GlyphFit to check every box against the actual font files and minimum text sizes. Fix failures, render the design, and verify the final output.”

Muse and other assistants without native skill support can be given the included SKILL.md and run the CLI if they have Python, file access and a terminal. Native support varies by host. Live Claude Code, Codex, and Muse sessions were not exercised in this release.

### Optional MCP

Install the tested v1 SDK integration:

```sh
python -m pip install '.[mcp]'
```

Example stdio server config (adapt to your client and use absolute paths):

```json
{
  "mcpServers": {
    "glyphfit": {
      "command": "/absolute/path/to/glyphfit",
      "args": ["mcp"],
      "env": {"GLYPHFIT_ROOT": "/absolute/path/to/allowed-fonts"}
    }
  }
}
```

The server refuses to start without an existing `GLYPHFIT_ROOT`. File references outside the canonical root, including traversal and resolved symlinks, are rejected. Tools do not write files; CLI preview generation requires explicit output paths. Keep the root limited to trusted fonts; don't expose the server to untrusted remote clients.

| MCP tool | Operation |
| --- | --- |
| `glyphfit_doctor` | Renderer readiness |
| `glyphfit_inspect` | Font metadata |
| `glyphfit_cover` | Missing Unicode points |
| `glyphfit_discover` | Rank local candidate fonts |
| `glyphfit_fit` | Measure box and select font/size |
| `glyphfit_audit` | Batch checks |

## What this can and cannot prove

GlyphFit checks cmap coverage and the exact measured local Pillow layout, with actual glyph shaping via RAQM. It does not promise typographic taste, full Unicode line-breaking or grapheme/emoji verification, per-character fallback, variable-axis selection, browser CSS, PowerPoint, Figma, or PDF renderer equivalence. It is intentionally a **preflight**, not a replacement for rendering the actual final artifact and inspecting it. For CJK without spaces, allow manual breaks or use single-line measurement; there is no automatic Unicode line-break engine. Mixed-direction paragraphs and complex emoji/ZWJ sequences need visual inspection. Font metadata is informational only, not a licensing determination.

Font files are complex binary inputs: use trusted files, current dependencies and OS isolation where needed. The MCP root restriction limits ordinary file path access; it is not a sandbox against malicious filesystem changes or native parser bugs. No network calls, file changes to input fonts, or automatic font installs.

## Tests and reproducible demo

```sh
python -m unittest discover -s tests -v
python examples/demo.py --latin /path/DejaVuSans.ttf --telugu /path/NotoSansTelugu-Regular.ttf --arabic /path/NotoSansArabic-Regular.ttf
```

The demo creates intentionally failing and passing cases with real fonts and image output; see [research/market.md](research/market.md) for market research and [research/test-results.md](research/test-results.md) for measured results.

## License

MIT. Fonts, SDKs and Python dependencies retain their respective licenses. No font files are shipped.
