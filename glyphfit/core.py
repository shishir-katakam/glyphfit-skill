"""Deterministic, local font coverage and box layout. No network or shell."""
from __future__ import annotations
import math
import os
import re
import unicodedata as ud
from pathlib import Path
from functools import lru_cache
from typing import Any
from fontTools.ttLib import TTFont, TTLibError
from PIL import Image, ImageDraw, ImageFont, features

FONT_SUFFIXES = {".ttf", ".otf", ".ttc", ".otc"}
MAX_TEXT = 1500
MAX_BOXES = 100
MAX_FONT_BYTES = 100 * 1024 * 1024

class GlyphFitError(ValueError):
    pass

def number(value, label, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise GlyphFitError(f"{label} must be an integer in {lo}..{hi}")
    return value

def text_value(text):
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        raise GlyphFitError(f"text must be nonempty and at most {MAX_TEXT} characters")
    if any(ud.category(c) in {"Cc","Cs"} and c not in "\n\t\r" for c in text):
        raise GlyphFitError("text contains unsupported control or surrogate characters")
    text = text.replace("\r\n","\n").replace("\r","\n").replace("\t","    ")
    if len(text)>MAX_TEXT: raise GlyphFitError("expanded text exceeds character limit")
    return text

def font_path(path):
    if not isinstance(path, (str, Path)):
        raise GlyphFitError("font must be a path")
    p = Path(path).expanduser().resolve()
    if not p.is_file() or p.suffix.lower() not in FONT_SUFFIXES:
        raise GlyphFitError(f"not a supported local TTF/OTF/TTC/OTC font: {path}")
    if not 0 < p.stat().st_size <= MAX_FONT_BYTES:
        raise GlyphFitError(f"font size outside supported limits: {path}")
    return p

@lru_cache(maxsize=96)
def _font_meta(path, face, size, mtime):
    try:
        with open(path,"rb") as handle, TTFont(handle, fontNumber=face, lazy=True) as f:
            cmap = f.getBestCmap() or {}
            points = frozenset(n for n,g in cmap.items() if g != ".notdef")
            names = f["name"] if "name" in f else None
            info = {"family": names.getDebugName(16) or names.getDebugName(1) if names else None,
                    "style": names.getDebugName(17) or names.getDebugName(2) if names else None,
                    "postscript_name": names.getDebugName(6) if names else None,
                    "license_text": names.getDebugName(13) if names else None,
                    "license_url": names.getDebugName(14) if names else None,
                    "embedding_fs_type": int(f["OS/2"].fsType) if "OS/2" in f else None,
                    "variable_axes": [{"tag": a.axisTag, "min": a.minValue, "default":a.defaultValue,
                                       "max":a.maxValue} for a in f["fvar"].axes] if "fvar" in f else [],
                    "has_color_tables": any(t in f for t in ["COLR","CBDT","sbix","SVG "]),
                    "mapped_codepoints": len(points)}
            return info, points
    except (TTLibError, IndexError, OSError, ValueError, KeyError) as e:
        raise GlyphFitError(f"could not read font face {face}: {e}") from e

def metadata(path, face=0):
    p = font_path(path)
    number(face, "face", 0, 255)
    s = p.stat()
    info, points = _font_meta(str(p), face, s.st_size, s.st_mtime_ns)
    return {"font": str(p), "face": face, **info}, points

def inspect(path, face=0):
    return metadata(path, face)[0]

def _ignored(c):
    # Format controls and variation selectors do not require standalone glyphs.
    n = ord(c)
    return c in "\n\r\t" or ud.category(c) == "Cf" or 0xFE00 <= n <= 0xFE0F or 0xE0100 <= n <= 0xE01EF

def codepoint_info(c):
    return {"char":c, "codepoint":f"U+{ord(c):04X}", "name":ud.name(c,"UNNAMED")}

def coverage(text, font, face=0):
    text = text_value(text)
    info, points = metadata(font, face)
    needed = set(c for c in text if not _ignored(c))
    missing = sorted((c for c in needed if ord(c) not in points), key=ord)
    ignored = sorted(set(c for c in text if _ignored(c) and c != "\n"),key=ord)
    return {"font":info["font"], "family":info["family"],"face":face,
            "status":"fail" if missing else "pass",
            "unique_codepoints":len(needed),"covered":len(needed)-len(missing),
            "missing":[codepoint_info(c) for c in missing],
            "ignored_controls":[codepoint_info(c) for c in ignored],
            "note":"Cmap coverage only; it does not certify shaping, emoji sequences, variation selectors, or a target application's fallback."}

def discover(roots, text, limit=10, max_fonts=1000):
    text = text_value(text)
    number(limit,"limit",1,100); number(max_fonts,"max_fonts",1,5000)
    if not roots or len(roots)>20:
        raise GlyphFitError("supply 1..20 font directories")
    needed = {ord(c) for c in text if not _ignored(c)}
    seen=set(); matches=[]; errors=0; capped=False
    for root in roots:
        root=Path(root).expanduser().resolve()
        if not root.is_dir():
            raise GlyphFitError(f"not a directory: {root}")
        for dirpath, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                p=Path(dirpath)/name
                if p.suffix.lower() not in FONT_SUFFIXES or p.is_symlink():
                    continue
                p=p.resolve()
                if p in seen: continue
                if len(seen)>=max_fonts: capped=True; break
                seen.add(p)
                try:
                    info, points=metadata(p)
                except (OSError,GlyphFitError):
                    errors+=1; continue
                matches.append({"font":info["font"],"family":info["family"],"style":info["style"],
                                "covered":len(needed & points),"missing_count":len(needed-points),
                                "face":0})
            if capped: break
        if capped: break
    matches.sort(key=lambda x:(x["missing_count"], "regular" not in (x["style"] or "").lower(),x["font"]))
    return {"status":"pass" if matches and matches[0]["missing_count"]==0 else "fail",
            "scanned":len(seen),"unreadable":errors,"scan_capped":capped,
            "matches":matches[:limit],"note":"Ranked by cmap coverage, not aesthetic quality or permission to redistribute. Collections scan face 0 only."}

def default_roots():
    candidates=[Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
                Path.home()/".local/share/fonts",Path.home()/".fonts",
                Path("/System/Library/Fonts"),Path("/Library/Fonts"),Path.home()/"Library/Fonts"]
    if os.environ.get("WINDIR"):
        candidates.append(Path(os.environ["WINDIR"])/"Fonts")
    if os.environ.get("LOCALAPPDATA"):
        candidates.append(Path(os.environ["LOCALAPPDATA"])/"Microsoft/Windows/Fonts")
    return [str(p) for p in candidates if p.is_dir()]

def doctor():
    return {"status":"pass" if features.check("raqm") else "warning",
            "pillow_raqm":features.check("raqm"),"freetype":features.version("freetype2"),
            "harfbuzz":features.version("harfbuzz"),"fribidi":features.version("fribidi"),
            "font_roots":default_roots(),
            "note":"RAQM is required for reliable complex-script/bidirectional shaping. All fit operations require it."}

def _fit_font(path,size,face):
    if not features.check("raqm"):
        raise GlyphFitError("Pillow RAQM unavailable; use a build with RAQM support (see glyphfit doctor)")
    try:
        return ImageFont.truetype(str(path),size,index=face,layout_engine=ImageFont.Layout.RAQM)
    except (OSError, ValueError) as e:
        raise GlyphFitError(f"font cannot render at {size}px: {e}") from e

def _measure_line(font, text, opts):
    # Use baseline anchor. Include real ink bearings and logical advance.
    b=font.getbbox(text,anchor="ls",**opts)
    advance=font.getlength(text,**opts)
    return min(0,b[0]),b[1],max(b[2],math.ceil(advance)),b[3]

def _layout(text, font, width, gap, opts, wrap):
    def measure(s): return _measure_line(font,s,opts)
    def fits(s):
        l,_,r,_=measure(s); return r-l<=width
    lines=[]
    for para in text.split("\n"):
        if wrap=="none" or not para or fits(para):
            lines.append(para); continue
        # Word wrap preserves non-breakable words. No claim to full UAX #14.
        words=re.split(r" +",para.strip(" "))
        current=""
        for word in words:
            candidate=f"{current} {word}" if current else word
            if current and not fits(candidate):
                lines.append(current); current=word
            else:
                current=candidate
        lines.append(current)
    ascent,descent=font.getmetrics()
    step=ascent+descent+gap
    raw=[]
    top=0; bottom=max(0,(len(lines)-1)*step+ascent+descent)
    for i,line in enumerate(lines):
        l,t,r,b=measure(line); baseline=ascent+i*step
        top=min(top,baseline+t); bottom=max(bottom,baseline+b)
        raw.append({"text":line,"left":l,"right":r,"baseline":baseline,"ink_top":baseline+t,"ink_bottom":baseline+b,"width":r-l})
    for line in raw:
        line["baseline"]-=top
        line["ink_top"]-=top
        line["ink_bottom"]-=top
    return {"lines":raw,"width":max((r["width"] for r in raw),default=0),
            "height":bottom-top,"line_step":step,"line_count":len(raw)}

def fit(text, fonts, width, height, *, min_size=12, max_size=64, padding=8,
        gap=0, direction="auto", language=None, wrap="word", max_lines=None, face=0):
    text=text_value(text)
    number(width,"width",1,4096); number(height,"height",1,4096)
    number(min_size,"min_size",1,256); number(max_size,"max_size",min_size,256)
    number(padding,"padding",0,2047); number(gap,"gap",0,256)
    if 2*padding>=min(width,height): raise GlyphFitError("padding must leave a positive inner box")
    if direction not in ("auto","ltr","rtl"): raise GlyphFitError("direction must be auto, ltr or rtl")
    if wrap not in ("word","none"): raise GlyphFitError("wrap must be word or none")
    if language is not None and (not isinstance(language,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,35}",language)):
        raise GlyphFitError("language must be a BCP-47-style tag")
    if max_lines is not None: number(max_lines,"max_lines",1,1000)
    if not isinstance(fonts,list) or not 1 <= len(fonts) <= 16: raise GlyphFitError("fonts must be a list of 1..16 paths")
    attempts=[coverage(text,f,face) for f in fonts]
    # Whole-string font selection, not per-character substitution.
    opts={"direction":None if direction=="auto" else direction,"language":language}
    innerw,innerh=width-2*padding,height-2*padding
    candidates=[i for i,x in enumerate(attempts) if x["status"]=="pass"]
    if not candidates:
        result={"status":"fail","reason":"missing_glyphs","coverage":attempts,
                "width":width,"height":height,"padding":padding,"text":text}
        return result
    # Maximize size, preserving caller font preference on ties.
    best=None
    for index in candidates:
        p=attempts[index]["font"]
        for size in range(max_size,min_size-1,-1):
            try:
                font=_fit_font(p,size,face)
                layout=_layout(text,font,innerw,gap,opts,wrap)
            except GlyphFitError as e:
                attempts[index]["render_error"]=str(e); break
            good=layout["width"]<=innerw and layout["height"]<=innerh and (max_lines is None or layout["line_count"]<=max_lines)
            record={"status":"pass" if good else "fail","reason":"fits" if good else "box_overflow",
                    "text":text,"font":p,"family":attempts[index]["family"],"face":face,
                    "selected_font_index":index,"size":size,"requested_max_size":max_size,
                    "width":width,"height":height,"padding":padding,"gap":gap,
                    "direction":direction,"language":language,"wrap":wrap,"max_lines":max_lines,
                    "overflow_x":max(0,layout["width"]-innerw),"overflow_y":max(0,layout["height"]-innerh),
                    "overflow_lines":max(0,layout["line_count"]-max_lines) if max_lines else 0,
                    "layout":layout,"coverage":attempts}
            if good:
                if best is None or best["status"]!="pass" or size>best["size"]: best=record
                break
            if size==min_size and (best is None or (best["status"]!="pass" and
                  (record["overflow_x"]+record["overflow_y"]+record["overflow_lines"]*size) <
                  (best["overflow_x"]+best["overflow_y"]+best["overflow_lines"]*size))):
                best=record
        if best and best["status"]=="pass" and best["size"]==max_size: break
    return best or {"status":"fail","reason":"font_render_error","coverage":attempts,
                    "width":width,"height":height,"padding":padding,"text":text}

def preview(result, out):
    """Render exactly the measured line layout, showing overflow in red."""
    if "layout" not in result:
        raise GlyphFitError("no measured layout available; fix glyph coverage or font loading first")
    out=Path(out)
    if out.suffix.lower()!=".png": raise GlyphFitError("preview output must be .png")
    if out.exists(): raise GlyphFitError(f"refusing to overwrite existing preview: {out}")
    w,h,p=result["width"],result["height"],result["padding"]
    image=Image.new("RGB",(w,h),"#ffffff")
    draw=ImageDraw.Draw(image)
    font=_fit_font(result["font"],result["size"],result["face"])
    for line in result["layout"]["lines"]:
        draw.text((p-line["left"],p+line["baseline"]),line["text"],font=font,
                  fill="#17263a",anchor="ls",direction=None if result["direction"]=="auto" else result["direction"],
                  language=result["language"],embedded_color=False)
    color="#12956e" if result["status"]=="pass" else "#e64b44"
    draw.rectangle((0,0,w-1,h-1),outline=color,width=min(2,w,h))
    with out.open("xb") as handle: image.save(handle,format="PNG")
    return str(out)

def audit(spec, root=None):
    if not isinstance(spec,dict) or set(spec)-{"version","boxes"} or type(spec.get("version")) is not int or spec.get("version")!=1:
        raise GlyphFitError("spec must contain version: 1 and boxes")
    boxes=spec.get("boxes")
    if not isinstance(boxes,list) or not 1<=len(boxes)<=MAX_BOXES:
        raise GlyphFitError(f"boxes must have 1..{MAX_BOXES} entries")
    allowed=set("id text fonts width height min_size max_size padding gap direction language wrap max_lines face".split())
    ids=set(); results=[]
    for box in boxes:
        if not isinstance(box,dict) or set(box)-allowed or not {"id","text","fonts","width","height"}<=set(box):
            raise GlyphFitError("every box requires id, text, fonts, width, height; unknown fields are rejected")
        b=dict(box); ident=b.pop("id")
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",ident) or ident in ids:
            raise GlyphFitError("box ids must be unique, 1..80 characters, letters/digits/._-")
        ids.add(ident)
        try:
            if root is not None:
                if not isinstance(b["fonts"],list) or not all(isinstance(f,str) for f in b["fonts"]):
                    raise GlyphFitError("fonts must be a list of path strings")
                b["fonts"]=[str((Path(root)/f).resolve()) for f in b["fonts"]]
            result=fit(**b)
        except (GlyphFitError,TypeError,OSError,ValueError) as e:
            result={"status":"error","reason":str(e)}
        results.append({"id":ident,**result})
    counts={k:sum(r["status"]==k for r in results) for k in ("pass","fail","error")}
    return {"schema_version":1,"status":"error" if counts["error"] else "fail" if counts["fail"] else "pass",
            "counts":counts,"boxes":results,"note":"Measured with local Pillow/RAQM; final application rendering still needs visual verification."}
