# Atlas 0.5 for Dungeondraft

[![Support on Ko-fi](.github/kofi.svg)](https://ko-fi.com/vitubeck256) · [Pix](#pix)

[Português do Brasil](README.pt-BR.md) · [Tool reference](docs/TOOLS.md) · [Release notes](CHANGELOG.md)

Atlas turns image folders into local `.dungeondraft_pack` files. Review the proposed tools, link multi-image styles and simulate changes before rebuilding affected packs. Conversion, thumbnail generation with GoPackager and export checks run on your PC.

**11 tools** — objects, paths, patterns, terrain, simple floors, walls, doors and windows, roofs, materials, caves and lights.

## Getting started on Windows x64

Use Windows 10 build 19041 or later, or Windows 11 x64, with .NET Framework 4.8 and a modern browser. Allow about 600 MB free during installation and additional space for your libraries and revisions. Dungeondraft is required to use packs in the editor. [Building from source](docs/BUILD.md) is optional.

**[Download Atlas for Windows x64](https://github.com/vitubeck007/Atlas-Asset-Converter/releases/download/v0.5/Atlas-v0.5-Setup.exe)**

Only the .exe is needed. The optional .sha256 file lets you check the download.

> **Windows SmartScreen notice** — Setup and Atlas.exe are unsigned. Windows may show “Unknown publisher” or block execution. Use only the [official v0.5 release](https://github.com/vitubeck007/Atlas-Asset-Converter/releases/tag/v0.5). Stop if the SHA-256 differs or your antivirus detects a threat. Keep Windows protections enabled.

1. Open the installer, choose a language and review the terms. Setup downloads about 54 MB for your Windows account. Start **Atlas** from the Start menu and keep the session window open.
2. Choose **Add library**, pick an image folder and select **Add and simulate**. In **Review**, open a primary image, choose a tool and check linked components before saving the draft.
3. Select **Simulate changes** to preview changes. Check pending items and texture counts. **Build private revision** builds affected packs. Unresolved items may be left out.
4. Under **Packs**, select the packs, then choose **Export selection** and **Export copies**. Point Dungeondraft's **Assets** folder to the exported packs and enable them for the map. Keep one revision per ID and back up earlier packs before replacing them.
5. End the session with the power button in **Local session**. After an interruption, reopen Atlas, check **Activity** and simulate the same library to reuse completed packs.

Setup and the source archive include [34 PNGs for 22 examples](examples/Amostras). Copy `examples/Amostras` to your own folder before editing. Keep the [preview](examples/Previa.png) outside the input library. Moving and registering a library again can change IDs.

Conversion works offline. To repair the installation, close Atlas and rerun Setup in the same directory with internet access. Uninstall through Windows **Installed apps**. Setup can replace the bundled examples. Uninstall removes them and leaves your [working data](PRIVACY.md) and separate exports intact.

## Inside Atlas

![Atlas collection showing the Copper and Jade examples, with the lantern selected](docs/images/collection.png)

<details>
<summary>See how three trim images connect to a roof style</summary>

![Roof editor showing the eave, ridge and hip images](docs/images/roof-components.png)

</details>

## Questions and feedback

[Report a bug](https://github.com/vitubeck007/Atlas-Asset-Converter/issues/new?template=bug-en.yml) · [Ask a question](https://github.com/vitubeck007/Atlas-Asset-Converter/discussions/categories/q-a) · [Suggest an idea](https://github.com/vitubeck007/Atlas-Asset-Converter/discussions/categories/ideas) · [Share your work](https://github.com/vitubeck007/Atlas-Asset-Converter/discussions/categories/show-and-tell)

## Pix

Support is optional. Check the recipient in your banking app before confirming a donation.

```text
882d24a1-5abc-48a2-b870-6e34af36dcca
```

## Limits and rights

Static PNG, WebP, JPG and JPEG images are supported. WebM remains pending. Previews and native recipes have a 64-million-pixel limit per image. Roofs and caves are experimental with other proportions or transparency. Check final geometry in the editor. [Known limits and verification](CHANGELOG.md)

Personal, educational and professional use is free. Commercial use of results depends on your rights to the inputs. Atlas is source-available with limits on modification, reuse and redistribution. This independent project includes neither the Dungeondraft editor nor commercial art collections.

[License](LICENSE) · [Artwork rights](docs/RIGHTS.md) · [Privacy](PRIVACY.md) · [Security and reporting](SECURITY.md) · [Third-party notices](THIRD_PARTY.md)
