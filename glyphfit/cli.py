"""Machine-readable CLI; stdout is JSON and exit status is meaningful."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from . import __version__, core

def read_text(args):
    if args.text is not None: return args.text
    if args.text_file:
        p=Path(args.text_file)
        if p.stat().st_size>core.MAX_TEXT*4+4: raise core.GlyphFitError("text file too large")
        return p.read_text(encoding="utf-8-sig")
    return sys.stdin.read(core.MAX_TEXT+1)

def text_args(parser):
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--text")
    group.add_argument("--text-file")

def font_args(parser,many=False):
    parser.add_argument("--font",required=True,action="append" if many else "store")
    parser.add_argument("--face",type=int,default=0)

def parser():
    p=argparse.ArgumentParser(prog="glyphfit",description=__doc__)
    p.add_argument("--version",action="version",version=__version__)
    s=p.add_subparsers(dest="command",required=True)
    s.add_parser("doctor",help="check renderer and local font directories")
    q=s.add_parser("inspect",help="read font metadata and embedding/license hints"); font_args(q)
    q=s.add_parser("cover",help="list missing Unicode code points"); font_args(q); text_args(q)
    q=s.add_parser("discover",help="rank locally available fonts by coverage"); text_args(q)
    q.add_argument("--root",action="append"); q.add_argument("--limit",type=int,default=10)
    q.add_argument("--max-fonts",type=int,default=1000)
    q=s.add_parser("fit",help="fit a string into a pixel box with measured line layout"); font_args(q,True); text_args(q)
    for field,default in [("width",None),("height",None),("min-size",12),("max-size",64),("padding",8),("gap",0),("max-lines",None)]:
        q.add_argument("--"+field,type=int,required=field in {"width","height"},default=default)
    q.add_argument("--direction",choices=["auto","ltr","rtl"],default="auto")
    q.add_argument("--language"); q.add_argument("--wrap",choices=["word","none"],default="word")
    q.add_argument("--preview",help="write measured PNG (new file only)")
    q=s.add_parser("audit",help="check a versioned JSON batch of text boxes")
    q.add_argument("spec"); q.add_argument("--preview-dir",help="create a new directory for measured PNG previews")
    s.add_parser("mcp",help="start the optional local stdio MCP server")
    return p

def write_json(value):
    # ASCII escaping avoids locale-dependent console encoding failures.
    print(json.dumps(value,ensure_ascii=True,indent=2,allow_nan=False))

def main(argv=None):
    a=parser().parse_args(argv)
    try:
        if a.command=="mcp":
            from .mcp_server import run
            run(); return 0
        if a.command=="doctor": result=core.doctor()
        elif a.command=="inspect": result=core.inspect(a.font,a.face)
        elif a.command=="cover": result=core.coverage(read_text(a),a.font,a.face)
        elif a.command=="discover":
            result=core.discover(a.root or core.default_roots(),read_text(a),a.limit,a.max_fonts)
        elif a.command=="fit":
            result=core.fit(read_text(a),a.font,a.width,a.height,min_size=a.min_size,max_size=a.max_size,
                         padding=a.padding,gap=a.gap,direction=a.direction,language=a.language,
                         wrap=a.wrap,max_lines=a.max_lines,face=a.face)
            if a.preview and "layout" in result: result["preview"]=core.preview(result,a.preview)
        elif a.command=="audit":
            path=Path(a.spec)
            if path.stat().st_size>2_000_000: raise core.GlyphFitError("spec too large")
            spec=json.loads(path.read_text(encoding="utf-8-sig"))
            result=core.audit(spec,path.resolve().parent)
            if a.preview_dir:
                d=Path(a.preview_dir); d.mkdir(exist_ok=False)
                for index,r in enumerate(result["boxes"]):
                    if "layout" in r: r["preview"]=core.preview(r,d/f"{index:03d}.png")
        write_json(result)
        return 1 if result.get("status")=="fail" else 2 if result.get("status")=="error" else 0
    except (core.GlyphFitError, OSError, ValueError, TypeError, ImportError) as e:
        write_json({"status":"error","reason":str(e)})
        return 2
