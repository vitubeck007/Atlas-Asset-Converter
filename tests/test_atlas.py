"""Fluxos do aplicativo com requisições locais, sem abrir janelas."""
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.parse import urlencode

from PIL import Image
from fa import project as p,validator
from incremental.store import digest
from atlas.server import Studio, create


class TestAtlas(TestCase):
    def setUp(self):
        p.LOCAL.mkdir(parents=True,exist_ok=True)
        temp = TemporaryDirectory(dir=p.LOCAL)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.src = base/"Imagens locais"
        self.src.mkdir()
        self.app = Studio(base/"motor")
        self.server = create(self.app)
        Thread(target=self.server.serve_forever,daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.lib = None

    def request(self,path="api",args=None,status=200,origin=None):
        client = http.client.HTTPConnection(self.server.host,timeout=15)
        try:
            client.request("GET" if args is None else "POST",self.server.prefix+path,
                None if args is None else json.dumps(args).encode(),
                {"Origin":origin or "http://"+self.server.host,"Content-Type":"application/json"})
            response = client.getresponse()
            data = response.read()
            self.assertEqual(response.status,status,data[:200])
            return data
        finally:
            client.close()

    def api(self,action,status=200,**kw):
        return json.loads(self.request(args=dict(action=action,lib=self.lib,**kw),status=status))

    def run_job(self,action,ok=True,**kw):
        self.assertTrue(self.api(action,**kw)["busy"])
        self.app.worker.join(timeout=45)
        outcome = self.api("status")
        self.assertFalse(outcome["busy"])
        self.assertEqual("error" not in outcome,ok,outcome)
        return outcome

    def asset(self,name,color="red"):
        path = self.src/name
        path.parent.mkdir(parents=True,exist_ok=True)
        Image.new("RGBA",(64,48),color).save(path)
        return path

    def add(self):
        self.lib = self.api("add",name="Itens de teste",root=str(self.src))["active"]

    def test_library_to_export(self):
        name = "Móveis/Caixa & baú.png"
        original = self.asset(name)
        before = digest(original)
        self.asset("mesa.webp")
        self.asset("paths/corda.png")
        self.add()
        self.api("settings",strict=True)
        result = self.run_job("simulate")["result"]
        self.assertEqual((result["added"],result["hashed"]),(3,3))
        self.assertEqual(self.api("page",q="baú",role="objects")["found"],1)
        self.assertEqual(self.api("info",path=name)["width"],64)
        self.assertTrue(self.request("image?"+urlencode(dict(path=name,lib=self.lib))).startswith(b"\x89PNG"))
        self.api("assign",role="patterns",paths=[name,"mesa.webp"])
        reopened = Studio(self.app.base)
        self.assertEqual(reopened.call("page",lib=self.lib,role="patterns")["found"],2)
        self.assertTrue(reopened.config["libs"][self.lib]["strict"])
        self.api("generate",signature=result["signature"],status=400)
        sig = self.run_job("simulate")["result"]["signature"]
        gen = self.run_job("generate",signature=sig)["result"]
        self.assertEqual((gen["render"],len(gen["rebuild"])),(3,2))
        self.assertFalse(gen["published"])
        self.assertEqual(self.api("page")["draftCount"],0)
        self.assertEqual(self.api("report")["history"][0]["revision"],gen["revision"])
        self.api("assign",role="objects",paths=[name],status=400)
        packs = self.api("packs")
        self.assertEqual(len(packs),2)
        self.assertEqual(self.api("page",pack=packs[0]["code"])["found"],packs[0]["count"])
        code = packs[0]["code"]
        output = self.run_job("export",codes=[code])["export"]
        folder = Path(output["folder"])
        copy = folder/(code+".dungeondraft_pack")
        self.assertEqual(digest(copy),packs[0]["sha"])
        self.assertTrue(validator.read_index(copy))
        self.assertEqual(len(list(folder.glob("*.dungeondraft_pack"))),1)
        self.assertEqual(digest(original),before)
        self.assertFalse(self.run_job("simulate")["result"]["rebuild"])
        self.assertEqual(self.api("select")["active"],self.lib)

    def test_stale_preview_and_damaged_pack(self):
        self.asset("porta.png")
        self.add()
        self.api("settings",strict=True)
        first = self.run_job("simulate")["result"]
        self.asset("porta.png","blue")
        err = self.run_job("generate",ok=False,signature=first["signature"])["error"]
        self.assertIn("Simule",err)
        self.assertEqual(self.api("packs"),[])
        result = self.run_job("simulate")["result"]
        self.run_job("generate",signature=result["signature"])
        record, = self.api("packs")
        Path(record["file"]).write_bytes(b"invalid")
        self.assertIn("divergente",self.run_job("export",ok=False,codes=[record["code"]])["error"])
        self.assertFalse(list((self.app.base/"exports"/self.lib).iterdir()))

    def test_wall_component_updates_and_preserves_native_metadata(self):
        wall, end = "walls/Muro claro/wall.png", "walls/Muro claro/end.png"
        self.asset(wall)
        self.asset(end)
        self.add()
        self.assertEqual(self.run_job("simulate")["result"]["pending_total"],2)
        self.api("assign", paths=[wall], role="walls", name="Muro claro", end=wall,status=400)
        self.api("assign", paths=[wall], role="walls", name="Muro claro", end=end)
        self.api("assign", paths=[end], role="objects",status=400)
        draft = self.api("page",role="walls")["items"]
        self.assertEqual({item["native"]["primary"] for item in draft},{wall})
        plan = self.run_job("simulate")["result"]
        self.assertEqual((plan["render"],plan["pending_total"]),(2,0))
        self.run_job("generate",signature=plan["signature"])
        first, = self.api("packs")
        before = validator.read_index(Path(first["file"]))
        metadata, = [k for k in before if k.endswith(".dungeondraft_wall")]

        (self.src/end).unlink()
        missing = self.run_job("simulate")["result"]
        self.assertEqual((missing["render"],missing["retained"]),(0,2))
        self.run_job("generate",signature=missing["signature"])
        self.assertEqual(self.api("packs"),[first])

        self.asset(end,color="green")
        change = self.run_job("simulate")["result"]
        self.assertEqual(change["render"],2)
        self.run_job("generate",signature=change["signature"])
        second, = self.api("packs")
        after = validator.read_index(Path(second["file"]))
        self.assertEqual((second["code"],after.keys()),(first["code"],before.keys()))
        self.assertNotEqual(first["sha"],second["sha"])
        with open(first["file"],"rb") as one, open(second["file"],"rb") as two:
            self.assertEqual(validator._payload(one,before[metadata],metadata),
                             validator._payload(two,after[metadata],metadata))

    def test_native_surface_pairs_and_grayscale_masks(self):
        from incremental.native import cave_wall

        tile = self.asset("materials/textura.png")
        Image.new("RGBA",(48,48),(140,85,52,255)).save(tile)
        border = self.asset("materials/borda.png")
        mask = self.asset("lights/mascara.png")
        self.add()
        self.run_job("simulate")
        self.api("assign",paths=["materials/textura.png"],role="materials",
                 name="Material sem borda",status=400)
        self.api("assign",paths=["lights/mascara.png"],role="lights",name="Luz",status=400)
        self.assertEqual(self.api("page")["draftCount"],0)

        self.api("assign",paths=["materials/textura.png"],role="materials",
                 name="Material",border="materials/borda.png")
        gradient = Image.linear_gradient("L").convert("RGB")
        gradient.save(mask)
        self.api("assign",paths=["lights/mascara.png"],role="lights",name="Luz")
        self.assertEqual(self.run_job("simulate")["result"]["render"],3)
        self.assertTrue(border.is_file())

        fringe = Image.new("RGBA",(5,3),(255,255,255,35))
        fringe.paste((47,65,32,255),(0,1,5,2))
        clean = cave_wall(fringe)
        self.assertEqual(clean.getchannel("A").tobytes(),fringe.getchannel("A").tobytes())
        self.assertEqual(clean.getpixel((3,0)),(47,65,32,35))
        fringe.putpixel((2,1),(255,255,255,35))
        with self.assertRaisesRegex(ValueError,"faixa contínua"):
            cave_wall(fringe)

    def test_roof_draft_and_incremental_update(self):
        paths = {part:f"roofs/Estilo/{part}.png" for part in ("tiles","edge","ridge","hip")}
        for path in paths.values():
            self.asset(path)
        Image.new("RGB",(64,64),"red").save(self.src/paths["tiles"])
        edge = Image.new("RGBA",(64,16))
        edge.paste("red",(0,4,64,13))
        edge.save(self.src/paths["edge"])
        self.add()
        self.assertEqual(self.run_job("simulate")["result"]["pending_total"],4)
        spec = dict(role="roofs",name="Telha",paths=[paths["tiles"]],edge=paths["edge"],
                    ridge=paths["ridge"])
        for wrong in (None,paths["tiles"],paths["edge"],"roofs/ausente.png"):
            self.api("assign",**spec,hip=wrong,status=400)
        self.assertEqual(self.api("page")["draftCount"],0)
        self.api("assign",**spec,hip=paths["hip"])
        self.api("assign",role="objects",paths=[paths["ridge"]],status=400)
        restored = Studio(self.app.base).call("page",lib=self.lib,role="roofs")
        self.assertEqual(restored["found"],4)
        self.assertEqual({r["native"]["primary"] for r in restored["items"]},{paths["tiles"]})
        plan = self.run_job("simulate")["result"]
        self.assertEqual((plan["pending_total"],plan["render"],len(plan["rebuild"])),(0,4,1))
        self.run_job("generate",signature=plan["signature"])
        first, = self.api("packs")
        before = validator.read_index(Path(first["file"]))
        textures = [k for k in before if "/textures/" in k]
        self.assertEqual({Path(t).name for t in textures},{"tiles.png","edge.png","ridge.png","hip.png"})
        self.assertEqual(len({Path(t).parent for t in textures}),1)
        (self.src/paths["hip"]).unlink()
        missing = self.run_job("simulate")["result"]
        self.assertEqual((missing["render"],missing["retained"]),(0,4))
        self.run_job("generate",signature=missing["signature"])
        self.assertEqual(self.api("packs"),[first])
        self.asset(paths["hip"],color="blue")
        change = self.run_job("simulate")["result"]
        self.assertEqual(change["render"],4)
        self.run_job("generate",signature=change["signature"])
        second, = self.api("packs")
        after = validator.read_index(Path(second["file"]))
        self.assertEqual((first["code"],before.keys()),(second["code"],after.keys()))
        with open(first["file"],"rb") as one, open(second["file"],"rb") as two:
            changed = [Path(k).name for k in textures if validator._payload(one,before[k],k)
                       !=validator._payload(two,after[k],k)]
        self.assertEqual(changed,["hip.png"])
        self.assertEqual(digest(Path(first["file"])),first["sha"])
        self.assertFalse(self.run_job("simulate")["result"]["rebuild"])

    def test_roof_axis_and_invalid_bands(self):
        from incremental.native import roof_part
        opaque = Image.new("RGBA",(32,16),"red")
        with self.assertRaisesRegex(ValueError,"quadrada"):
            roof_part(opaque,"tiles")
        with self.assertRaisesRegex(ValueError,"margens"):
            roof_part(opaque,"edge")
        band = Image.new("RGBA",(32,16))
        band.paste("green",(0,6,32,14))
        centered = roof_part(band,"edge")
        self.assertEqual(centered.size,band.size)
        self.assertEqual(centered.getbbox(),(0,4,32,12))
        self.assertEqual(centered.crop(centered.getbbox()).tobytes(),band.crop(band.getbbox()).tobytes())
        self.assertEqual(roof_part(band,"hip").tobytes(),band.tobytes())
        band.paste((0,0,0,0),(16,0,17,16))
        for part in ("edge","hip","ridge"):
            with self.assertRaisesRegex(ValueError,"contínua"):
                roof_part(band,part)

    def test_language_preference(self):
        self.assertEqual(self.api("init")["locale"],"en-US")
        self.add()
        before = self.api("init")
        self.api("language",locale="pt-BR")
        self.api("language",locale="unknown",status=400)
        reopened = Studio(self.app.base).call("init")
        self.assertEqual(reopened["locale"],"pt-BR")
        self.assertEqual(reopened["libs"],before["libs"])
        self.assertEqual(reopened["active"],before["active"])
        self.api("language",locale="en-US")
        self.assertEqual(Studio(self.app.base).call("init")["locale"],"en-US")

    def test_session_and_boundaries(self):
        self.assertIn(b"Atlas",self.request(""))
        for name in ["i18n.js","app.js","theme.css","icons.svg"]:
            self.assertGreater(len(self.request(name)),500)
        self.request("../service.py",status=404)
        self.request(args={"action":"add"},status=400,origin="http://example.invalid")
        self.assertEqual(len(self.api("init")["libs"]),0)
        self.add()
        self.api("add",root=str(self.src),name="duplicada",status=400)
        self.api("info",path="../externo.png",status=400)
        self.api("export",codes=["../outside"],status=400)
        self.api("generate",signature="inventada",status=400)

    def test_manual_review_and_library_name(self):
        self.asset("mapa.png")
        self.add()
        self.api("settings",name="Coleção particular",manual=True,strict=False)
        self.assertEqual(Studio(self.app.base).config["libs"][self.lib]["name"],"Coleção particular")
        outcome = self.run_job("simulate")["result"]
        self.assertEqual((outcome["review"],outcome["render"]),(1,0))
        self.api("assign",role="terrain",paths=["mapa.png"])
        next_plan = self.run_job("simulate")["result"]
        self.assertEqual((next_plan["review"],next_plan["render"]),(0,1))
        self.run_job("generate",signature=next_plan["signature"])
        self.assertEqual(self.api("packs")[0]["roles"],["terrain"])

    def test_start_and_stop_without_opening_window(self):
        from atlas import server
        def visit(url):
            address = urlsplit(url)
            def stop():
                client = http.client.HTTPConnection(address.netloc,timeout=5)
                client.request("POST",address.path+"api",json.dumps(dict(action="quit")),
                    {"Origin":"http://"+address.netloc,"Content-Type":"application/json"})
                self.closed = json.loads(client.getresponse().read())
                client.close()
            self.visitor = Thread(target=stop)
            self.visitor.start()
        with patch.object(server,"Studio",return_value=self.app), patch.object(
                server.webbrowser,"open",side_effect=visit),patch("builtins.print"):
            server.main()
        self.visitor.join(5)
        self.assertTrue(self.closed["closed"])

    def test_webm_pending_and_paging(self):
        for i in range(40):
            self.asset(f"pack/{i:02}.png")
        (self.src/"video.webm").write_bytes(b"webm")
        self.add()
        self.run_job("simulate")
        pending = self.api("page",mode="pending")
        self.assertEqual(pending["found"],1)
        self.api("assign",paths=["video.webm"],role="objects",status=400)
        page = self.api("page",page=2,role="objects",order="az")
        self.assertEqual((page["found"],len(page["items"])),(40,4))
        self.assertEqual(page["items"][0]["path"],"pack/36.png")
