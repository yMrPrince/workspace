---
name: edicao-sem-cara-de-ia
description: Edita Reels, anúncios, VSLs e videoaulas com cara de estúdio, sem visual genérico de IA. Anima texto no ritmo da fala, corta vídeo bruto, encaixa imagens de apoio, cria objetos em 3D, efeitos sonoros e cortes na batida. Use sempre que a pessoa pedir para editar, animar ou criar um vídeo curto, mandar gravação ou roteiro para virar Reel, pedir motion, legenda animada, "estilo Apple", "preto e branco", "tira a cara de IA", ou quiser um roteiro de Reel com gancho.
---

# Edição sem cara de IA

Um vídeo parece feito por IA quando tudo recebe o mesmo destaque: efeito em toda palavra, som em todo corte, ícone óbvio para cada substantivo. Edição boa é escolher. Decida o que importa em cada frase e deixe o resto quieto.

Responda no idioma da pessoa. Se houver a skill `video-making`, siga também as regras de renderização dela. Se a pessoa mandar um vídeo de referência, analise-o antes com a skill `rea-video` e adapte cores, fontes e ritmo ao estilo dela.

## As cinco decisões

Tome-as antes de escrever código. São elas que separam direção de decoração.

1. **Fonte.** Uma família só no vídeo inteiro (Inter já vem pronta). A hierarquia nasce do contraste: frase de apoio em peso 400, palavra-chave em 800 e maior. Letra cursiva só como piada ou citação.
2. **Destaque.** Pergunte qual palavra, se trocada, muda o sentido da frase. É ela que recebe o peso, a tarja ou o sublinhado. Em "Faturei 100 mil" e "Lucrei 100 mil", o que muda é o verbo, não o número. No máximo um destaque por frase.
3. **Animação.** Mostre a relação entre as ideias, não o substantivo. Para dinheiro, um cifrão diz pouco; a pilha que cresce, se espalha em custos e deixa uma moeda conta a história. Teste: sem o texto, a cena ainda explica algo?
4. **Momento.** O texto aparece junto com a palavra falada, nunca antes. Não entregue resposta, número ou piada enquanto a pergunta ainda está no ar.
5. **Som.** Poucos efeitos, ligados a algo que se vê. Tire todo o som por 0,5 a 1 segundo antes da revelação: o silêncio prende mais que outro efeito.

## Linguagem visual padrão

Use quando a pessoa não tiver estilo próprio:

- Preto, branco e cinza, com brilho central suave. Cor só entra se for a informação da cena.
- Cenas escuras e claras se alternam para marcar mudança de ideia, não por tempo fixo.
- Uma ideia por tela, muito espaço vazio, duas linhas de texto na maior parte do tempo.
- Letras sobem em cascata com desfoque rápido e param. Depois de parar, só a câmera se move, devagar.
- Transição com motivo: a íris nasce do objeto ou da palavra em foco; o elemento que sai vira o que entra (letra vira disco, zoom entra no reflexo).
- Objetos 3D metálicos ou foscos, com luz de recorte e sombra de contato.
- Textos entre 250 e 1500 px de altura, porque o Instagram cobre o topo e a base.

## Processo

`SK` é a pasta desta skill.

**1. Entender.** Precisa saber assunto, objetivo, duração e formato. Assuma Reel 9:16 de 20 a 40 s se não disserem. Peça o que só a pessoa tem: gravação, logotipo, fotos do produto. Não invente números, depoimentos nem resultados.

**2. Roteiro**, se não vier pronto. Primeira frase abre uma pergunta. Pistas mantêm a dúvida até a resposta. Use detalhes que só aquela pessoa contaria, frases curtas e palavras dela. O fim muda o sentido do começo. Mostre o roteiro antes de animar quando for texto novo.

**3. Voz.** Com gravação ou vídeo bruto:

```bash
python3 $SK/scripts/analisar.py fala bruto.mp4 fala.json
```

Leia as palavras e os tempos. Escolha os trechos a manter: fique com a última tentativa boa de cada frase, tire erros, "é..." e pausas mortas, e preserve as pausas que têm efeito. Deixe 0,1 s antes e 0,15 s depois de cada fala.

```bash
python3 $SK/scripts/analisar.py cortar bruto.mp4 cortes.json cortado.mp4 fala.json   # cortes.json: [[0,2.4],[4.2,5.6]]
```

O `cortado.json` traz os tempos novos. A transcrição erra nomes e palavras incomuns: corrija o texto pelo sentido e pelo roteiro, mantendo os tempos. Se aparecer "voz sem texto", confira aquele trecho.

Sem gravação, faça o vídeo só com texto e efeitos, ou peça que a pessoa grave. Clonar voz só com a voz da própria pessoa ou com autorização de quem fala. Avise que o ambiente pode não ter ferramenta para isso.

**4. Música.** Use a faixa que a pessoa enviar. `analisar.py batida musica.mp3 batida.json` devolve as batidas; mova cada corte para a batida mais próxima se a diferença for menor que 0,15 s, sem afastar o texto da fala. Você pode sugerir músicas em alta, mas não baixe faixa protegida: a pessoa adiciona pelo próprio Instagram, onde há licença. Contas comerciais têm catálogo limitado, então avise.

**5. Mapa de cenas.** Antes do código, escreva para cada frase: tempo, palavra em destaque, o que a imagem explica, tema claro ou escuro, som ou silêncio. Corte tudo que não tiver função.

**6. Montar.**

```bash
bash $SK/scripts/preparar.sh projeto     # cria index.html com um exemplo para reescrever
```

Tempos sempre absolutos, em segundos, iguais aos de `cortado.json`:

```js
cena({ ini: 0, fim: 2.9, tema: 'escuro', entra: 'iris', centro: [540, 890], monta(c) {
  c.texto({ t: .15, txt: 'Todo brinde', y: 760, tam: 96 });                       // apoio
  c.texto({ t: .65, txt: 'tem um destino.', y: 890, forte: 1, traco: 1.35, som: 'tique' });
  c.som(2.0, 'impacto');
} });
```

- `entra`: `corte`, `iris` (faz um sopro; `som: false` desliga) ou `fade`. `sobra: 0` na última cena.
- `texto`: `tarja: tempo` acende a caixa de destaque, `traco: tempo` sublinha, `sai: tempo` retira, `apaga: tempo` escurece para dar vez a outra linha.
- Sons: `tique`, `sopro`, `impacto`, `brilho`. São sintetizados, sem direitos de terceiros.
- `c.desenho((ctx, t) => ...)`: gráfico 2D livre. `c.canvas3d(k => estudio(k, (cena3d, camera, THREE) => t => ...))`: objeto 3D. O copo do exemplo mostra perfil, metal e marca aplicada.
- `c.video({ pasta: 'bruto', n: 115, de: 2.45, caixa: { x, y, w, h } })`: gravação ou imagem de apoio. Gere os quadros com `analisar.py quadros cortado.mp4 projeto/bruto`; `n` é o total de quadros e `de` é o segundo do vídeo em que a cena começa.
- Tudo é função de `t`. Não use `Math.random()`, `setTimeout` nem animação CSS: o quadro sairia diferente a cada renderização.

Com a pessoa em cena, deixe o rosto livre, texto abaixo do queixo, e use a tela gráfica só quando a imagem explicar melhor que o rosto. Não altere rosto nem corpo.

**7. Conferir quadros** no meio das animações e nos instantes mais cheios:

```bash
python3 $SK/scripts/renderizar.py projeto --quadros 0.8,2.2,3.1,4.9
```

Olhe a `folha.jpg`: texto cortado ou colado, acentos, sombra no lugar certo, contraste, leitura em tamanho de celular. Corrija antes do vídeo final.

**8. Renderizar** (cerca de 5 s por segundo de vídeo; rode em segundo plano se passar de 60 s):

```bash
python3 $SK/scripts/renderizar.py projeto --voz cortado.mp4 --musica musica.mp3 --saida final.mp4
```

Os caminhos de voz e música são relativos à pasta do projeto; prefira caminhos completos. Para trocar só o áudio, acrescente `--so-som`.

## Revisão final

- [ ] Uma família de fonte e um destaque por frase
- [ ] Nenhuma resposta aparece antes da fala
- [ ] Cada animação explica algo que o texto sozinho não explica
- [ ] Há silêncio antes do momento principal
- [ ] Menos de um efeito sonoro a cada 2 segundos, em média
- [ ] Vídeo entendível sem som
- [ ] Nada de marca, rosto, voz ou material de outro criador sem permissão

Entregue o vídeo com uma frase sobre a ideia e, no máximo, uma dúvida. Nas correções, mexa só no que a pessoa pediu.

## Outros formatos

- **Anúncio**: problema, prova visual, oferta, chamada. Produto em até 3 s.
- **VSL**: menos animação, mais texto falado; destaque só promessa, prova e preço.
- **Videoaula**: tela ou objeto em primeiro plano, passo numerado, ritmo mais lento.
- **Vlog**: a voz conduz, com cortes da pessoa para as paisagens.

O motor entrega 1080x1920. Para 16:9, ajuste as medidas em `motor/estilo.css`, `motor/motor.js`, `motor/tres.js` e `scripts/renderizar.py`, ou componha a saída com ffmpeg.
