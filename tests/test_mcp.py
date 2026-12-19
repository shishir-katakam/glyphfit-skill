import asyncio, importlib.util, os, sys, tempfile, unittest
from pathlib import Path
from test_core import make_font
from PIL import features

@unittest.skipUnless(importlib.util.find_spec("mcp"),"optional SDK not installed")
class MCPIntegration(unittest.TestCase):
    def test_live_stdio(self):
        from mcp import ClientSession,StdioServerParameters
        from mcp.client.stdio import stdio_client
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"fonts";root.mkdir()
            make_font(root/"basic.ttf"," AB"); make_font(Path(folder)/"outside.ttf"," AB")
            params=StdioServerParameters(command=sys.executable,args=["-m","glyphfit","mcp"],
                env={**os.environ,"GLYPHFIT_ROOT":str(root)})
            async def check():
                async with stdio_client(params) as (read,write):
                    async with ClientSession(read,write) as client:
                        await client.initialize()
                        tools=await client.list_tools()
                        self.assertEqual(len(tools.tools),6)
                        ok=await client.call_tool("glyphfit_cover",{"text":"AB","font":"basic.ttf"})
                        self.assertFalse(ok.isError)
                        import json
                        content=ok.structuredContent or json.loads(ok.content[0].text)
                        self.assertEqual(content["status"],"pass")
                        bad=await client.call_tool("glyphfit_cover",{"text":"AB","font":"../outside.ttf"})
                        self.assertTrue(bad.isError)
                        if features.check("raqm"):
                            fit=await client.call_tool("glyphfit_fit",{"text":"AB","fonts":["basic.ttf"],"width":120,"height":100})
                            self.assertFalse(fit.isError)
                            result=fit.structuredContent or json.loads(fit.content[0].text)
                            self.assertEqual(result["status"],"pass")
            asyncio.run(asyncio.wait_for(check(),30))
