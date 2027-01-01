"""Experimento isolado para o piso de pedra do mapa 6."""
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from . import transform


def render(root, stage, item):
    source = transform._within(Path(root).resolve(), item["source"])
    with transform._render(source, item) as crop:
        if crop.size != (800, 800) or item["category"] != "tilesets":
            raise ValueError("Recorte inesperado no teste de malha")
        # Duas pedras de 100 px por peça de 256 px.
        with TemporaryDirectory(dir=stage.parent) as tmp:
            crop.resize((1024, 1024), Image.Resampling.LANCZOS).save(Path(tmp)/"grid.png")
            recipe = dict(item, source="grid.png")
            del recipe["crop"]
            return transform.transform(Path(tmp), stage, recipe)
