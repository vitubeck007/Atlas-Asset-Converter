# Atlas 0.5 para Dungeondraft

[![Apoiar no Ko-fi](.github/kofi.svg)](https://ko-fi.com/vitubeck256) · [Pix](#pix)

[English](README.md) · [Ferramentas](docs/FERRAMENTAS.md) · [Versão 0.5](CHANGELOG.md)

O Atlas transforma uma biblioteca de imagens em pacotes locais `.dungeondraft_pack`. O Atlas abre em inglês no navegador padrão. No canto superior direito, clique na bandeira do Brasil **PT** para mudar para português ou na dos Estados Unidos **EN** para voltar ao inglês. O Atlas lembra a escolha neste computador. O computador executa a conversão, gera miniaturas com o GoPackager e confere os pacotes antes da exportação.

**11 ferramentas** — objetos, caminhos, padrões, terrenos, pisos simples, paredes, portas e janelas, telhados, materiais, cavernas e luzes.

## Windows x64

Use Windows 10 a partir da compilação 19041 ou Windows 11, em 64 bits, com .NET Framework 4.8 e um navegador moderno. Reserve cerca de 600 MB livres durante a instalação e espaço adicional para suas bibliotecas e revisões. O Dungeondraft é necessário para utilizar os pacotes no editor. A [compilação pelo código-fonte](docs/BUILD.md) é opcional.

**[Baixar Atlas para Windows x64](https://github.com/vitubeck007/Atlas-Asset-Converter/releases/download/v0.5/Atlas-v0.5-Setup.exe)**

Para instalar, basta o arquivo .exe. O arquivo .sha256 é opcional e serve para conferir a integridade do download.

> **Aviso do Windows SmartScreen** — O instalador e o Atlas.exe não têm assinatura digital. O Windows pode mostrar “Fornecedor desconhecido” ou impedir a execução. Use somente a [release oficial v0.5](https://github.com/vitubeck007/Atlas-Asset-Converter/releases/tag/v0.5). Se o SHA-256 divergir ou o antivírus detectar uma ameaça, interrompa a instalação. Mantenha as proteções do Windows ativadas.

1. Abra o instalador, escolha o idioma e leia os termos. A instalação baixa cerca de 54 MB para sua conta do Windows. Abra **Atlas** pelo menu Iniciar e mantenha a janela da sessão aberta.
2. Em **Adicionar biblioteca**, escolha uma pasta de imagens e use **Adicionar e simular**. Em **Revisão**, abra uma imagem principal, selecione a ferramenta e confira os componentes antes de salvar o rascunho.
3. Use **Simular alterações**. Confira as pendências e a quantidade de texturas. **Gerar revisão privada** processa os pacotes afetados. Arquivos pendentes podem ficar fora da geração.
4. Em **Pacotes**, selecione os desejados e use **Exportar seleção** e **Exportar cópias**. A pasta exibida contém os pacotes. No Dungeondraft, selecione a pasta em **Assets** e ative os pacotes do mapa. Mantenha uma única revisão por ID e guarde cópias anteriores antes de trocá-las.
5. Encerre pelo botão de energia em **Sessão local**. Após interrupção, reabra o Atlas, confira **Atividade** e simule a mesma biblioteca para aproveitar pacotes concluídos.

A pasta [Amostras](examples/Amostras) acompanha o instalador e o código-fonte. Ela contém 34 PNGs que formam 22 exemplos. Copie `examples/Amostras` para uma pasta sua antes de editar. A [prévia](examples/Previa.png) fica fora da biblioteca. Mover a biblioteca e cadastrá-la de novo pode gerar outros IDs.

A conversão funciona offline. Para reparar a instalação, encerre o Atlas e execute o instalador novamente na mesma pasta com acesso à internet. Para remover, use **Aplicativos instalados** do Windows. O reparo pode substituir as amostras fornecidas. A desinstalação remove essas amostras e preserva seus [dados de trabalho](PRIVACY.md) e as exportações separadas.

## Por dentro do Atlas

![Catálogo do Atlas com os exemplos Cobre e Jade e o lampião selecionado](docs/images/collection.png)

<details>
<summary>Veja como associar três imagens de acabamento a um telhado</summary>

![Editor de telhados com as imagens do beiral, da cumeeira e da haste diagonal](docs/images/roof-components.png)

</details>

## Dúvidas e sugestões

[Relatar um erro](https://github.com/vitubeck007/Atlas-Asset-Converter/issues/new?template=bug-pt-br.yml) · [Fazer uma pergunta](https://github.com/vitubeck007/Atlas-Asset-Converter/discussions/categories/q-a) · [Sugerir uma ideia](https://github.com/vitubeck007/Atlas-Asset-Converter/discussions/categories/ideas) · [Mostrar seu trabalho](https://github.com/vitubeck007/Atlas-Asset-Converter/discussions/categories/show-and-tell)

## Pix

O apoio é opcional. Confira o destinatário no seu banco antes de confirmar a doação.

```text
882d24a1-5abc-48a2-b870-6e34af36dcca
```

## Limites e direitos

PNG, WebP, JPG e JPEG estáticos. WebM fica pendente. A prévia e as receitas nativas têm limite de 64 milhões de pixels por imagem. Telhados e cavernas são experimentais para artes com proporções ou transparência diferentes dos exemplos. O acabamento depende da geometria no editor. [Limitações e testes](CHANGELOG.md)

O uso pessoal, educacional e profissional é gratuito. A licença permite comercializar resultados conforme os direitos das imagens. O código é consultável, com limites à modificação, reutilização e redistribuição. O Atlas é independente e não inclui o Dungeondraft nem coleções comerciais.

[Licença](LICENSE) · [Direitos sobre imagens](docs/RIGHTS.md) · [Privacidade](PRIVACY.md) · [Segurança e relatos](SECURITY.md) · [Créditos](THIRD_PARTY.md)
