# Atlas 0.5 para Dungeondraft

[![Apoiar no Ko-fi](.github/kofi.svg)](https://ko-fi.com/vitubeck256) · [Pix](#pix)

[English](README.md) · [Ferramentas](docs/FERRAMENTAS.md) · [Versão 0.5](CHANGELOG.md)

O Atlas transforma uma biblioteca de imagens em pacotes locais `.dungeondraft_pack`. O Atlas abre em inglês no navegador padrão. No canto superior direito, clique na bandeira do Brasil **PT** para mudar para português ou na dos Estados Unidos **EN** para voltar ao inglês. O Atlas lembra a escolha neste computador. O computador executa a conversão, gera miniaturas com o GoPackager e confere os pacotes antes da exportação.

**11 ferramentas** — objetos, caminhos, padrões, terrenos, pisos simples, paredes, portas e janelas, telhados, materiais, cavernas e luzes.

## Windows x64

Quando disponível, a distribuição portátil é `Atlas-v0.5-Windows-x64.zip`, na seção **Releases** do repositório. O código-fonte exige Python e o download separado do GoPackager. [Compilação e testes](docs/BUILD.md)

O Atlas requer Windows x64, navegador moderno, permissão para gravar no perfil do usuário e espaço para cópias temporárias e revisões. O Dungeondraft é necessário para utilizar os pacotes no editor. O ZIP portátil contém o Python e o GoPackager. O executável desta edição não tem assinatura digital do autor.

1. Confira o SHA-256 do download em `SHA256SUMS.txt`. Extraia a pasta inteira e abra `Atlas/Atlas.exe`. Mantenha a janela de sessão aberta. A pasta `_internal` acompanha o executável.
2. Em **Adicionar biblioteca**, escolha uma pasta de imagens e use **Adicionar e simular**. Em **Revisão**, abra uma imagem principal, selecione a ferramenta e confira os componentes antes de salvar o rascunho.
3. Use **Simular alterações**. Confira as pendências e a quantidade de texturas. **Gerar revisão privada** processa os pacotes afetados. Arquivos pendentes podem ficar fora da geração.
4. Em **Pacotes**, selecione os desejados e use **Exportar seleção** e **Exportar cópias**. A pasta exibida contém os pacotes. No Dungeondraft, selecione a pasta em **Assets** e ative os pacotes do mapa. Mantenha uma única revisão por ID e guarde cópias anteriores antes de trocá-las.
5. Encerre pelo botão de energia em **Sessão local**. Após interrupção, reabra o Atlas, confira **Atividade** e simule a mesma biblioteca para aproveitar pacotes concluídos.

A pasta [Amostras](examples/Amostras) do código-fonte contém 34 PNGs que formam 22 exemplos. A [prévia](examples/Previa.png) fica fora da biblioteca. Os vínculos e IDs dependem do cadastro. Mover a biblioteca e cadastrá-la de novo pode gerar outros IDs.

## Pix

O apoio é opcional. Confira o destinatário no seu banco antes de confirmar a doação.

```text
882d24a1-5abc-48a2-b870-6e34af36dcca
```

## Limites e direitos

PNG, WebP, JPG e JPEG estáticos. WebM fica pendente. A prévia e as receitas nativas têm limite de 64 milhões de pixels por imagem. Telhados e cavernas são experimentais para artes com proporções ou transparência diferentes dos exemplos. O acabamento depende da geometria no editor. [Limitações e testes](CHANGELOG.md)

O uso pessoal, educacional e profissional é gratuito. A licença permite comercializar resultados conforme os direitos das imagens. O código é consultável, com limites à modificação, reutilização e redistribuição. O Atlas é independente e não inclui o Dungeondraft nem coleções comerciais.

[Licença](LICENSE) · [Direitos sobre imagens](docs/RIGHTS.md) · [Privacidade](PRIVACY.md) · [Segurança e relatos](SECURITY.md) · [Créditos](THIRD_PARTY.md)
