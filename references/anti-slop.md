# Checklist antes de entregar

Abra o arquivo final (Read) no tamanho real **e** reduzido. Se um item falhar, corrija ou refaça; não entregue
"quase".

## Texto
- [ ] Cada palavra letra por letra, com acentos (Calendário, Pânico, Enquete). Nada de letra a mais, fantasma
      ou espelhada.
- [ ] Nenhum texto lixo: placas, jornais, telas e camisetas sem garatuja que imita letra. Jornal na mão
      (Pânico) só com blocos de cor, sem pseudo-texto.
- [ ] Sem marca d'água, assinatura ou logo inventado.

## Personagens
- [ ] Reconhecível: silhueta, cores e traço do personagem pedido.
- [ ] Mãos com 5 dedos, olhos alinhados, membros que não se fundem com roupa, nuvem ou outro personagem.
- [ ] Mascote igual entre peças (mesmo louro, mesmo contorno, mesma cor dos olhos).

## Composição
- [ ] O título lê em 50% do tamanho. O centro não está poluído.
- [ ] Nada importante na área que o corte ou a interface cobrem (`pos.py guia`).
- [ ] Personagem nas bordas e virado para dentro; decoração só nas sobras.

## Cor e acabamento
- [ ] `pos.py paleta --marca <marca>` sem cor grande fora da paleta.
- [ ] Sem cara de IA: brilho/glow exagerado em tudo, HDR plástico, bokeh genérico, gradiente roxo-azul
      aleatório, pele de cera, partículas por cima do texto.
- [ ] Um estilo só: não misture render 3D plástico com flat vetorial na mesma peça.
- [ ] Bordas limpas no recorte de adesivo, sem halo cinza ou serrilhado.

## GIF
- [ ] `pos.py qa`: emenda < 4% e folha de quadros conferida quadro a quadro.
- [ ] Câmera parada; nada surge, some, duplica ou deforma (objetos do fundo, molduras).
- [ ] Texto não treme nem derrete; se derreter, refaça o movimento sem mexer no título.
- [ ] Tamanho dentro do limite do destino (perfil e mensagem: ≤ 10 MB sem boost; o script mira 9,5 MB).
