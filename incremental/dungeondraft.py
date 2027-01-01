"""Reconstrói um pacote em área privada. Nenhuma regra de nomes de biblioteca."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from PIL import Image, __version__ as pillow

from fa import packager, transform, validator, v2_grid
from . import native
from .store import dependencies, digest, key, save, regular


def renderer_id(cli):
    if getattr(sys,"frozen",False):
        sources = json.loads(Path(__file__).with_name("renderer_sources.json").read_text(encoding="utf-8"))
    else:
        sources = [digest(Path(file)) for file in
                   (__file__,transform.__file__,v2_grid.__file__,packager.__file__,validator.__file__,native.__file__)]
    return key([pillow,digest(cli),*sources])


def render(root, stage, item, add_metadata=False):
    """Usa as receitas gravadas sem reclassificar recursos de mapas antigos."""
    if item["operation"]=="native":
        return native.render(root,stage,item,add_metadata=add_metadata)
    item = dict(item)
    item.pop("metadata",None)  # metadados nativos são preservados do pacote anterior
    op = item["operation"]
    if "grid_size" in item:
        if item["grid_size"]!=1024:
            raise ValueError("Malha de piso desconhecida")
        return v2_grid.render(root,stage,item)
    if op not in ("layers","framed_256"):
        return transform.transform(root,stage,item)
    target = transform._within(stage,item["destination"])
    target.parent.mkdir(parents=True,exist_ok=True)
    if op=="framed_256":
        layers = [transform._render(transform._within(root,i["source"]),
                  dict(operation="portal_256",category="portals")) for i in (item["frame"],item)]
    else:
        layers = []
        for layer in item["layers"]:
            with Image.open(transform._within(root,layer)) as im:
                if im.mode!="RGBA" or list(im.size)!=item["size"]:
                    raise ValueError(f"Camada incompatível: {layer}")
                layers.append(im.copy())
    merged = layers[0]
    for layer in layers[1:]:
        merged.alpha_composite(layer)
    with target.open("xb") as stream:
        merged.save(stream,"WEBP",lossless=True,exact=True)


def restore(file, code, stage, replace):
    """Mantém texturas retiradas da origem e referências de todos os mapas."""
    prefix = "res://packs/"+code+"/"
    index = validator.read_index(file)
    skip = set(replace) | {validator.thumbnail_path(code,d) for d in replace}
    with file.open("rb") as f:
        for path,entry in index.items():
            if path=="res://packs/"+code+".json":
                continue
            if not path.startswith(prefix):
                raise ValueError(f"Entrada de outro pacote: {path}")
            name = path[len(prefix):]
            if name in skip:
                continue
            dest = transform._within(stage,name)
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as out:
                out.write(validator._payload(f,entry,path))
    return set(index)


def rebuild(root, work, cli, namespace, code, previous, items, added, hashes, backend):
    inputs = sorted({s for item in items.values() for s in dependencies(item)})
    signature = key([backend,namespace,code,previous and previous["sha"],items,
                     sorted(added),{s:hashes[s] for s in inputs}])
    cache = work/"packages"/signature
    filename = code+".dungeondraft_pack"
    reused = cache.exists()
    if not reused:
        cache.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=work,prefix="job-") as tmp:
            stage,copy,out = (Path(tmp)/k for k in ("stage","src","out"))
            stage.mkdir()
            copy.mkdir()
            prior = set()
            if previous:
                file = Path(previous["file"])
                if digest(file)!=previous["sha"]:
                    raise ValueError(f"Pacote anterior alterado: {file}")
                prior = restore(file,code,stage,items)
            else:
                role = next(iter(items.values()))["category"]
                save(stage/"pack.json",dict(id=code,name=f"{namespace} - {role} - {code}",version="1",
                     author=namespace,allow_3rd_party_mapping_software_to_read=False))
                save(stage/validator.TAGS,dict(tags={},sets={}))
            objects = sorted(d for d in added if d.startswith("textures/objects/"))
            if objects:
                tagfile = stage/validator.TAGS
                tags = json.loads(tagfile.read_text(encoding="utf-8-sig"))
                tags["tags"][namespace] = sorted(set(tags["tags"].get(namespace,[])) | set(objects))
                tags["sets"][namespace] = [namespace]
                save(tagfile,tags)
            # Congelar os bytes efetivamente usados, inclusive molduras e camadas compartilhadas.
            for source in inputs:
                origin = transform._within(root,source)
                regular(origin)
                dest = transform._within(copy,source)
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(origin,dest)
                if digest(dest)!=hashes[source]:
                    raise ValueError(f"A origem mudou durante o lote: {source}")
            for dest,item in sorted(items.items()):
                try:
                    render(copy,stage,item,add_metadata=dest in added)
                except Exception as exc:
                    raise ValueError(f"{code}/{dest} ({dependencies(item)}): {exc}") from exc
            result = packager.pack(stage,out/filename,cli)
            if (result["id"]!=code or result["entries"]!=result["verified_payloads"]
                    or result["textures"]!=result["thumbnails"]
                    or prior-set(validator.read_index(out/filename))):
                raise ValueError(f"Perda de referências em {code}")
            save(out/"result.json",dict(signature=signature,id=code,sha=result["sha256"],
                 textures=result["textures"],entries=result["entries"],rendered=len(items)))
            out.rename(cache)
    result = json.loads((cache/"result.json").read_text(encoding="utf8"))
    file = cache/filename
    if result["signature"]!=signature or result["id"]!=code or digest(file)!=result["sha"]:
        raise ValueError(f"Cache de pacote divergente: {file}")
    return dict(**result,file=str(file),reused=reused)
