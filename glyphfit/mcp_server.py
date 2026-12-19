"""Read-only stdio tools. Explicit configured root restricts font access."""
from __future__ import annotations
import os
from pathlib import Path
from . import core
try:
    from mcp.server.fastmcp import FastMCP
except ImportError as e:
    raise ImportError("Install the MCP extra: pip install '.[mcp]' (SDK v1)") from e

def run():
    root_env=os.environ.get("GLYPHFIT_ROOT")
    if not root_env: raise core.GlyphFitError("Set GLYPHFIT_ROOT to the directory containing allowed font files")
    root=Path(root_env).expanduser().resolve()
    if not root.is_dir(): raise core.GlyphFitError("GLYPHFIT_ROOT must be a directory")
    mcp=FastMCP("GlyphFit")
    def allowed(name):
        if not isinstance(name,str): raise core.GlyphFitError("font path must be a string")
        p=(root/name).resolve()
        if not p.is_relative_to(root): raise core.GlyphFitError("font path is outside GLYPHFIT_ROOT")
        return str(p)

    @mcp.tool()
    def glyphfit_doctor() -> dict:
        """Check whether this local server has complex-text shaping support."""
        info=core.doctor(); info.pop("font_roots",None); return info

    @mcp.tool()
    def glyphfit_inspect(font: str, face: int=0) -> dict:
        """Inspect local font metadata; paths must be within GLYPHFIT_ROOT."""
        return core.inspect(allowed(font),face)

    @mcp.tool()
    def glyphfit_cover(text: str, font: str, face: int=0) -> dict:
        """Return missing cmap codepoints in a local font, not a shaping guarantee."""
        return core.coverage(text,allowed(font),face)

    @mcp.tool()
    def glyphfit_fit(text: str, fonts: list[str], width: int, height: int,
                     min_size: int=12,max_size: int=64,padding: int=8,gap: int=0,
                     direction: str="auto",language: str|None=None,wrap: str="word",
                     max_lines: int|None=None,face: int=0) -> dict:
        """Measure text into a pixel box using real fonts. Returns pass/fail and line metrics."""
        return core.fit(text,[allowed(f) for f in fonts],width,height,min_size=min_size,
                        max_size=max_size,padding=padding,gap=gap,direction=direction,
                        language=language,wrap=wrap,max_lines=max_lines,face=face)

    @mcp.tool()
    def glyphfit_discover(text: str, limit: int=10,max_fonts: int=1000) -> dict:
        """Rank fonts within the configured directory by coverage of the requested text."""
        return core.discover([root],text,limit,max_fonts)

    @mcp.tool()
    def glyphfit_audit(boxes: list[dict]) -> dict:
        """Batch measure boxes with explicit fonts, real dimensions, and size constraints."""
        secured=[]
        for entry in boxes:
            box=dict(entry)
            if "fonts" in box:
                if not isinstance(box["fonts"],list): raise core.GlyphFitError("fonts must be a list")
                box["fonts"]=[allowed(f) for f in box["fonts"]]
            secured.append(box)
        return core.audit({"version":1,"boxes":secured})

    mcp.run(transport="stdio")
