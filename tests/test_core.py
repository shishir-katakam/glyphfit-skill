import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import features, Image
from glyphfit import core

def make_font(path, chars):
    cmap={ord(c):f"u{ord(c):04X}" for c in chars}
    order=[".notdef",*cmap.values()]
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap)
    glyphs={}
    for name in order:
        p=TTGlyphPen(None)
        if name!="u0020":
            p.moveTo((30,0));p.lineTo((480,0));p.lineTo((480,700));p.lineTo((30,700));p.closePath()
        glyphs[name]=p.glyph()
    fb.setupGlyf(glyphs);fb.setupHorizontalMetrics({g:(600,0) for g in order})
    fb.setupHorizontalHeader(ascent=800,descent=-200)
    fb.setupNameTable({"familyName":"Test Font","styleName":"Regular","uniqueFontIdentifier":str(path),
                       "fullName":"Test Font Regular","psName":"TestFont-Regular"})
    fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
    fb.setupPost();fb.setupMaxp();fb.save(path)

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.a=self.root/"basic.ttf"; self.b=self.root/"extended.ttf"
        make_font(self.a," ABCDEabcdefghijklmnopqrstuvwxyz")
        make_font(self.b," ABCDEabcdefghijklmnopqrstuvwxyzΩ")
    def test_inspect(self): self.assertEqual(core.inspect(self.a)["family"],"Test Font")
    def test_cover_pass(self): self.assertEqual(core.coverage("ABC",self.a)["status"],"pass")
    def test_cover_missing(self):
        self.assertEqual(core.coverage("ABCΩ",self.a)["missing"][0]["codepoint"],"U+03A9")
    def test_control_reporting(self):
        self.assertEqual(core.coverage("A\u200d",self.a)["ignored_controls"][0]["codepoint"],"U+200D")
    def test_missing_glyph_fails(self):
        self.assertEqual(core.fit("Ω",[str(self.a)],100,100)["reason"],"missing_glyphs")
    def test_discover(self):
        r=core.discover([self.root],"Ω")
        self.assertEqual(Path(r["matches"][0]["font"]),self.b);self.assertEqual(r["scanned"],2)
    def test_discover_bound(self):
        self.assertTrue(core.discover([self.root],"A",max_fonts=1)["scan_capped"])
    def test_bad_font(self):
        x=self.root/"fake.ttf";x.write_bytes(b"not a font")
        with self.assertRaises(core.GlyphFitError):core.coverage("A",x)
    def test_bad_dimensions(self):
        with self.assertRaises(core.GlyphFitError):core.fit("A",[str(self.a)],10,10,padding=5)
    def test_bad_control(self):
        with self.assertRaises(core.GlyphFitError):core.coverage("A\x00",self.a)
    def test_audit_bad_version(self):
        with self.assertRaises(core.GlyphFitError):core.audit({"version":2,"boxes":[]})
    def test_duplicate_ids(self):
        box={"id":"a","text":"A","fonts":[str(self.a)],"width":100,"height":100}
        with self.assertRaises(core.GlyphFitError):core.audit({"version":1,"boxes":[box,box]})
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_fit_exact_max(self):
        r=core.fit("AB",[str(self.a)],100,100,max_size=32)
        self.assertEqual((r["status"],r["size"]),("pass",32))
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_shrink_and_bounds(self):
        r=core.fit("AAAAAAAAAA",[str(self.a)],100,60,max_size=50,min_size=5,padding=5,wrap="none")
        self.assertEqual(r["status"],"pass");self.assertLess(r["size"],50)
        self.assertLessEqual(r["layout"]["width"],90)
        self.assertEqual(core.fit("AAAAAAAAAA",[str(self.a)],100,60,max_size=r["size"]+1,
            min_size=r["size"]+1,padding=5,wrap="none")["status"],"fail")
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_fallback(self):
        r=core.fit("AΩ",[str(self.a),str(self.b)],150,80)
        self.assertEqual((r["status"],r["selected_font_index"]),("pass",1))
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_overflow(self):
        r=core.fit("AAAAAAAAAA",[str(self.a)],20,20,padding=0,min_size=30,max_size=30)
        self.assertEqual(r["status"],"fail");self.assertGreater(r["overflow_x"],0)
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_wrap(self):
        r=core.fit("AB AB AB AB",[str(self.a)],45,100,padding=0,min_size=20,max_size=20)
        self.assertEqual(r["status"],"pass");self.assertGreater(r["layout"]["line_count"],1)
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_max_lines(self):
        r=core.fit("AB\nAB",[str(self.a)],100,100,padding=0,min_size=20,max_size=20,max_lines=1)
        self.assertEqual(r["overflow_lines"],1);self.assertEqual(r["status"],"fail")
    @unittest.skipUnless(features.check("raqm"),"requires RAQM")
    def test_audit_and_preview(self):
        boxes=[{"id":"ok","text":"AB","fonts":["basic.ttf"],"width":100,"height":100},
               {"id":"bad","text":"Ω","fonts":["basic.ttf"],"width":100,"height":100}]
        r=core.audit({"version":1,"boxes":boxes},self.root)
        self.assertEqual(r["counts"],{"pass":1,"fail":1,"error":0})
        p=self.root/"preview.png";core.preview(r["boxes"][0],p)
        with Image.open(p) as i:self.assertEqual(i.size,(100,100))
        with self.assertRaises(core.GlyphFitError):core.preview(r["boxes"][0],p)

    def cli(self,*args):
        p=subprocess.run([sys.executable,"-m","glyphfit",*args],capture_output=True,text=True)
        return p.returncode,json.loads(p.stdout)
    def test_cli_pass(self):
        self.assertEqual(self.cli("cover","--font",str(self.a),"--text","ABC")[0],0)
    def test_cli_fail(self):
        self.assertEqual(self.cli("cover","--font",str(self.a),"--text","Ω")[0],1)
    def test_cli_error(self):
        self.assertEqual(self.cli("cover","--font",str(self.root/"absent.ttf"),"--text","A")[0],2)
    def test_cli_batch(self):
        p=self.root/"spec.json"
        p.write_text(json.dumps({"version":1,"boxes":[{"id":"a","text":"Ω","fonts":["basic.ttf"],"width":100,"height":100}]}))
        self.assertEqual(self.cli("audit",str(p))[0],1)
if __name__=="__main__": unittest.main()
