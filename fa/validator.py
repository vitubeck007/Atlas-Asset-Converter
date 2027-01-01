"""Leitura independente de PCK v1 e verificação dos pacotes locais."""

import hashlib
import io
import json
import re
import struct
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Callable

from PIL import Image


@dataclass(frozen=True)
class Entry:
    offset: int
    size: int
    md5: bytes


def _read(stream: BinaryIO, count: int) -> bytes:
    data = stream.read(count)
    if len(data) != count:
        raise ValueError(f"PCK truncado na posição {stream.tell()}")
    return data


def _relative_path(path: str) -> None:
    if re.search(r'[\\:*?"<>|\x00-\x1f]', path):
        raise ValueError(f"Caractere inválido em {path!r}")
    for part in path.split("/"):
        if not part or part.endswith((".", " ")):
            raise ValueError(f"Segmento de caminho inválido em {path!r}")


def read_index(pack: Path) -> dict[str, Entry]:
    """Aceita padding e MD5 ausentes, mas exige offsets absolutos disjuntos."""
    size = pack.stat().st_size
    entries = {}
    names = set()
    with pack.open("rb") as stream:
        magic, version, count = struct.unpack("<4sI76xI", _read(stream, 88))
        if magic != b"GDPC" or version != 1 or not 0 < count <= (size - 88) // 37:
            raise ValueError(f"Cabeçalho PCK v1 inválido em {pack}")
        for _ in range(count):
            length, = struct.unpack("<I", _read(stream, 4))
            if not 0 < length <= 65536:
                raise ValueError(f"Comprimento de caminho inválido no PCK ({length})")
            path = _read(stream, length).rstrip(b"\0").decode("utf-8")
            if not path.startswith("res://"):
                raise ValueError(f"Caminho fora de res:// em {path!r}")
            _relative_path(path[6:])
            if path.casefold() in names:
                raise ValueError(f"Recurso repetido no PCK ({path})")
            names.add(path.casefold())
            entries[path] = Entry(*struct.unpack("<QQ16s", _read(stream, 32)))
        end = stream.tell()
        for path, entry in sorted(entries.items(), key=lambda pair: pair[1].offset):
            if entry.offset < end or entry.offset + entry.size > size:
                raise ValueError(f"Recurso sobreposto ou fora dos limites ({path})")
            end = entry.offset + entry.size
    return entries


def _payload(stream: BinaryIO, entry: Entry, name: str) -> bytes:
    stream.seek(entry.offset)
    data = _read(stream, entry.size)
    if any(entry.md5) and hashlib.md5(data).digest() != entry.md5:
        raise ValueError(f"MD5 de conteúdo divergente em {name}")
    return data


def _json(data: bytes, name: str) -> dict:
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Chave repetida em {name} ({key})")
            result[key] = value
        return result

    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(obj, dict):
        raise ValueError(f"Objeto JSON esperado em {name}")
    return obj


def thumbnail_path(pack_id: str, relative: str) -> str:
    resource = f"res://packs/{pack_id}/{relative}"
    return f"thumbnails/{hashlib.md5(resource.encode('utf-8')).hexdigest()}.png"


def _visible(name: str, data: bytes, strict: bool) -> bool:
    formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP", ".png": "PNG"}
    extension = PurePosixPath(name).suffix.lower()
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != formats.get(extension) or getattr(image, "is_animated", False):
                raise ValueError(f"Formato de imagem inválido em {name} ({image.format})")
            image.load()
            if strict and name.startswith("textures/lights/"):
                red, green, blue = image.convert("RGB").split()
                if image.width != image.height or not red == green == blue:
                    raise ValueError(f"Máscara de luz deve ser quadrada em cinza ({name})")
            if strict and name.startswith("textures/tilesets/simple/"):
                if image.width != image.height or image.width % 4:
                    raise ValueError(f"Tileset incompatível com subdivisão 4×4 ({name})")
            if "A" in image.getbands():
                return image.getchannel("A").getbbox() is not None
            if "transparency" in image.info:
                return image.convert("RGBA").getbbox() is not None
            return True
    except OSError as error:
        raise ValueError(f"Falha de decodificação em {name}") from error


def _check_tags(data: dict, objects: set[str], strict: bool) -> None:
    tags = data.get("tags")
    sets = data.get("sets")
    if not isinstance(tags, dict) or not isinstance(sets, dict):
        raise ValueError("Estrutura tags/sets ausente ou inválida")
    for mapping, choices in ((tags, objects), (sets, tags.keys())):
        for key, links in mapping.items():
            if not key.strip() or not isinstance(links, list):
                raise ValueError(f"Tag ou conjunto inválido ({key})")
            for link in links:
                if not isinstance(link, str) or link not in choices:
                    raise ValueError(f"Referência inválida em {key} ({link!r})")
    if strict:
        if any(name.casefold() == "colorable" for name in tags):
            raise ValueError("Colorable exige um experimento específico")
        tagged = {path for values in tags.values() for path in values}
        missing = objects - tagged
        if missing:
            raise ValueError(f"Objeto sem tag ({min(missing)})")


def _check_metadata(name: str, obj: dict, textures: set[str]) -> None:
    category = name.split("/")[1]
    path = obj.get("path")
    if not isinstance(path, str) or path not in textures or not path.startswith(f"textures/{category}/"):
        raise ValueError(f"Caminho de textura inválido em {name} ({path!r})")
    if not re.fullmatch("[0-9a-fA-F]{6}", str(obj.get("color", ""))):
        raise ValueError(f"Cor inválida em {name}")
    if category == "tilesets":
        if obj.get("type") not in ("normal", "custom_color") or not obj.get("name"):
            raise ValueError(f"Metadados de tileset inválidos em {name}")


def _check_layout(textures: set[str], strict: bool) -> None:
    components = {
        "roofs": {"edge.png", "hip.png", "ridge.png", "tiles.png"},
        "caves": {"floor.png", "wall.png"},
    }
    for path in textures:
        parts = path.split("/")
        kind = parts[1]
        if kind == "objects":
            continue
        if kind in components:
            if len(parts) != 4 or parts[-1] not in components[kind]:
                raise ValueError(f"Componente desconhecido ({path})")
            required = {f"textures/{kind}/{parts[2]}/{file}" for file in components[kind]}
            if not required <= textures:
                raise ValueError(f"Estilo incompleto ({path})")
        elif kind == "materials":
            match = re.fullmatch(r"(textures/materials/[^/]+)_(tile|border)\.png", path)
            if not match or not all(f"{match[1]}_{part}.png" in textures for part in ("tile", "border")):
                raise ValueError(f"Material inválido ou incompleto ({path})")
        elif kind in ("patterns", "tilesets"):
            folders = {"normal"} if kind == "patterns" else {"simple"}
            if not strict:
                folders.update({"colorable"} if kind == "patterns" else {"smart", "smart_double"})
            if len(parts) != 4 or parts[2] not in folders:
                raise ValueError(f"Layout sem validação específica ({path})")
        elif kind not in ("portals", "walls", "paths", "lights", "terrain") or len(parts) != 3:
            raise ValueError(f"Diretório de textura inesperado ({path})")
        elif kind == "walls" and path.endswith("_end.png") and path[:-8] + ".png" not in textures:
            raise ValueError(f"Terminação sem parede ({path})")


TAGS = "data/default.dungeondraft_tags"


def _contents(names: set[str], read: Callable[[str], bytes], *,
              strict: bool, require_thumbnails: bool = True) -> tuple[dict, dict]:
    if "pack.json" not in names or TAGS not in names:
        raise ValueError("Faltou pack.json ou data/default.dungeondraft_tags")
    info = _json(read("pack.json"), "pack.json")
    for field in ("name", "id", "author", "version"):
        if not isinstance(info.get(field), str) or not info[field].strip():
            raise ValueError(f"Campo inválido em pack.json ({field})")
    pack_id = info["id"]
    if strict:
        _relative_path(info["name"])
        if "/" in info["name"] or not re.fullmatch("[A-Za-z0-9]{8}", pack_id) or pack_id.lower() == "fa30ddxy":
            raise ValueError("Nome ou ID de pacote local inválido ou reservado")
        if info.get("custom_color_overrides"):
            raise ValueError("Conversões locais não habilitam recoloração automática")
    textures = {name for name in names if name.startswith("textures/")}
    if not textures:
        raise ValueError("Pacote sem texturas")
    _check_layout(textures, strict)
    objects = {name for name in textures if name.startswith("textures/objects/")}
    tags = _json(read(TAGS), TAGS)
    _check_tags(tags, objects, strict)
    thumbnails = {name for name in names if name.startswith("thumbnails/")}
    expected = {thumbnail_path(pack_id, path) for path in textures}
    missing = expected - thumbnails
    extra = thumbnails - expected
    if missing and require_thumbnails:
        raise ValueError(f"Faltam {len(missing)} miniaturas, incluindo {min(missing)}")
    if extra and strict:
        raise ValueError(f"Miniatura órfã ({min(extra)})")
    digests = {}
    invisible = []
    for path in sorted(names):
        data = read(path)
        digests[path] = hashlib.sha256(data).digest()
        if path in textures or path in thumbnails or path == "preview.png":
            if not _visible(path, data, strict):
                if strict:
                    raise ValueError(f"Imagem totalmente transparente em {path}")
                invisible.append(path)
        elif re.fullmatch(r"data/(walls/[^/]+\.dungeondraft_wall|tilesets/[^/]+\.dungeondraft_tileset)", path):
            _check_metadata(path, _json(data, path), textures)
        elif path not in ("pack.json", TAGS):
            raise ValueError(f"Arquivo inesperado no pacote ({path})")
    return {
        "id": pack_id, "name": info["name"], "textures": len(textures),
        "categories": dict(Counter(name.split("/")[1] for name in textures)),
        "thumbnails": len(thumbnails), "extra_thumbnails": len(extra),
        "missing_thumbnails": len(missing),
        "transparent_images": invisible,
        "tags": len(tags["tags"]), "sets": len(tags["sets"]),
    }, digests


def inspect_pack(pack: Path, detailed: bool = False, *, require_thumbnails: bool = True) -> dict:
    """Inspeção de referência sem extrair arquivos nem exigir regras locais de ID."""
    index = read_index(pack)
    manifests = [name for name in index if re.fullmatch(r"res://packs/[^/]+\.json", name)]
    if len(manifests) != 1:
        raise ValueError(f"Esperado um único manifesto externo em {pack}")
    manifest = manifests[0]
    with pack.open("rb") as stream:
        raw = _payload(stream, index[manifest], manifest)
        info = _json(raw, manifest)
        pack_id = info.get("id")
        if manifest != f"res://packs/{pack_id}.json":
            raise ValueError(f"ID diferente do caminho do manifesto ({manifest})")
        result = {"id": pack_id, "name": info.get("name"), "entries": len(index)}
        if detailed:
            prefix = f"res://packs/{pack_id}/"
            names = {name[len(prefix):] for name in index if name.startswith(prefix)}
            if len(names) != len(index) - 1:
                raise ValueError("Entrada fora da raiz do pacote")

            def read(relative: str) -> bytes:
                return _payload(stream, index[prefix + relative], relative)

            summary, hashes = _contents(names, read, strict=False, require_thumbnails=require_thumbnails)
            if hashes["pack.json"] != hashlib.sha256(raw).digest():
                raise ValueError("Manifestos interno e externo divergentes")
            result.update(summary)
            result["nonzero_md5"] = sum(any(entry.md5) for entry in index.values())
    return result


def _staging(source: Path, require_thumbnails: bool = True) -> tuple[dict, dict]:
    files = set()
    seen = set()
    for file in source.rglob("*"):
        if file.is_symlink() or getattr(file, "is_junction", lambda: False)():
            raise ValueError(f"Link proibido no staging ({file})")
        if file.is_file():
            name = file.relative_to(source).as_posix()
            _relative_path(name)
            if name.casefold() in seen:
                raise ValueError(f"Caminho duplicado ({name})")
            seen.add(name.casefold())
            files.add(name)
    return _contents(files, lambda name: (source / name).read_bytes(),
                     strict=True, require_thumbnails=require_thumbnails)


def validate(source: Path, pack: Path | None = None) -> dict:
    """Decodifica os originais de staging e confere cada byte publicado por SHA-256."""
    summary, hashes = _staging(source)
    if pack is not None:
        pack_id = summary["id"]
        expected = {f"res://packs/{pack_id}/{path}": digest for path, digest in hashes.items()}
        expected[f"res://packs/{pack_id}.json"] = hashes["pack.json"]
        index = read_index(pack)
        differences = index.keys() ^ expected.keys()
        if differences:
            raise ValueError(f"Lista de recursos divergente ({min(differences)})")
        with pack.open("rb") as stream:
            for name, entry in sorted(index.items(), key=lambda pair: pair[1].offset):
                if hashlib.sha256(_payload(stream, entry, name)).digest() != expected[name]:
                    raise ValueError(f"SHA-256 divergente em {name}")
            stream.seek(0)
            summary["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        summary["entries"] = len(index)
        summary["verified_payloads"] = len(index)
        summary["nonzero_md5"] = sum(any(entry.md5) for entry in index.values())
    return summary
