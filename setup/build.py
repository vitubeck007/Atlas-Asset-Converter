"""Build the Atlas per-user installer using a private staging directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CLI_HASH = "ebc10902676fe5a38cdc9f02eb72ebf9235088459b7922bae13949366746a2b0"
INTRO = {
    "en": """Atlas Asset Converter 0.5

Installation downloads Python 3.14.11, Pillow 13.0.0 and NumPy 2.3.5 directly from Python.org and PyPI. The servers receive ordinary download requests, including your IP address. Setup verifies each download and installs the packages for your Windows account. These libraries have their own licenses. GoPackager and the icons are included under separate terms.

By proceeding you accept the Atlas license below and agree to respect the applicable third-party conditions. For Microsoft Distributable Code, preserve all copyright, trademark and patent notices, use it only on Microsoft platforms, never suggest Microsoft endorsement or use its trademarks in application names, and never include it in malicious, deceptive or unlawful programs. This agreement grants no separate permission to redistribute that code.

Python terms: https://docs.python.org/3.14/license.html
Pillow: https://pypi.org/project/pillow/13.0.0/
NumPy: https://pypi.org/project/numpy/2.3.5/""",
    "ptBR": """Atlas Asset Converter 0.5

A instalação baixa Python 3.14.11, Pillow 13.0.0 e NumPy 2.3.5 diretamente do Python.org e do PyPI. Esses servidores recebem dados normais de download, incluindo seu endereço IP. O instalador verifica os arquivos e instala os pacotes para sua conta do Windows. As bibliotecas têm licenças próprias. O GoPackager e os ícones acompanham o Atlas sob termos específicos.

Ao prosseguir, você aceita a licença do Atlas abaixo e concorda em respeitar as condições aplicáveis de terceiros. Para o código redistribuível da Microsoft, preserve os avisos de autoria, marcas e patentes, use somente em plataformas Microsoft, evite sugerir endosso ou usar marcas da Microsoft nos nomes de aplicativos e jamais inclua esse código em programas maliciosos, enganosos ou ilícitos. Este acordo não concede autorização independente para redistribuir esse código.

Termos do Python em https://docs.python.org/3.14/license.html
Pillow em https://pypi.org/project/pillow/13.0.0/
NumPy em https://pypi.org/project/numpy/2.3.5/"""
}


def prepare(work, cli):
    if hashlib.sha256(cli.read_bytes()).hexdigest() != CLI_HASH:
        raise ValueError("Unexpected GoPackager CLI")
    payload = work / "payload"
    files = (HERE / "payload.txt").read_text("utf8").splitlines()
    inventory = json.loads((ROOT / "examples/Inventario.json").read_text("utf8"))
    images = {entry["caminho"]: entry["sha256"] for item in inventory for entry in item["arquivos"]}
    if len(inventory) != 22 or len(images) != 34 or len({i["ferramenta"] for i in inventory}) != 11:
        raise ValueError("Incomplete examples")
    for path, digest in images.items():
        file = ROOT / "examples" / path
        if not file.resolve().is_relative_to(ROOT / "examples/Amostras") or file.suffix != ".png":
            raise ValueError(path)
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError("Changed example: " + path)
        files.append(file.relative_to(ROOT).as_posix())
    for name in files:
        source = ROOT / name
        if not source.resolve().is_relative_to(ROOT) or Path(name).anchor or ".." in Path(name).parts:
            raise ValueError(name)
        (payload / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, payload / name)
    tools = payload / "tools/v2.1.0+pre1"
    tools.mkdir(parents=True)
    shutil.copyfile(cli, tools / "dungeondraft-packager-cli.exe")
    shutil.copyfile(ROOT / "licenses/GoPackager.txt", tools / "LICENSE.md")
    shutil.copyfile(HERE / "start_atlas.py", payload / "start_atlas.py")
    for file in ("Atlas.iss", "Atlas.cs", "Prepare.cs", "dependencies.tsv", "check_runtime.py"):
        shutil.copyfile(HERE / file, work / file)
    shutil.copyfile(ROOT / "atlas/Atlas.png", work / "Atlas.png")
    with Image.open(work / "Atlas.png") as icon:
        icon.save(work / "Atlas.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
        banner = Image.new("RGB", (656, 1256), icon.convert("RGB").getpixel((0, 0)))
        banner.paste(icon.resize((656, 656), Image.Resampling.LANCZOS), (0, 300))
        banner.save(work / "Atlas-banner.png")
    license_text = (ROOT / "LICENSE").read_text("utf-8")
    english, portuguese = license_text.split("\nPORTUGUÊS\n")
    for language, body in (("en", english), ("ptBR", portuguese)):
        legal = INTRO[language] + "\n\n" + body.strip() + "\n\n"
        legal += (ROOT / "licenses/GoPackager.txt").read_text("utf-8")
        legal += "\n\n" + (ROOT / "atlas/LICENSE-Lucide.txt").read_text("utf-8")
        (work / ("terms-" + language + ".txt")).write_text(legal, encoding="utf-8-sig")
    downloads = []
    for line in (HERE / "dependencies.tsv").read_text("utf-8").splitlines():
        _, digest, url = line.split("\t")
        source = urlparse(url)
        if source.scheme != "https" or source.hostname not in ("www.python.org", "files.pythonhosted.org"):
            raise ValueError(url)
        if len(bytes.fromhex(digest)) != 32 or "'" in url:
            raise ValueError("Invalid dependency manifest")
        downloads.append(f"Downloads.Add('{url}', '{Path(source.path).name}', '{digest}');")
    (work / "downloads.iss").write_text("\n".join(downloads) + "\n", encoding="ascii")


def build():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iscc", required=True, type=Path)
    parser.add_argument("--cli", type=Path, default=ROOT / "tools/v2.1.0+pre1/dungeondraft-packager-cli.exe")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--trial", action="store_true", help="Skip app registration and shortcut creation")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    iscc = args.iscc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="atlas-") as folder:
        work = Path(folder)
        prepare(work, args.cli)
        compile_cs = [str(csc), "/nologo", "/optimize+", "/platform:x64", "/codepage:65001"]
        subprocess.run(compile_cs + ["/win32icon:Atlas.ico", "/out:payload/Atlas.exe",
                                     "/r:System.Windows.Forms.dll", "Atlas.cs"], cwd=work, check=True)
        subprocess.run(compile_cs + ["/resource:dependencies.tsv,dependencies",
                                    "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
                                    "Prepare.cs"], cwd=work, check=True)
        subprocess.run([str(iscc), "/Q"] + (["/DTrial"] if args.trial else []) + ["Atlas.iss"],
                       cwd=work, check=True)
        exe, = (work / "output").glob("*.exe")
        target = args.output / exe.name
        shutil.copyfile(exe, target)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        target.with_suffix(".exe.sha256").write_text(f"{digest}  {target.name}\n", encoding="ascii")
        print(target, digest)


if __name__ == "__main__":
    build()
