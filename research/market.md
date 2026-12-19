# GitHub landscape and product selection

Research conducted 2026-12-19 using web search of indexed GitHub repositories, official documentation, and third-party indexes. This is a targeted competitive scan, not a complete enumeration of GitHub. Search results do not prove an idea has never been built. No star forecast is supportable.

## Why ffmpeg-skill is a useful benchmark

[kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) was reported at 17,599 stars by [HotSkills](https://hotskills.dev/skill/kajisho5-ffmpeg-skill/) in the indexed snapshot. It makes a mature local utility accessible to multiple coding agents with deterministic tools, a documented workflow, and a machine-readable interface. The product lesson is to remove a repeatable pain point with reliable execution, not publish a prompt collection or clone the media editor.

## Candidates screened

| Candidate | Existing landscape | Decision |
|---|---|---|
| Agent delivery receipts / proof-of-work | [showwork](https://github.com/bmdhodl/showwork), [agent-acceptance](https://github.com/anvsk/agent-acceptance), [anti-slop](https://github.com/nferna26/anti-slop), [execution-proofs](https://github.com/zaxardery8011-design/execution-proofs) | Strong need, crowded direct overlap. |
| Local file and document conversion | [Filestar agent](https://github.com/filestar/filestar-agent), [file-conversion skill](https://github.com/wshobson/agents/tree/main/plugins/file-conversion), [genoffice](https://github.com/genspark-ai/genoffice) | Many established broad tools. |
| Document comparison/QA | [DiffAnyDoc](https://github.com/mcagriaksoy/DiffAnyDoc), [documents skill](https://github.com/magnus919/agent-skills/tree/main/documents), [beautiful-pdf](https://github.com/AntreasAntoniou/beautiful-pdf) | Significant overlap. |
| Visual asset inventory | [cstack asset-library](https://github.com/goodnight000/cstack/tree/main/skills/asset-library), [rage-cli](https://github.com/VIRUXE/rage-cli), [codex-img](https://github.com/foksa/codex-img) | Existing contact-sheet and asset-library tools. |
| Local multilingual font and text-box preflight | Font QA, font discovery, and frontend text-layout tools exist; fewer indexed tools target an agent's actual cross-medium text fitting and glyph coverage workflow together. | Selected, with narrow clearly stated scope. |

## Nearest competitors to GlyphFit

| Existing project | Focus | GlyphFit distinction |
|---|---|---|
| [Fontspector](https://github.com/fonttools/fontspector) | Checks font projects against font quality rules | Validate a particular string and rectangle, not font authoring quality. |
| [Monotype Fonts MCP](https://github.com/Monotype/fonts-mcp) | Natural-language discovery and recommendation | Local fonts, actual coverage and dimensions, no account or service. |
| [google-fonts-skill](https://github.com/sliday/google-fonts-skill) | Font search, pairings and typography systems | No aesthetics recommendation; measure the provided string against a real file. |
| [pretext-agent-skill](https://github.com/Pro-fish0/pretext-agent-skill) | Browser text measurement and layout using Pretext | Local Pillow rendering, cmap checks, font alternatives and JSON locale/box batch reports. |
| [typography-skills](https://github.com/thomasguillot/typography-skills) | Typography review rules for web, print, PDF | Deterministic per-box measurable constraints instead of general design advice. |
| [FontVibe](https://github.com/wrxck/fontvibe) | Browser font swaps | Not a browser integration; preflight before generating artifacts. |
| [Glyphs MCP](https://github.com/thierryc/Glyphs-mcp) | Tools for typeface creation in Glyphs | No dependency on a typography editor. |

Underlying mature tools: [Pillow](https://github.com/python-pillow/Pillow), [fontTools](https://github.com/fonttools/fonttools), and [HarfBuzz](https://github.com/harfbuzz/harfbuzz). This project's value is workflow orchestration, not claiming to invent font shaping.

## Positioning and distribution

Audience: coding agents creating multilingual interfaces, social graphics, documents, slides and other generated assets. The initial adoption wedge is translation overflow and missing glyphs, with a visual before/after demo. Portable SKILL.md plus a normal CLI gives hosts options without a central service. Optional MCP makes tools discoverable.

The weakest link is demand: the limited research identifies a differentiated combination, but does not establish that developers will install it rather than use their existing browser/office engine. A v0.1 release should solicit real examples of clipping and failed render cases, track actual installs/issues, and verify that agents can discover and invoke the skill in their native hosts. Compare against native target rendering before expanding the scope.

Potential future direction only: target-specific browser/PPTX text measurement adapters and richer Unicode line breaking. These are **not** features in v0.1. Keep the offline, measured workflow as the main product; avoid building a font marketplace or an AI design generator.
