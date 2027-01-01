# Atlas para Dungeondraft

## Referência das ferramentas

O Atlas transforma imagens em recursos nativos do Dungeondraft e gera pacotes `.dungeondraft_pack`. Aceita PNG, WebP, JPG e JPEG. Arquivos WebM ficam pendentes de revisão.

| Ferramenta | Imagens de entrada | Como funciona no Dungeondraft |
|---|---|---|
| Objetos | Uma imagem por objeto. O PNG ou WebP pode ter fundo transparente. | Cria um elemento que pode ser colocado, movido, girado e redimensionado no mapa. |
| Caminhos | Uma faixa horizontal. O desenho pode ter transparência nas bordas. | Repete a faixa ao longo de linhas e curvas, como cordas, correntes e trilhas. |
| Padrões | Uma textura repetível. | Preenche uma forma com a repetição da textura, como um mosaico ou tapete. |
| Terrenos | Uma textura repetível. O Atlas gera um PNG. | Funciona como textura do pincel de terreno e pode ser misturada com outros terrenos. |
| Pisos simples | Uma imagem quadrada com malha de 4 × 4 peças. O Atlas prepara a imagem em 1.024 × 1.024 px. | Preenche células da grade com as peças do conjunto. |
| Paredes | Uma faixa horizontal para o corpo e uma imagem para a terminação, normalmente `end.png`. O Atlas ajusta a terminação à altura do corpo. | Repete o corpo ao longo do traçado e usa a terminação nas pontas livres. |
| Portas e janelas | Uma imagem de 200 × 200 ou 256 × 256 px. O Atlas normaliza para 256 × 256 px. | Cria uma abertura de um quadrado que se encaixa em uma parede. |
| Telhados | Uma textura quadrada e opaca para as telhas e três faixas horizontais contínuas no centro. `edge.png` é o beiral, `ridge.png` a cumeeira e `hip.png` a haste diagonal. O beiral requer margens transparentes acima e abaixo. | As telhas cobrem as faces, o beiral acompanha as bordas e as outras faixas cobrem as junções. O Atlas centraliza o beiral sem cortar a área visível e mantém as dimensões das hastes. |
| Materiais | Uma textura interna quadrada e opaca e uma faixa horizontal para a borda, normalmente `border.png`. | Pinta áreas livres com a textura interna e aplica a faixa ao contorno. |
| Cavernas | Um piso quadrado e opaco e uma faixa horizontal contínua para a parede, normalmente `wall.png`. | Preenche o interior da caverna e desenha a parede no contorno. |
| Luzes | Uma máscara quadrada e opaca em tons de cinza, com variação entre claro e escuro. O Atlas gera um PNG de 1.024 × 1.024 px. | As áreas claras emitem mais luz. A máscara define o formato e a intensidade, e o editor define a cor e o alcance. |

## Como o Atlas organiza os recursos

- **Classificação.** As pastas `paths`, `patterns` e `terrain` na raiz da biblioteca identificam caminhos, padrões e terrenos. Os diretórios das outras ferramentas nativas ficam para revisão individual. As demais imagens são classificadas como objetos por padrão.
- **Componentes.** Paredes, telhados, materiais e cavernas agrupam as imagens do mesmo recurso. O Atlas sugere peças da mesma pasta pelos nomes esperados e mostra prévias das imagens de origem.
- **Simulação e exportação.** A simulação apresenta os arquivos novos, alterados e pendentes. A geração cria uma revisão privada. A exportação produz cópias dos pacotes selecionados que podem ser carregadas no Dungeondraft.
