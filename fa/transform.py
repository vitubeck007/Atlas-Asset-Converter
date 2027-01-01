"""Transformações de imagens para os pacotes do Atlas."""

import json
import shutil
from pathlib import Path

from PIL import Image


def _within(root: Path, relative: str) -> Path:
    if not relative or "\\" in relative or ":" in relative:
        raise ValueError(f"Caminho inválido: {relative!r}")
    if any(part in {"", ".", ".."} or part.endswith((" ", ".")) for part in relative.split("/")):
        raise ValueError(f"Segmento inválido: {relative!r}")
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Caminho fora da raiz: {relative!r}")
    return path


def _render(source: Path | None, item: dict) -> Image.Image:
    operation = item["operation"]
    if operation == "radial":
        if source is not None or item["category"] != "lights":
            raise ValueError("A máscara de controle não aceita imagem de origem.")
        # Gradiente circular, com intensidade zero desde a borda do círculo.
        falloff = [max(0, 255 - round(distance * 2 ** 0.5)) for distance in range(256)]
        mask = Image.radial_gradient("L").point(falloff)
        return mask.resize((1024, 1024), Image.Resampling.BILINEAR).convert("RGB")

    if source is None:
        raise ValueError("A transformação exige imagem de origem.")
    with Image.open(source) as image:
        image.load()
        if "crop" in item:
            left, top, right, bottom = item["crop"]
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
                raise ValueError(f"Recorte fora da imagem: {source}")
            image = image.crop((left, top, right, bottom))

        if operation == "rgba":
            return image.convert("RGBA")
        if operation == "crop_alpha":
            if "A" not in image.getbands():
                raise ValueError(f"Faixa sem canal alfa: {source}")
            bounds = image.getchannel("A").getbbox()
            if not bounds:
                raise ValueError(f"Faixa totalmente transparente: {source}")
            return image.crop(bounds)
        if operation == "portal_256":
            if item["category"] != "portals" or image.size != (200, 200) or image.mode != "RGBA":
                raise ValueError(f"Portal fora da receita de um quadrado: {source}")
            return image.resize((256, 256), Image.Resampling.LANCZOS)
        if operation in {"png", "webp"}:
            return image.copy()
        raise ValueError(f"Operação desconhecida: {operation}")


def _metadata(item: dict) -> tuple[str, dict]:
    suffix = {"walls": "wall", "tilesets": "tileset"}[item["category"]]
    stem = Path(item["destination"]).stem
    relative = f"data/{item['category']}/{stem}.dungeondraft_{suffix}"
    return relative, {**item["metadata"], "path": item["destination"]}


def transform(source_root: Path, staging: Path, item: dict) -> list[str]:
    """Cria exclusivamente arquivos novos e devolve seus caminhos relativos ao pack."""
    root = Path(source_root).resolve(strict=True)
    stage = Path(staging).resolve()
    if stage.is_relative_to(root) or root.is_relative_to(stage):
        raise ValueError("O staging deve estar separado da origem.")

    source = _within(root, item["source"]) if item["source"] is not None else None
    relative = item["destination"]
    if not relative.startswith(f"textures/{item['category']}/"):
        raise ValueError(f"Destino não corresponde à categoria: {relative}")
    destination = _within(stage, relative)
    operation = item["operation"]
    if operation == "copy":
        if source is None or source.suffix.lower() != destination.suffix.lower() or "crop" in item:
            raise ValueError(f"Cópia incompatível: {relative}")
    else:
        expected = ".webp" if operation in {"webp", "portal_256"} else ".png"
        if destination.suffix.lower() != expected:
            raise ValueError(f"Extensão incompatível com a operação: {relative}")

    created = []
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as output:
            created.append(destination)
            if operation == "copy":
                with source.open("rb") as original:
                    shutil.copyfileobj(original, output)
            else:
                with _render(source, item) as rendered:
                    if destination.suffix.lower() == ".webp":
                        rendered.save(output, "WEBP", lossless=True, exact=True)
                    else:
                        rendered.save(output, "PNG")

        if "metadata" in item:
            name, data = _metadata(item)
            metadata = _within(stage, name)
            metadata.parent.mkdir(parents=True, exist_ok=True)
            with metadata.open("x", encoding="utf-8", newline="\n") as output:
                created.append(metadata)
                json.dump(data, output, indent=2, ensure_ascii=False)
        return [path.relative_to(stage).as_posix() for path in created]
    except BaseException:
        # Só os arquivos desta tentativa, abertos com criação exclusiva.
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise
