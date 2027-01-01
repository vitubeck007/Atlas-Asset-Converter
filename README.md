# Atlas 0.5 for Dungeondraft

[![Support on Ko-fi](.github/kofi.svg)](https://ko-fi.com/vitubeck256) · [Pix](#pix)

[Português do Brasil](README.pt-BR.md) · [Tool reference](docs/TOOLS.md) · [Release notes](CHANGELOG.md)

Atlas turns image folders into local `.dungeondraft_pack` files. Review the proposed tools, link multi-image styles and simulate changes before rebuilding affected packs. Atlas opens in English in your default browser. Select the Brazilian flag **PT** in the upper right to switch to Portuguese. Select the US flag **EN** to switch back. Atlas remembers your choice on this PC. Conversion, thumbnail generation with GoPackager and export checks run on your PC.

**11 tools** — objects, paths, patterns, terrain, simple floors, walls, doors and windows, roofs, materials, caves and lights.

## Getting started on Windows x64

Use Windows x64 with a modern browser, a writable user profile and space for working copies and revisions. Dungeondraft is required to use packs in the editor. The [source ZIP](docs/BUILD.md) requires Python and a separate GoPackager download. A portable build includes both dependencies. The executable is unsigned.

1. If offered under **Releases**, verify `Atlas-v0.5-Windows-x64.zip` against `SHA256SUMS.txt`. Extract the entire archive, keep `_internal` beside `Atlas.exe` and open `Atlas/Atlas.exe`. Keep the session window open.
2. Choose **Add library**, pick an image folder and select **Add and simulate**. In **Review**, open a primary image, choose a tool and check linked components before saving the draft.
3. Select **Simulate changes** to preview changes. Check pending items and texture counts. **Build private revision** builds affected packs. Unresolved items may be left out.
4. Under **Packs**, select the packs, then choose **Export selection** and **Export copies**. Point Dungeondraft's **Assets** folder to the exported packs and enable them for the map. Keep one revision per ID and back up earlier packs before replacing them.
5. End the session with the power button in **Local session**. After an interruption, reopen Atlas, check **Activity** and simulate the same library to reuse completed packs.

The source archive includes [34 PNGs for 22 examples](examples/Amostras). Keep the [preview](examples/Previa.png) outside the input library. Moving and registering a library again can change IDs.

## Pix

Support is optional. Check the recipient in your banking app before confirming a donation.

```text
882d24a1-5abc-48a2-b870-6e34af36dcca
```

## Limits and rights

Static PNG, WebP, JPG and JPEG images are supported. WebM remains pending. Previews and native recipes have a 64-million-pixel limit per image. Roofs and caves are experimental with other proportions or transparency. Check final geometry in the editor. [Known limits and verification](CHANGELOG.md)

Personal, educational and professional use is free. Commercial use of results depends on your rights to the inputs. Atlas is source-available with limits on modification, reuse and redistribution. This independent project includes neither the Dungeondraft editor nor commercial art collections.

[License](LICENSE) · [Artwork rights](docs/RIGHTS.md) · [Privacy](PRIVACY.md) · [Security and reporting](SECURITY.md) · [Third-party notices](THIRD_PARTY.md)
