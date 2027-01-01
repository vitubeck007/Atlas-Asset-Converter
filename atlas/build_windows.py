"""Empacota Atlas para Windows em uma nova pasta de trabalho."""
from datetime import datetime
from importlib.metadata import distribution
import json
from pathlib import Path
import shutil
import sys
from tempfile import mkdtemp
import tkinter

import PyInstaller.__main__

from fa import packager, project, transform, validator, v2_grid
from incremental import dungeondraft, native, store


def build(work=None):
    root = project.ROOT
    work = work or root / "build"
    work.mkdir(parents=True, exist_ok=True)
    output = Path(mkdtemp(prefix=datetime.now().strftime("build-%Y%m%d-%H%M%S-"), dir=work))
    print(f"Pasta da compilação: {output}", flush=True)
    signature = output / "renderer_sources.json"
    modules = (dungeondraft, transform, v2_grid, packager, validator, native)
    signature.write_text(json.dumps([store.digest(Path(m.__file__)) for m in modules]), encoding="utf-8")

    data = [(signature, "incremental")]
    for name in ("index.html", "i18n.js", "app.js", "theme.css", "icons.svg"):
        data.append((root / "atlas" / "web" / name, "atlas/web"))
    tool_folder = project.CLI.parent.relative_to(root).as_posix()
    data.append((project.CLI.parent / "LICENSE.md", tool_folder))
    args = [
        str(root / "atlas" / "launch.py"), "--name", "Atlas", "--onedir",
        "--icon", str(root / "atlas" / "Atlas.png"),
        "--console", "--noupx", "--paths", str(root), "--distpath", str(output / "dist"),
        "--workpath", str(output / "work"), "--specpath", str(output),
        "--add-binary", f"{project.CLI}:{tool_folder}",
    ]
    for source, dest in data:
        args.extend(("--add-data", f"{source}:{dest}"))
    PyInstaller.__main__.run(args)

    app = output / "dist" / "Atlas"
    notices = app / "Licencas"
    notices.mkdir()
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", notices / "Python.txt")
    shutil.copyfile(root / "atlas" / "LICENSE-Lucide.txt", notices / "Lucide.txt")
    shutil.copyfile(project.CLI.parent / "LICENSE.md", notices / "GoPackager.txt")
    for package in ("Pillow", "numpy"):
        package_dir = notices / package
        for file in distribution(package).files:
            if file.name.casefold().startswith(("license", "copying", "notice")):
                dest = package_dir / file
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file.locate(), dest)
    tcl = Path(tkinter.Tcl().eval("info library"))
    # O runtime Windows inclui os termos de Tcl/Tk na cópia instalada com Tk.
    tk = tcl.with_name(tcl.name.replace("tcl", "tk", 1))
    shutil.copyfile(tk / "license.terms", notices / "Tcl-Tk.txt")
    print(f"Executável: {app / 'Atlas.exe'}", flush=True)


if __name__ == "__main__":
    build()
