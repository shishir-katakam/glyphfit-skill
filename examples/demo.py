"""Recreate a multilingual preflight and real visual demo with installed fonts.

Python -m glyphfit works from the repository; run this script after pip install -e .
Use --latin, --telugu and --arabic to override the default Linux font paths.
"""
import argparse, json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from glyphfit import core

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--latin",default="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    p.add_argument("--telugu",default="/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf")
    p.add_argument("--arabic",default="/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf")
    p.add_argument("--output",default="examples/generated")
    a=p.parse_args()
    out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
    common=dict(width=360,height=88,padding=12,wrap="none",max_lines=1,max_size=38,min_size=20)
    telugu="మీ ఖాతాకు స్వాగతం"
    boxes=[
      dict(id="english",text="Welcome back",fonts=[a.latin],**common),
      dict(id="german-before",text="Kontoeinstellungen verwalten",fonts=[a.latin],**{**common,"min_size":38}),
      dict(id="german-after",text="Kontoeinstellungen verwalten",fonts=[a.latin],**common),
      dict(id="telugu-before",text=telugu,fonts=[a.latin],language="te",**common),
      dict(id="telugu-after",text=telugu,fonts=[a.latin,a.telugu],language="te",**common),
      dict(id="arabic",text="مرحبًا بعودتك",fonts=[a.arabic],language="ar",direction="rtl",**common),
      dict(id="impossible",text="Account settings and personal preferences",fonts=[a.latin],
           width=180,height=56,padding=10,wrap="none",min_size=24,max_size=32,max_lines=1)
    ]
    spec={"version":1,"boxes":boxes}
    (out/"spec.json").write_text(json.dumps(spec,ensure_ascii=False,indent=2))
    report=core.audit(spec)
    for r in report["boxes"]:
        if "layout" in r: core.preview(r,out/(r["id"]+".png"))
    # Use rendered screenshots, not a fabricated UI mockup. Only missing-font tile is explanatory.
    canvas=Image.new("RGB",(1040,760),"#101a28");d=ImageDraw.Draw(canvas)
    title=ImageFont.truetype(a.latin,36); sub=ImageFont.truetype(a.latin,18)
    label=ImageFont.truetype(a.latin,19); mini=ImageFont.truetype(a.latin,14)
    d.text((48,32),"GlyphFit",font=title,fill="#f4f8ff")
    d.text((48,83),"Actual local measurements • multilingual text-box preflight",font=sub,fill="#a9bbd0")
    slots=[("german-before","01  Fixed-size label",48,140),("german-after","02  Measured fit",548,140),
           ("telugu-before","03  Missing glyphs",48,340),("telugu-after","04  Whole-string font alternative",548,340),
           ("english","05  English",48,540),("arabic","06  Arabic shaping",548,540)]
    results={r["id"]:r for r in report["boxes"]}
    for key,lab,x,y in slots:
        r=results[key]; failed=r["status"]!="pass"
        status="#f68078" if failed else "#79e5b6"
        d.text((x,y),lab,font=label,fill="#eef4ff")
        msg=(f'{r["status"].upper()} · {r["size"]}px · {r["overflow_x"]}px horizontal overflow'
             if "layout" in r else f'FAIL · {len(r["coverage"][0]["missing"])} missing codepoints')
        d.text((x,y+30),msg,font=mini,fill=status)
        if "layout" in r:
            with Image.open(out/(key+".png")) as im:canvas.paste(im,(x,y+56))
        else:
            d.rectangle((x,y+56,x+359,y+143),fill="#1b293b",outline="#f68078",width=2)
            d.text((x+12,y+72),"No valid render",font=sub,fill="#f68078")
            d.text((x+12,y+103),"Choose a font that covers Telugu.",font=mini,fill="#d7e3f3")
    d.text((48,720),"Real outputs from the CLI engine  |  360 × 88 px boxes  |  No cloud calls",font=mini,fill="#9eb4cc")
    canvas.save(out/"demo.png")
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({"counts":report["counts"],"rows":[{"id":r["id"],"status":r["status"],"reason":r.get("reason"),"size":r.get("size"),"overflow_x":r.get("overflow_x")} for r in report["boxes"]]},indent=2))
if __name__=="__main__": main()
