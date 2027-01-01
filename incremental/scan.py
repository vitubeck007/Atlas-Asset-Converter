"""Varredura sem seguir links. O cache de leitura é independente do inventário confirmado."""
import os
from pathlib import Path

from .store import digest, progress, regular, stamp

EXTENSIONS = {".webp", ".png", ".jpg", ".jpeg", ".webm"}


def entries(root, prefix=""):
    with os.scandir(root) as it:
        children = sorted(it, key=lambda e:e.name)
    for item in children:
        name = prefix + item.name
        st = item.stat(follow_symlinks=False)
        if item.is_symlink() or getattr(st,"st_file_attributes",0) & 1024:
            raise ValueError(f"Link ou junção na origem: {name}")
        if item.is_dir(follow_symlinks=False):
            yield from entries(item.path, name+"/")
        elif Path(name).suffix.lower() in EXTENSIONS:
            if not item.is_file(follow_symlinks=False) or "\\" in name or ":" in name:
                raise ValueError(f"Origem inválida: {name}")
            yield name, stamp(st)


def scan(db, root, work, strict=False):
    previous = {path:(sig,sha) for path,sig,sha in db.execute("SELECT * FROM cache")}
    found, stamps, folded = {}, {}, set()
    updates = []
    stats = dict(scanned=0,hashed=0,cached=0)
    def flush():
        with db:
            db.executemany("INSERT OR REPLACE INTO cache VALUES(?,?,?)",updates)
        updates.clear()
        progress(work,"scanning",**stats)
    progress(work,"scanning",**stats)
    for name, sig in entries(root):
        lower = name.casefold()
        if lower in folded:
            raise ValueError(f"Colisão ignorando maiúsculas: {name}")
        folded.add(lower)
        old,previous_sha = previous.get(name,("",None))
        sha = previous_sha
        if strict or not (old==sig or old==sig.rsplit(":",1)[0]+":seed"):
            sha = digest(root/name)
            if regular(root/name)!=sig:
                raise ValueError(f"Arquivo mudou durante a leitura: {name}")
            stats["hashed"]+=1
        else:
            stats["cached"]+=1
        found[name] = sha
        stamps[name] = sig
        if old!=sig or sha!=previous_sha:
            updates.append((name,sig,sha))
        stats["scanned"]+=1
        if len(updates)>=2048 or stats["scanned"]%10000==0:
            flush()
    flush()
    return found, stamps, stats


def changes(db, found):
    prior = {path:sha for path,sha in db.execute("SELECT path,sha FROM sources WHERE active=1")}
    return dict(added=sorted(found.keys()-prior.keys()),removed=sorted(prior.keys()-found.keys()),
                modified=sorted(k for k in found.keys() & prior.keys() if found[k]!=prior[k]))
