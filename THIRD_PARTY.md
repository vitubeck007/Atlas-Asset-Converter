# Third-party notices · Componentes de terceiros

**EN** — Atlas uses the following independent components. Their rights holders retain their rights. Their own terms govern these components, including any broader permissions. Keep original notices, conditions and disclaimers with permitted copies. Attribution does not imply endorsement. The source archive contains interface icons and notices. The portable edition additionally carries runtime binaries and the notices under `Licencas/`. Development tools installed separately are not part of the Atlas grant.

**PT** — Os titulares dos componentes abaixo conservam seus direitos. Valem os termos de cada componente, inclusive permissões mais amplas. Preserve os avisos, condições e isenções originais nas cópias autorizadas. Os créditos não implicam endosso. O código-fonte inclui ícones e avisos. A edição portátil também leva os binários de execução e suas licenças em `Licencas/`. Ferramentas de desenvolvimento instaladas separadamente seguem licenças próprias.

## Windows Setup / Instalador Windows

**EN** — Built with [Inno Setup 6.7.4](https://jrsoftware.org/), © 1997–2026 Jordan Russell, portions © 2000–2026 Martijn Laan. [Inno Setup license](https://github.com/jrsoftware/issrc/blob/is-6_7_4/license.txt). Setup includes the GoPackager CLI and interface icons listed below. The launcher uses Windows .NET Framework. Setup downloads the original distributions directly to your computer and keeps their notices. The table’s Python 3.12, Tcl/Tk 8.6, PyInstaller and `Licencas/` references apply to the separate portable build.

**PT** — Criado com o [Inno Setup 6.7.4](https://jrsoftware.org/), © 1997–2026 Jordan Russell, partes © 2000–2026 Martijn Laan. [Licença do Inno Setup](https://github.com/jrsoftware/issrc/blob/is-6_7_4/license.txt). O instalador inclui o GoPackager CLI e os ícones indicados abaixo. O iniciador usa o .NET Framework do Windows. O instalador baixa as distribuições originais diretamente para o computador e preserva seus avisos. As referências da tabela a Python 3.12, Tcl/Tk 8.6, PyInstaller e `Licencas/` correspondem à compilação portátil separada.

| Download | Installed notices / Avisos instalados |
|---|---|
| [CPython 3.14.11](https://docs.python.org/3.14/license.html), Tcl/Tk 9, Windows components / componentes Windows | `runtime/LICENSE.txt` |
| [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/) | `runtime/Lib/site-packages/pillow-13.0.0.dist-info/licenses/LICENSE` |
| [NumPy 2.3.5](https://pypi.org/project/numpy/2.3.5/) | `runtime/Lib/site-packages/numpy-2.3.5.dist-info/LICENSE.txt` |

## Shared components and portable build / Componentes comuns e compilação portátil

| Component / Componente | Use / Uso | Terms and notices / Termos e avisos |
|---|---|---|
| Lucide and Feather | SVG interface icons / Ícones da interface | ISC and MIT · [Lucide and Cole Bemis](atlas/LICENSE-Lucide.txt) |
| [Dungeondraft GoPackager](https://github.com/Ryex/Dungeondraft-GoPackager) v2.1.0+pre1 | Separate original CLI / Executável externo original | BSD-3-Clause · © 2022 Rachel Powers · [full text](licenses/GoPackager.txt) · [Go modules](licenses/MODULES.md) |
| [CPython](https://docs.python.org/3.12/license.html) 3.12.14 | Interpreter and standard library / Interpretador e biblioteca padrão | PSF and additional terms · `Licencas/Python.txt` |
| Tcl/Tk 8.6 | File picker / Seleção de pasta | [Tcl](licenses/runtime/Tcl.txt) · `Licencas/Tcl-Tk.txt` |
| Pillow 13.0.0 | Image codecs / Imagens | MIT-CMU · `Licencas/Pillow/` includes codec notices / inclui avisos dos codecs |
| NumPy 2.3.5 | Image processing / Processamento | BSD-3-Clause · `Licencas/numpy/` includes OpenBLAS, LAPACK and GCC runtime exception / inclui bibliotecas e exceção de execução do GCC |
| PyInstaller 6.22.3 | Build, embedded loader and hooks / Compilação, carregador e auxiliares | [GPL-2.0-or-later with bootloader exception, Apache-2.0 for applicable hooks](licenses/runtime/pyinstaller.txt) |
| charset-normalizer 3.5.2 · typing_extensions 4.16.0 | Python modules / Módulos Python | [MIT](licenses/runtime/charset_normalizer.txt) · [PSF](licenses/runtime/typing_extensions.txt) |
| SQLite · OpenSSL 3.5.8 · Expat · zlib | Embedded libraries / Bibliotecas incluídas | [Public domain](https://sqlite.org/copyright.html) · [Apache-2.0](licenses/runtime/OpenSSL.txt) · [MIT](licenses/runtime/Expat.txt) · [zlib](licenses/runtime/zlib.txt) |
| libffi · libmpdec · liblzma · Unicode | Supporting libraries and data / Bibliotecas e dados de apoio | [MIT](licenses/runtime/libffi.txt) · [BSD](licenses/runtime/libmpdec.txt) · [0BSD](licenses/runtime/XZ.txt) · [Unicode](licenses/runtime/Unicode.txt) |

This software is based in part on the work of the Independent JPEG Group. Portions of this software are copyright © The FreeType Project (www.freetype.org). All rights reserved. See the Pillow notices for the individual copyright years and further acknowledgments.

## Microsoft Windows components · Componentes do Windows

**EN** — The Windows build uses Microsoft Visual C++ and Universal CRT components. Use of Microsoft Distributable Code is subject to the applicable Microsoft terms and the Windows section of `Licencas/Python.txt`. For this code, preserve copyright, trademark and patent notices, do not imply Microsoft origin or endorsement or use its trademarks in program names, restrict distribution to Microsoft platforms and never include it in unlawful, malicious or deceptive programs. No independent redistribution right for Microsoft code is granted by Atlas. [Microsoft distribution terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-180)

**PT** — A compilação Windows usa componentes Microsoft Visual C++ e Universal CRT. O código redistribuível da Microsoft segue os termos aplicáveis da Microsoft e a seção Windows de `Licencas/Python.txt`. Para esse código, mantenha avisos de autoria, marcas e patentes, evite sugerir origem ou endosso da Microsoft ou usar suas marcas em nomes de programas, limite a distribuição às plataformas Microsoft e exclua programas ilícitos, maliciosos ou enganosos. O Atlas não concede direito autônomo de redistribuir esse código. [Condições da Microsoft](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-180)
