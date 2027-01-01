"""Índice de leitura para a interface. Nunca abre o inventário em modo de escrita."""
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from threading import BoundedSemaphore

from PIL import Image, ImageOps

from incremental.store import regular
from incremental.scan import EXTENSIONS
from incremental.native import files

def read(file, default=None):
    return json.loads(file.read_text(encoding="utf-8-sig")) if file.is_file() else default


@dataclass(slots=True)
class Asset:
    path: str
    roles: tuple = ()
    packs: tuple = ()
    state: str = ""
    proposal: str = ""
    reason: str = ""


class Catalog:
    def __init__(self, root, work, namespace):
        self.root = root
        self.revision = "empty"
        self.packs = {}
        self.history = []
        items = {}
        db = work/"inventory.sqlite3"
        if db.is_file():
            with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as con:
                meta = dict(con.execute("SELECT k,value FROM meta"))
                if meta:
                    folder, profile = json.loads(meta["library"])
                    if Path(folder) != root or profile["namespace"] != namespace:
                        raise ValueError("Inventário vinculado a outra pasta ou biblioteca.")
                    self.revision = meta["head"]
                    for code,file,sha in con.execute("SELECT code,file,sha FROM packs ORDER BY code"):
                        path = Path(file)
                        self.packs[code] = dict(code=code,file=file,sha=sha,count=0,roles=[],
                            private=path.is_relative_to(work),size=path.stat().st_size if path.is_file() else 0)
                    for code, dest in con.execute("SELECT code,dest FROM outputs"):
                        pack = self.packs[code]
                        pack["count"] += 1
                        role = dest.split("/",2)[1]
                        if role not in pack["roles"]:
                            pack["roles"].append(role)
                    for path,active in con.execute("SELECT path,active FROM sources ORDER BY path"):
                        items[path] = Asset(path,state="" if active else "inactive")
                    for path,code,dest in con.execute("SELECT path,code,dest FROM deps"):
                        row = items[path]
                        role = dest.split("/",2)[1]
                        if role not in row.roles:
                            row.roles += (role,)
                        if code not in row.packs:
                            row.packs += (code,)
                    for path,reason in con.execute("SELECT path,reason FROM pending"):
                        items[path].reason = reason
                    for date,report in con.execute("SELECT created,report FROM history ORDER BY created DESC LIMIT 30"):
                        r = json.loads(report)
                        self.history.append(dict(time=date,revision=r["revision"],render=r["render"],
                                                 packs=len(r["results"]),reused=r["reused"]))
        plan = read(work/"plan.json",{})
        self.summary = plan.get("summary",{})
        if self.summary.get("parent") == self.revision:
            for state,names in plan["delta"].items():
                for name in names:
                    items.setdefault(name,Asset(name)).state = state
            for group in plan["additions"].values():
                for item in group.values():
                    items[item["source"]].proposal = item["category"]
            for name,reason in plan["pending"].items():
                items[name].reason = reason
        else:
            self.summary = {}
        self.rows = [r for r in items.values() if r.state != "inactive"]
        self.items = {r.path:r for r in self.rows}

    def page(self, draft, q="", role="", mode="", page=1, order="", pack=""):
        groups = {path:(primary,spec) for primary,spec in draft.items() if isinstance(spec,dict)
                  for path in files(primary,spec)}
        matches = []
        counts = Counter()
        tokens = q.casefold().replace("_"," ").split()
        for row in self.rows:
            group = groups.get(row.path)
            assigned = group[1]["role"] if group else draft.get(row.path) or row.proposal
            roles = row.roles or ((assigned,) if assigned else ())
            pending = not roles and row.state!="removed"
            if pending:
                counts["pending"] += 1
            for category in roles:
                counts[category] += 1
            if role and role not in roles:
                continue
            if mode=="pending" and not pending or mode=="changed" and not (row.state or row.path in draft or group):
                continue
            if pack and pack not in row.packs:
                continue
            if tokens:
                lower = row.path.casefold()
                if not all(token in lower for token in tokens):
                    continue
            matches.append(row)
        if order in ("az","za"):
            matches.sort(key=lambda r:r.path.rsplit("/",1)[-1].casefold(), reverse=order=="za")
        limit = 36
        page = max(1,min(int(page),(len(matches)+limit-1)//limit))
        result = []
        for row in matches[(page-1)*limit:page*limit]:
            group = groups.get(row.path)
            result.append(dict(path=row.path,roles=row.roles,packs=row.packs,state=row.state,
                               suggested=row.proposal,draft=group[1]["role"] if group else draft.get(row.path,""),
                               native={**group[1],"primary":group[0]} if group else None,reason=row.reason))
        return dict(counts=counts,total=len(self.rows),found=len(matches),page=page,limit=limit,
                    summary=self.summary,revision=self.revision,packs=len(self.packs),items=result)

    def image(self,name,large=False,info=False):
        if name not in self.items or Path(name).suffix.lower() not in EXTENSIONS-{".webm"}:
            raise ValueError("Sem prévia para esse arquivo.")
        file = self.root/name
        if not file.resolve(strict=True).is_relative_to(self.root):
            raise ValueError("Origem fora da biblioteca.")
        sig = regular(file)
        if info:
            with Image.open(file) as im:
                return dict(width=im.width,height=im.height,size=file.stat().st_size)
        return thumbnail(file,sig,large)


decoders = BoundedSemaphore(3)


@lru_cache(maxsize=160)
def thumbnail(file,stamp,large):
    with decoders, Image.open(file) as im:
        if im.width*im.height>64_000_000:
            raise ValueError("Imagem grande demais para a prévia.")
        img = ImageOps.exif_transpose(im).convert("RGBA")
        if not large:
            bounds = img.getbbox()
            if bounds:
                img = img.crop(bounds)
        img.thumbnail((1250,1250) if large else (340,340),Image.Resampling.LANCZOS)
        buf = BytesIO()
        img.save(buf,"PNG",compress_level=2)
        return buf.getvalue()
