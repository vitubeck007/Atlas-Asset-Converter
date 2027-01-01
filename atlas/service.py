"""Serviço do catálogo, da fila de conversão e de exportações locais."""
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
import re
from secrets import token_hex
import shutil
from tempfile import TemporaryDirectory
from threading import RLock, Thread
from time import time

from fa import project as p
from fa.project import safe
from incremental import engine, native, store
from .catalog import Catalog, read


class Studio:
    def __init__(self,base=None):
        self.base = safe(base or p.LOCAL/"incremental")
        self.settings = safe(self.base/"atlas"/"libraries.json")
        initial = {"libs": {}, "active": None}
        self.config = read(self.settings, initial)
        self.lock = RLock()
        self.job = {}
        self.cache = None
        self.ticket = None

    def library(self,lib):
        if lib not in self.config["libs"]:
            raise ValueError("Biblioteca desconhecida.")
        root = Path(self.config["libs"][lib]["root"])
        work = safe(self.base/("libraries/"+lib))
        return root,work

    def catalog(self,lib):
        root,work = self.library(lib)
        stamp = tuple(f.stat().st_mtime_ns if f.exists() else 0 for f in
                      (work/"inventory.sqlite3",work/"plan.json"))
        ident = (lib,stamp)
        if self.cache is None or self.cache[0]!=ident:
            self.cache = ident,Catalog(root,work,lib)
        return self.cache[1]

    def draft(self,lib):
        return safe(self.base/"atlas"/(lib+".json"))

    def call(self,action,lib=None,**kw):
        with self.lock:
            if action=="init":
                return {"locale":"en-US",**self.config,"job":self.job.copy()}
            if action=="language":
                locale = kw.get("locale")
                if locale not in ("en-US", "pt-BR"):
                    raise ValueError("Idioma inválido.")
                updated = {**self.config, "locale":locale}
                store.save(self.settings,updated)
                self.config = updated
                return {"locale":locale}
            if action=="status":
                status = self.job.copy()
                if status.get("busy") and status["action"]!="export":
                    _,work = self.library(status["lib"])
                    file = work/"status.json"
                    if file.is_file() and file.stat().st_mtime>=status["start"]:
                        status["progress"] = read(file)
                return status
            if self.job.get("busy"):
                raise ValueError("Aguarde a operação atual terminar.")
            if action=="add":
                name = kw["name"].strip()
                root = Path(kw["root"].strip().strip('"')).resolve(strict=True)
                if not name or len(name)>60 or not root.is_dir():
                    raise ValueError("Informe um nome e uma pasta existente.")
                if root.is_relative_to(self.base) or self.base.is_relative_to(root):
                    raise ValueError("Escolha uma origem fora da área de trabalho.")
                for info in self.config["libs"].values():
                    if Path(info["root"])==root or info["name"].casefold()==name.casefold():
                        raise ValueError("Nome ou pasta já cadastrado.")
                lib = "lib-"+store.key(str(root))[:14]
                self.config["libs"][lib] = dict(name=name,root=str(root),strict=False)
                action = "select"
            root,work = self.library(lib)
            if action in ("select","settings"):
                if action=="settings":
                    info = self.config["libs"][lib]
                    name = kw.get("name",info["name"]).strip()
                    if not name or len(name)>60 or any(
                        k!=lib and item["name"].casefold()==name.casefold()
                        for k,item in self.config["libs"].items()):
                        raise ValueError("Escolha um nome único de até 60 caracteres.")
                    info.update(name=name,strict=bool(kw["strict"]),manual=bool(kw.get("manual")))
                self.config["active"] = lib
                store.save(self.settings,self.config)
                self.ticket = None
                return self.config
            catalog = self.catalog(lib)
            draft = read(self.draft(lib),{})
            if action=="page":
                return dict(**catalog.page(draft,**kw),draftCount=len(draft))
            if action=="info":
                path = kw["path"]
                result = catalog.image(path,info=True)
                parent = path.rpartition("/")[0]
                result["siblings"] = sorted(islice((row.path for row in catalog.rows
                    if row.path!=path and not row.roles and row.state!="removed"
                    and row.path.rpartition("/")[0]==parent
                    and Path(row.path).suffix.lower() in native.IMAGE_FORMATS),80))
                return result
            if action=="assign":
                role = kw["role"]
                if role and role not in engine.FOLDERS and role not in native.LABELS:
                    raise ValueError("Ferramenta inválida.")
                paths = kw["paths"]
                claimed = {path:primary for primary,spec in draft.items() if isinstance(spec,dict)
                           for path in native.files(primary,spec)}
                for name in paths:
                    item = catalog.items.get(name)
                    if not item or item.roles or name.lower().endswith(".webm") or item.state=="removed":
                        raise ValueError("Só é possível atribuir uma imagem sem vínculo ativo.")
                    if claimed.get(name,name)!=name:
                        raise ValueError("Edite o rascunho pela imagem principal da amostra.")
                if role in native.LABELS:
                    if len(paths)!=1:
                        raise ValueError("Configure uma amostra nativa por vez.")
                    main, = paths
                    spec = dict(role=role,name=kw.get("name"))
                    fields = native.COMPANIONS.get(role,{})
                    spec.update({field:kw.get(field) for field in fields})
                    parts = native.files(main,spec)[1:]
                    for part,label in zip(parts,fields.values(),strict=True):
                        component = catalog.items.get(part)
                        if (not component or component.roles or component.state=="removed"
                                or part in draft or claimed.get(part,main)!=main):
                            raise ValueError(f"{label} requer uma imagem livre da mesma biblioteca.")
                    for item in native.recipe(main,spec):
                        native.image(root,item)
                    draft[main] = spec
                else:
                    for name in paths:
                        if role:
                            draft[name] = role
                        else:
                            draft.pop(name,None)
                store.save(self.draft(lib),draft)
                self.ticket = None
                return dict(count=len(draft))
            if action=="packs":
                return list(catalog.packs.values())
            if action=="report":
                return dict(history=catalog.history,summary=catalog.summary,
                            status=read(work/"status.json",{}),folder=str(work),
                            activity=read(self.base/"atlas"/(lib+"-last.json"),{}))
            if action not in ("simulate","generate","export"):
                raise ValueError("Ação inexistente.")
            if action=="generate" and (not self.ticket or self.ticket!=(lib,kw.get("signature"))):
                raise ValueError("Simule as alterações desta biblioteca antes de gerar.")
            selected = kw.get("codes",[])
            if action=="export" and (not selected or not set(selected)<=catalog.packs.keys()):
                raise ValueError("Selecione pacotes existentes.")
            self.ticket = None
            self.job = dict(action=action,lib=lib,busy=True,start=time())
            self.worker = Thread(target=self.run,args=(action,lib,root,work,catalog,draft,kw),daemon=False)
            self.worker.start()
            return self.job.copy()

    def run(self,action,lib,root,work,catalog,draft,kw):
        out = {}
        try:
            if action=="export":
                out["export"] = self.export(lib,catalog,kw["codes"])
            else:
                opts = {}
                if self.config["libs"][lib].get("manual"):
                    opts["suggest"] = lambda root,path: (None,"Classificação manual nas configurações.")
                # A seleção manual tem precedência sobre as sugestões automáticas.
                roles = {k:v for k,v in draft.items()
                         if (isinstance(v,dict) or (root/k).is_file())
                         and (k not in catalog.items or not catalog.items[k].roles)}
                result = engine.update(root,work,p.CLI,lib,roles=roles,
                    strict=self.config["libs"][lib]["strict"],apply=action=="generate",
                    expected_plan=kw["signature"] if action=="generate" else None,**opts)
                out["result"] = {k:v for k,v in result.items() if k!="results"}
                if action=="generate":
                    store.save(self.draft(lib),{})
                else:
                    self.ticket = (lib,result["signature"])
        except Exception as exc:
            out["error"] = str(exc) or type(exc).__name__
        finally:
            with self.lock:
                if action!="export":
                    self.cache = None
                self.job.update(out,busy=False,end=time())
                store.save(safe(self.base/"atlas"/(lib+"-last.json")),self.job)

    def export(self,lib,catalog,codes):
        root = safe(self.base/"exports"/lib)
        root.mkdir(parents=True,exist_ok=True)
        name = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")+"-"+token_hex(3)
        hashes = {}
        with TemporaryDirectory(dir=root,prefix="parcial-") as tmp:
            stage = Path(tmp)/"packs"
            stage.mkdir()
            for code in sorted(set(codes)):
                if not re.fullmatch("[A-Za-z0-9_-]+",code):
                    raise ValueError("Identificador de pacote inválido.")
                record = catalog.packs[code]
                origin = safe(Path(record["file"]))
                store.regular(origin)
                file = stage/(code+".dungeondraft_pack")
                shutil.copyfile(origin,file)
                if store.digest(file)!=record["sha"]:
                    raise ValueError(f"Conteúdo divergente no pacote {code}. Exportação cancelada.")
                hashes[code] = record["sha"]
                with self.lock:
                    self.job["progress"] = dict(completed=len(hashes),total=len(set(codes)),pack=code)
            store.save(stage/"manifest.json",dict(lib=lib,revision=catalog.revision,sha256=hashes))
            stage.rename(root/name)
        return dict(folder=str(root/name),count=len(hashes))
