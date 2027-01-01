# 0.5 · First public release / Primeira publicação

English · Windows x64, English by default with a Brazilian Portuguese toggle. Local library catalog and previews, classification for 11 tools, linked components, simulation, incremental private revisions, export with integrity checks and 22 examples in the source archive. This is the initial public baseline.

Português · Windows x64, inglês por padrão com opção de português brasileiro. Catálogo local com prévias, classificação para 11 ferramentas, associação de componentes, simulação, revisões privadas incrementais, exportação com conferência de integridade e 22 exemplos no código-fonte. Esta é a primeira versão preparada para distribuição pública.

## Support and icon / Apoio e ícone

Optional Ko-fi and Pix support in the sidebar and README. The Windows executable uses the Atlas icon. No remote widget is loaded.

Apoio opcional por Ko-fi e Pix na barra lateral e no README. O executável do Windows usa o ícone do Atlas. Nenhum widget externo é carregado.

## Windows Setup / Instalador Windows

Per-user installer in English and Brazilian Portuguese with license review, verified dependency downloads, Start menu entry, optional desktop shortcut and uninstall. Conversion still runs locally. Setup uses a private Python 3.14.11 installation.

Instalador por usuário em inglês e português brasileiro com leitura da licença, verificação dos downloads, acesso pelo menu Iniciar, atalho opcional na área de trabalho e desinstalação. A conversão continua local. O instalador usa uma cópia própria do Python 3.14.11.

## Limits / Limites

- Static images only. WebM awaits review. Simple 4 × 4 floor sheets and one-cell portals. Roof joints and cave curves are experimental across new artwork. The app previews the source image. The editor determines the final appearance.
- Imagens estáticas. WebM fica pendente. Pisos simples em malha 4 × 4 e portais de uma célula. Junções dos telhados e curvas de cavernas são experimentais com novas artes. O aplicativo mostra a imagem original. O editor determina o resultado visual.
- Large libraries require disk space for snapshots, thumbnails and exports. Removed sources can keep their previous textures for existing maps. A new library registration can change IDs. Symlinks and Windows junctions in input folders are rejected.
- Bibliotecas grandes exigem espaço para cópias, miniaturas e exportações. Origens removidas podem conservar a textura anterior para mapas existentes. Novo cadastro pode mudar IDs. A leitura recusa links simbólicos e junções nas pastas de origem.

## Verification / Verificação

20 automated tests passed on a silent test installation. A headless browser exported 22 examples from 34 images into 11 packs. Users previously verified the development build in Dungeondraft. The installer test covered the workflow through export.

20 testes automatizados passaram em uma instalação silenciosa de teste. Um navegador sem janela exportou 22 exemplos a partir de 34 imagens em 11 pacotes. Os usuários já validaram a versão de desenvolvimento no Dungeondraft. O teste do instalador cobriu o fluxo até a exportação.
