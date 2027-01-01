"""Ensaios isolados, sem interface gráfica nem alteração de pacotes publicados."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from fa import project as p, validator
from incremental import engine, store, dungeondraft


class Incremental(unittest.TestCase):
    def setUp(self):
        p.LOCAL.mkdir(parents=True,exist_ok=True)
        folder = TemporaryDirectory(dir=p.LOCAL)
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name)/"origem"
        self.src.mkdir()
        self.work = self.src.parent/"estado"

    def asset(self,name,color="green"):
        path = self.src/name
        path.parent.mkdir(parents=True,exist_ok=True)
        Image.new("RGBA",(64,64),color).save(path)
        return path

    def execute(self,**kwargs):
        return engine.update(self.src,self.work,p.CLI,"exemplo",**kwargs)

    def index(self):
        return p.read_json(self.work/"current.json")

    def test_partial_update_and_reference_retention(self):
        self.asset("a.webp")
        self.asset("b.png")
        removed = self.asset("paths/faixa.png")
        dry = self.execute()
        self.assertEqual(dry["added"],3)
        self.assertFalse((self.work/"packages").exists())
        first = self.execute(apply=True)
        self.assertEqual(len(first["results"]),2)
        prior = self.index()
        # Tirar a faixa do inventário sem apagar o arquivo.
        removed.rename(self.src.parent/"retirada.png")
        self.asset("b.png","blue")
        self.asset("c.webp","red")
        plan = self.execute()
        self.assertEqual((plan["added"],plan["modified"],plan["removed"]),(1,1,1))
        self.assertEqual(len(plan["affected"]),2)
        self.assertEqual((len(plan["rebuild"]),plan["retained"],plan["render"]),(1,1,2))
        self.assertEqual(self.index(),prior)
        result = self.execute(apply=True)
        current = self.index()
        code, = result["rebuild"]
        for k,v in prior["packs"].items():
            self.assertEqual(store.digest(Path(v["file"])),v["sha"])
            if k==code:
                old = validator.read_index(Path(v["file"]))
                new = validator.read_index(Path(current["packs"][k]["file"]))
                self.assertTrue(old.keys() < new.keys())
            else:
                self.assertEqual(v,current["packs"][k])
        with patch.object(dungeondraft,"rebuild",side_effect=AssertionError):
            self.assertEqual(self.execute(apply=True)["state"],"unchanged")
        self.asset("paths/faixa.png","red")
        self.assertEqual(self.execute(apply=True)["rebuild"],list(prior["packs"].keys()-{code}))

    def test_failed_batch_does_not_advance_and_reuses_checkpoint(self):
        self.asset("chair.webp")
        self.asset("patterns/water.png")
        real = dungeondraft.rebuild
        calls = []
        def stop(*args):
            if calls:
                raise KeyboardInterrupt
            calls.append(real(*args))
            return calls[0]
        with patch.object(dungeondraft,"rebuild",side_effect=stop), self.assertRaises(KeyboardInterrupt):
            self.execute(apply=True)
        self.assertEqual(self.index()["packs"],{})
        self.assertEqual(p.read_json(self.work/"status.json")["state"],"interrupted")
        with patch.object(dungeondraft.packager,"pack",wraps=dungeondraft.packager.pack) as pack:
            report = self.execute(apply=True)
            self.assertEqual(report["reused"],1)
            self.assertEqual(pack.call_count,1)
        self.assertEqual(len(self.index()["packs"]),2)

    def test_content_hash_and_stamp(self):
        f = self.asset("x.png")
        self.execute(apply=True)
        st = f.stat()
        os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns+10**9))
        self.assertEqual(self.execute()["modified"],0)
        self.asset("x.png","orange")
        os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns+10**9))
        self.assertEqual(self.execute(strict=True)["modified"],1)

    def test_removed_only_keeps_previous_pack(self):
        f = self.asset("p.webp")
        self.execute(apply=True)
        prior = self.index()
        f.rename(self.src.parent/"fora.webp")
        with patch.object(dungeondraft,"rebuild",side_effect=AssertionError):
            result = self.execute(apply=True)
        self.assertEqual(result["retained"],1)
        self.assertEqual(prior["packs"],self.index()["packs"])

    def test_invalid_update_does_not_remove_other_items(self):
        path = self.asset("valid.png")
        self.execute(apply=True)
        before = self.index()
        path.write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            self.execute(apply=True)
        self.assertEqual(self.index(),before)
        self.asset("valid.png","red")
        self.assertEqual(self.execute(apply=True)["modified"],1)

    def test_different_root_and_concurrent_updates_refused(self):
        self.execute()
        other = self.src.parent/"outro"
        other.mkdir()
        with self.assertRaises(ValueError):
            engine.update(other,self.work,p.CLI,"exemplo")
        with self.assertRaises(ValueError):
            engine.update(self.src,self.src/"banco",p.CLI,"exemplo")
        with store.exclusive(self.work), self.assertRaises(RuntimeError):
            self.execute()

    def test_deferred_assignment(self):
        self.asset("nova.png")
        review = lambda root,path: (None,"ambígua")
        first = self.execute(apply=True,suggest=review)
        self.assertEqual((first["review"],first["render"]),(1,0))
        second = self.execute(suggest=review)
        self.assertEqual((second["review"],second["pending_total"]),(0,1))
        with self.assertRaisesRegex(ValueError,"Origem desconhecida"):
            self.execute(roles={"erro.png":"patterns"})
        result = self.execute(apply=True,suggest=review,roles={"nova.png":"patterns"})
        self.assertEqual((result["render"],result["pending_total"]),(1,0))
        with self.assertRaises(ValueError):
            self.execute(roles={"nova.png":"objects"})

    def test_file_change_during_build(self):
        self.asset("t.png")
        real = dungeondraft.rebuild
        def change(*args):
            r = real(*args)
            self.asset("extra.png")
            return r
        with patch.object(dungeondraft,"rebuild",side_effect=change), self.assertRaises(ValueError):
            self.execute(apply=True)
        self.assertEqual(self.index()["packs"],{})
        self.assertEqual(self.execute()["added"],2)

    def test_status_reader_lock(self):
        output = self.work/"status.json"
        store.save(output,{"state":"first"})
        replace = os.replace
        errors = [True,True,False]
        def busy(src,dest):
            if errors.pop(0):
                self.assertEqual(p.read_json(output)["state"],"first")
                raise PermissionError("ocupado")
            replace(src,dest)
        with patch.object(os,"replace",side_effect=busy):
            store.save(output,{"state":"done"})
        with patch.object(os,"replace",side_effect=PermissionError), patch.object(store.time,"sleep"):
            with self.assertRaises(PermissionError):
                store.save(output,{"state":"never"})
        self.assertEqual(p.read_json(output)["state"],"done")
        self.assertEqual(list(self.work.iterdir()),[output])
