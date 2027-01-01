"""GoPackager CLI sobre uma cópia descartável, com publicação exclusiva."""

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .validator import _staging, validate


def _run(cli: Path, *args: str | Path) -> dict:
    start = time.monotonic()
    result = subprocess.run(
        [cli, *args, "--no-progress"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    # A versão 2.1.0+pre1 ainda escreve a barra de leitura em stderr.
    if result.returncode:
        raise RuntimeError(
            f"GoPackager {args[0]} falhou ({result.returncode})\n"
            f"{result.stdout[-2048:]}\n{result.stderr[-4096:]}"
        )
    return {
        "command": args[0],
        "seconds": round(time.monotonic() - start, 3),
        "returncode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr_tail": result.stderr[-1024:].strip(),
    }


def _publish(file: Path, output: Path) -> None:
    # Em Windows rename recusa substituir o destino. Em POSIX link fornece a
    # mesma garantia atômica. O temporário já fica no volume de destino.
    if os.name == "nt":
        file.rename(output)
    else:
        os.link(file, output)


def pack(source: Path, output: Path, cli: Path) -> dict:
    """Recebe exclusivamente o staging preparado e um novo nome de saída.

    A CLI pode regenerar thumbnails, por isso só é invocada numa cópia.
    Acrescenta ao staging apenas miniaturas ausentes, sem substituir arquivos.
    """
    source = source.resolve(strict=True)
    cli = cli.resolve(strict=True)
    if output.suffix != ".dungeondraft_pack":
        raise ValueError(f"Extensão de pacote inválida ({output})")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if output.resolve().is_relative_to(source):
        raise ValueError("O destino precisa estar fora do staging")
    _, original = _staging(source, require_thumbnails=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".fa-") as temporary:
        work = Path(temporary).resolve()
        copy = work / "in"
        destination = work / "out"
        destination.mkdir()
        shutil.copytree(source, copy)
        generated = _run(cli, "generate", "thumbnails", copy)
        _, prepared = _staging(copy)
        for name, digest in original.items():
            if prepared.get(name) != digest:
                raise ValueError(f"A geração de miniaturas alterou {name}")
        added = prepared.keys() - original.keys()
        if any(not path.startswith("thumbnails/") for path in added):
            raise ValueError("A CLI criou arquivos inesperados")
        packed = _run(cli, "pack", copy, destination)
        candidates = list(destination.glob("*.dungeondraft_pack"))
        if len(candidates) != 1:
            raise ValueError(f"Esperado um pacote da CLI, encontrados {len(candidates)}")
        with tempfile.TemporaryDirectory(dir=source.parent, prefix=".fa-minis-") as folder:
            for path in sorted(added):
                target = source / path
                target.parent.mkdir(exist_ok=True)
                new = Path(folder) / target.name
                shutil.copyfile(copy / path, new)
                _publish(new, target)
        result = validate(source, candidates[0])
        _publish(candidates[0], output)
    result["gopackager"] = [generated, packed]
    return result
