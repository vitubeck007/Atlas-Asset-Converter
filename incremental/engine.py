"""Orquestração incremental. Um perfil fornece o catálogo inicial e sugere novos usos."""
import base64
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re

from . import dungeondraft, native, scan
from .store import attach, dependencies, digest, encode, key, library, progress, regular, save

FOLDERS = {"objects":"objects","paths":"paths","patterns":"patterns/normal","terrain":"terrain"}
BATCH_SIZE = 512


def generic(root,path):
    first = path.split("/",1)[0].lower()
    if first in native.UNASSIGNED:
        return None, "Escolha a ferramenta nativa em Detalhes."
    return (first if first in FOLDERS else "objects"), ""


def recipe(path,role):
    if role not in FOLDERS:
        raise ValueError(f"Função não suportada para {path}: {role}")
    stem = re.sub(r"[^a-zA-Z0-9_-]+","_",Path(path).stem).strip("_")[:65] or "item"
    suffix = Path(path).suffix.lower()
    op = "copy"
    if role=="terrain":
        suffix,op = ".png","rgba"
    name = f"{stem}__{key(path)[:16]}{suffix}"
    return dict(source=path,category=role,operation=op,destination=f"textures/{FOLDERS[role]}/{name}")


def current(db,strict=False):
    packs = {}
    for code,file,sha,old in db.execute("SELECT * FROM packs ORDER BY code"):
        path = Path(file)
        if (regular(path)!=old or strict) and digest(path)!=sha:
            raise ValueError(f"Pacote de referência alterado: {path}")
        packs[code] = dict(file=file,sha=sha)
    return packs


def plan(db,root,namespace,found,suggest,roles,reserved):
    native_items = []
    claimed = set()
    for name,role in roles.items():
        if isinstance(role,dict):
            items = native.recipe(name,role)
            for path in native.files(name,role):
                if path in claimed or (path!=name and path in roles):
                    raise ValueError(f"Componente já usado em outro rascunho: {path}")
                if path not in found:
                    raise ValueError(f"Componente ausente: {path}")
                if db.execute("SELECT 1 FROM deps WHERE path=? LIMIT 1",(path,)).fetchone():
                    raise ValueError(f"Componente já vinculado a um recurso: {path}")
                claimed.add(path)
            for item in items:
                native.image(root,item)
            native_items.append(items)
            continue
        if not isinstance(role,str) or role not in FOLDERS:
            raise ValueError(f"Função não suportada para {name}: {role}")
        if name not in found and not db.execute("SELECT 1 FROM sources WHERE path=?",(name,)).fetchone():
            raise ValueError(f"Origem desconhecida no arquivo de funções: {name}")
    delta = scan.changes(db,found)
    changed = set().union(*delta.values())
    groups = defaultdict(dict)
    retained = defaultdict(list)
    additions = defaultdict(dict)
    batches = {}
    unassigned = {}
    linked = set()
    for name in sorted(changed | roles.keys()):
        rows = db.execute("""SELECT o.code,o.dest,o.recipe FROM deps d
             JOIN outputs o ON o.code=d.code AND o.dest=d.dest WHERE d.path=?""",(name,))
        for code,dest,raw in rows:
            linked.add(name)
            item = json.loads(raw)
            if name in roles and roles[name]!=item["category"]:
                raise ValueError(f"Não se pode redirecionar um recurso já vinculado: {name}")
            if name not in changed:
                continue
            if all(s in found for s in dependencies(item)):
                groups[code][dest] = item
            else:
                retained[code].append(dest)
    used = {code.casefold() for code, in db.execute("SELECT code FROM packs")} | set(reserved)
    slots = {}
    for code,role,num,count in db.execute("""SELECT b.code,b.role,b.ordinal,count(o.dest) FROM batches b
            JOIN outputs o ON o.code=b.code GROUP BY b.code ORDER BY b.ordinal"""):
        slots[role] = [code,num,count]
    # Inclui também as origens que a publicação inicial deixou sem destino.
    pending = dict(db.execute("""SELECT s.path,COALESCE(p.reason,'Sem vínculo na base importada')
           FROM sources s LEFT JOIN pending p USING(path)
           WHERE s.active=1 AND NOT EXISTS (SELECT 1 FROM deps d WHERE d.path=s.path)
           ORDER BY s.path"""))
    for name in delta["removed"]:
        pending.pop(name,None)
    for path in claimed:
        pending.pop(path,None)
    candidates = ((changed | roles.keys()) & found.keys()) - linked - claimed
    planned = []
    for name in sorted(candidates):
        if name.lower().endswith(".webm"):
            role,reason = None,"Animação pendente de revisão"
        elif name in roles:
            role,reason = roles[name],""
        else:
            role,reason = suggest(root,name)
        if not role:
            unassigned[name] = pending[name] = reason
            continue
        pending.pop(name,None)
        planned.append([recipe(name,role)])
    for items in planned + native_items:
        role = items[0]["category"]
        if role not in slots or slots[role][2]+len(items)>BATCH_SIZE:
            num = slots[role][1]+1 if role in slots else 1
            while True:
                token = bytes.fromhex(key([namespace,role,num]))[:5]
                code = base64.b32encode(token).decode()
                if code.casefold() not in used | {"fa30ddxy"}:
                    break
                num+=1
            used.add(code.casefold())
            slots[role]=[code,num,0]
            batches[code]=(role,num)
        code = slots[role][0]
        slots[role][2]+=len(items)
        for item in items:
            dest = item["destination"]
            if dest in groups[code]:
                raise ValueError(f"Colisão de destino em {dest}")
            additions[code][dest]=item
            groups[code][dest]=item
    return dict(delta=delta,jobs=dict(groups),additions=dict(additions),batches=batches,
                retained={k:sorted(set(v)) for k,v in retained.items()},pending=pending,
                review=unassigned)


def commit(db, revision, found, tasks, made, report):
    # Remoções são lógicas. Os vínculos ficam disponíveis para uma futura restauração.
    delta = tasks["delta"]
    with db:
        db.executemany("UPDATE sources SET active=0 WHERE path=?",[(n,) for n in delta["removed"]])
        db.executemany("""INSERT INTO sources VALUES(?,?,1) ON CONFLICT(path)
            DO UPDATE SET sha=excluded.sha,active=1""",
            [(n,found[n]) for n in delta["added"]+delta["modified"]])
        db.execute("DELETE FROM pending")
        db.executemany("INSERT INTO pending VALUES(?,?)",tasks["pending"].items())
        for code,result in made.items():
            db.execute("""INSERT INTO packs VALUES(?,?,?,?) ON CONFLICT(code) DO UPDATE
                SET file=excluded.file, sha=excluded.sha, stamp=excluded.stamp""",
                (code,result["file"],result["sha"],regular(Path(result["file"]))))
        for code,(role,num) in tasks["batches"].items():
            db.execute("INSERT INTO batches VALUES(?,?,?)",(code,role,num))
        for code,items in tasks["additions"].items():
            for item in items.values():
                attach(db,code,item)
        db.execute("INSERT INTO history VALUES(?,?,?)",
                   (revision,datetime.now(timezone.utc).isoformat(),encode(report)))
        db.execute("UPDATE meta SET value=? WHERE k='head'",(revision,))


def update(root,work,cli,namespace,*,profile="generic",seed=None,suggest=generic,
           apply=False,strict=False,roles=None,reserved=(),expected_plan=None):
    """Planifica ou confirma uma revisão privada. Nunca substitui os arquivos publicados."""
    if not re.fullmatch("[a-zA-Z0-9_-]{1,48}",namespace):
        raise ValueError("Identificador de biblioteca inválido")
    roles = roles or {}
    root,work,cli = Path(root).resolve(strict=True), Path(work).resolve(), Path(cli)
    with library(root,work,dict(profile=profile,namespace=namespace),seed) as db:
        parent = db.execute("SELECT value FROM meta WHERE k='head'").fetchone()[0]
        packs = current(db,strict)
        save(work/"current.json",dict(revision=parent,packs=packs))
        found,stamps,stats = scan.scan(db,root,work,strict)
        tasks = plan(db,root,namespace,found,suggest,roles,reserved)
        jobs,delta = tasks["jobs"],tasks["delta"]
        # Vincula a confirmação da interface à simulação, inclusive aos bytes alterados.
        signature = key([parent,strict,roles,delta,tasks["additions"],tasks["pending"],
                         {n:found[n] for n in delta["added"]+delta["modified"]}])
        if expected_plan is not None and expected_plan != signature:
            raise ValueError("A biblioteca ou as opções mudaram. Simule novamente antes de gerar.")
        affected = sorted(jobs.keys() | tasks["retained"].keys())
        summary = dict(parent=parent,signature=signature,**stats,**{k:len(v) for k,v in delta.items()},
                       affected=affected,rebuild=sorted(jobs),render=sum(map(len,jobs.values())),
                       retained=sum(map(len,tasks["retained"].values())),review=len(tasks["review"]),
                       pending_total=len(tasks["pending"]),unchanged=len(packs.keys()-jobs.keys()),
                       published=False)
        save(work/"plan.json",dict(summary=summary,**tasks))
        if not apply or not (any(delta.values()) or jobs):
            state = "planned" if not apply else "unchanged"
            progress(work,state,**summary)
            return dict(state=state,**summary)
        backend = dungeondraft.renderer_id(cli)
        made = {}
        for code,items in sorted(jobs.items()):
            progress(work,"building",pack=code,completed=len(made),total=len(jobs))
            try:
                result = dungeondraft.rebuild(root,work,cli,namespace,code,packs.get(code),
                    items,tasks["additions"].get(code,{}),found,backend)
            except Exception as exc:
                progress(work,"failed_pack",pack=code,error=repr(exc))
                raise
            made[code]=result
            progress(work,"verified",pack=code,sha=result["sha"],reused=result["reused"])
        if dict(scan.entries(root))!=stamps:
            raise ValueError("A biblioteca mudou durante a execução. Retome para recalcular as diferenças.")
        current(db)
        for code,result in made.items():
            if digest(Path(result["file"]))!=result["sha"]:
                raise ValueError(f"Resultado inválido: {code}")
            packs[code]=dict(file=result["file"],sha=result["sha"])
        revision = key([parent,delta,[(n,found[n]) for n in delta["added"]+delta["modified"]],
                        tasks["additions"],packs])[:24]
        report = dict(**summary,state="complete",revision=revision,results=made,
                      reused=sum(r["reused"] for r in made.values()))
        save(work/"history"/(revision+".json"),dict(report=report,plan=tasks,packs=packs))
        commit(db,revision,found,tasks,made,report)
        save(work/"current.json",dict(revision=revision,packs=packs))
        progress(work,"complete",revision=revision,rebuilt=len(made),reused=report["reused"])
        return report
