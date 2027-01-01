# Local build · Compilação local

[English](../README.md) · [Português](../README.pt-BR.md)

## Windows x64

**EN** — Start in the extracted source directory containing `requirements.txt`. Use CPython 3.12 x64 with Tcl/Tk and the Python launcher. The reference environment used Python 3.12.14 on Windows 11. The source archive excludes binary tools. Download **Dungeondraft-GoPackager-Windows.zip** from the [upstream v2.1.0+pre1 release](https://github.com/Ryex/Dungeondraft-GoPackager/releases/tag/v2.1.0%2Bpre1). Extract only the two files below into the indicated directory. Keep the CLI filename and original notice. Compare SHA-256 before running. The CLI is a prerelease pinned for pack compatibility.

**PT** — Comece na pasta extraída que contém `requirements.txt`. Use CPython 3.12 x64 com Tcl/Tk e o iniciador Python. A referência usou Python 3.12.14 no Windows 11. O ZIP de código exclui ferramentas binárias. Baixe **Dungeondraft-GoPackager-Windows.zip** na [versão v2.1.0+pre1 do fornecedor](https://github.com/Ryex/Dungeondraft-GoPackager/releases/tag/v2.1.0%2Bpre1). Extraia apenas os dois arquivos abaixo para a pasta indicada. Mantenha o nome do executável e a licença original. Confira o SHA-256 antes de executar. A versão preliminar foi fixada por compatibilidade com os pacotes.

```text
tools/v2.1.0+pre1/dungeondraft-packager-cli.exe
tools/v2.1.0+pre1/LICENSE.md
```

| SHA-256 | File / Arquivo |
|---|---|
| `51496c404148a0897a68f1ea21240a6aba3a492ca3e10b45b65da1c2ee04dae8` | Dungeondraft-GoPackager-Windows.zip |
| `ebc10902676fe5a38cdc9f02eb72ebf9235088459b7922bae13949366746a2b0` | dungeondraft-packager-cli.exe |

## PowerShell · Run / Executar

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ".\tools\v2.1.0+pre1\dungeondraft-packager-cli.exe"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m atlas
```

## Windows Setup / Instalador Windows

**EN** — Use the source tree, Python environment and verified CLI above. Install [Inno Setup](https://jrsoftware.org/isdl.php) with Brazilian Portuguese support. The reference build uses 6.7.4 and the Windows .NET Framework 4.8 C# compiler. Adjust the compiler path if needed.

**PT** — Use o código-fonte, o ambiente Python e o CLI conferido acima. Instale o [Inno Setup](https://jrsoftware.org/isdl.php) com suporte a português brasileiro. A referência usa a versão 6.7.4 e o compilador C# do .NET Framework 4.8 do Windows. Ajuste o caminho do compilador se necessário.

```powershell
.\.venv\Scripts\python.exe setup\build.py --iscc "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
```

**EN** — Output is `dist/Atlas-v0.5-Setup.exe` and its SHA-256 file. The build uses `setup/payload.txt` and checks the example inventory. Setup downloads only the fixed releases in `setup/dependencies.tsv`, verifies their hashes and tests the runtime before installation. Keep the original archives on their hosts. A missing or changed file stops installation. Updating dependencies requires reviewing the archives and licenses and updating the checks. Use `--trial` with a disposable directory to test without shortcuts, automatic launch or registration in Installed apps.

**PT** — A saída é `dist/Atlas-v0.5-Setup.exe` e seu arquivo SHA-256. A compilação usa `setup/payload.txt` e confere o inventário de exemplos. O instalador baixa apenas as versões fixadas em `setup/dependencies.tsv`, verifica os hashes e testa o ambiente antes da instalação. Mantenha os arquivos originais nos servidores dos fornecedores. Um arquivo ausente ou alterado interrompe a instalação. Ao atualizar dependências, revise os arquivos, as licenças e as verificações. Use `--trial` com uma pasta descartável para testar sem atalhos, abertura automática ou registro em Aplicativos instalados.

## PowerShell · Tests and portable build / Testes e compilação portátil

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m atlas.build_windows
```

**EN** — Close the local session before testing. Use a fresh shell with `ATLAS_DATA_DIR` set to a dedicated writable folder for an isolated trial. Dependencies require internet access during setup. Additional build-environment packages can vary. The build prints the location of `build/build-*/dist/Atlas/Atlas.exe`. Keep the whole folder including `_internal` and `Licencas`. A local build is for your own use. It is not guaranteed byte-identical to a release.

**PT** — Encerre a sessão antes de testar. Para um ensaio isolado, use outra janela com `ATLAS_DATA_DIR` apontando para uma pasta exclusiva com permissão de gravação. A instalação das dependências exige internet. Dependências indiretas da compilação podem variar. O processo mostra o caminho de `build/build-*/dist/Atlas/Atlas.exe`. Mantenha a pasta inteira, inclusive `_internal` e `Licencas`. A compilação local é para uso próprio e pode diferir em bytes da versão publicada.

## Release packaging / Preparação pelo mantenedor

**EN** — An authorized publisher must clear redistribution of the runtime first. Include the entire build folder plus `LICENSE`, `CHANGELOG.md`, `PRIVACY.md`, `SECURITY.md`, `THIRD_PARTY.md`, `licenses/`, `atlas/LICENSE-Lucide.txt`, tool and rights guides and the example terms. Retain all upstream notices. Zip only this tree, verify all entries and generate SHA-256 separately. Never include the working directory, tests' temporary files or user packs.

**PT** — O responsável autorizado deve confirmar primeiro a redistribuição das bibliotecas. Inclua a pasta compilada inteira e os arquivos jurídicos acima, guias de ferramentas e direitos e termos dos exemplos. Preserve todos os avisos de terceiros. Compacte somente essa estrutura, confira as entradas e gere o SHA-256 separadamente. Exclua dados de trabalho, arquivos temporários dos testes e pacotes de usuários.
