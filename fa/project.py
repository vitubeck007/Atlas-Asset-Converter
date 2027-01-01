"""Caminhos da aplicação e dos dados locais.""" 
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Atlas Dungeondraft"
LOCAL = Path(os.environ.get("ATLAS_DATA_DIR") or DEFAULT_DATA).expanduser().resolve()
CLI = ROOT / "tools/v2.1.0+pre1/dungeondraft-packager-cli.exe"


def safe(path):
    """Rejeita redirecionamentos nas pastas de trabalho, inclusive junções do Windows."""
    path = Path(path).absolute()
    root = LOCAL.absolute()
    if not path.is_relative_to(root) or ".." in path.parts:
        raise ValueError("Destino fora de local")
    for part in (path,*path.parents):
        if part.is_symlink() or (part.exists() and getattr(part.lstat(),"st_file_attributes",0)&1024):
            raise ValueError(f"Destino redirecionado: {part}")
        if part==root:
            break
    return path


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
