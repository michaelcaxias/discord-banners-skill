---
name: discord-banners
description: Cria banners, cabeçalhos, faixas de perfil, avatares e GIFs animados para servidores do Discord no estilo das referências do usuário, gerando no Google Flow pelo MCP google-flow-browser e finalizando com scripts locais (corte por formato, GIF com loop sem emenda, QA de quadros e de paleta). Use sempre que o usuário pedir banner, cabeçalho de canal/painel, capa, faixa, "header", arte de evento, avatar ou mascote de bot, ou GIF/banner animado para o Discord, com personagens da cultura pop ou não, mesmo que não cite o Flow.
---

# Banners e GIFs para Discord

Objetivo: peças com a **mesma linguagem visual** das referências do usuário, sem cara de IA genérica.
Antes da primeira peça da sessão, leia `references/estilo.md` (o DNA visual e as famílias) e abra
as imagens de `refs/` da família que vai usar. Para escrever o pedido ao Flow, use `references/prompts.md`.
Antes de entregar qualquer coisa, passe por `references/anti-slop.md`.

## 1. Briefing (resolva sozinho o que der; pergunte só o que falta)

- **Formato e destino**: rode `scripts/pos.py formatos`. Cabeçalho de painel (16:5), faixa fina (~7:1),
  faixa do perfil do bot (17:6), banner do servidor, fundo de convite, avatar 1:1, GIF de mensagem.
- **Texto exato** do título (com acentos) e do subtítulo/assinatura, se houver. Texto é o que mais dá errado.
- **Família/paleta**: a do servidor do usuário (veja `estilo.md`). **Uma paleta por peça**.
- **Personagem**: mascote do servidor ou o que o usuário pedir.

## 2. Google Flow (MCP `google-flow-browser`)

1. `flow_connect`, depois `flow_open_project` com o projeto do usuário (pergunte o ID ou crie um).
   Se vier `signin_required`: peça ao usuário para entrar na conta Google na janela aberta. Não digite senha.
2. **Imagem base**: `flow_agent` com `expect: "image"`, `auto_confirm: true`, prompt no modelo de
   `prompts.md` (Nano Banana Pro, 2 a 4 opções). Sempre gere em **16:9** e componha para o corte final
   (o Flow só faz 16:9, 4:3, 1:1, 3:4, 9:16). `flow_generate_image` também serve.
3. Abra cada arquivo baixado (Read) e escolha com o checklist. Refaça só o que falhar, dizendo ao agente
   exatamente o que corrigir ("mantenha tudo, corrija a palavra para 'Calendário' com acento").
4. **Animação**: `flow_agent` com `expect: "video"` pedindo para animar a imagem escolhida (nomeie-a:
   "a segunda opção de banner…"), com o modelo de movimento de `prompts.md`. Vídeo demora: se voltar
   `no_new_media`, espere e use `flow_collect_media` com `kind: "video"`.
5. Crédito: cada envio gasta crédito. Não gere em massa; 2 a 4 variações por rodada.

Se o MCP falhar de um jeito que não está aqui, tire `flow_screenshot` e leia antes de repetir o pedido.

## 3. Finalização local (`scripts/pos.py`, só ffmpeg + Pillow)

```bash
P=~/.claude/skills/discord-banners/scripts/pos.py
python3 $P cortar base.png final.png --formato cabecalho --foco-y 0.5
python3 $P guia   base.png guia.jpg  --formato perfil-bot     # mostra onde o avatar e o "…" cobrem
python3 $P gif    video.mp4 final.gif --formato perfil-bot --loop vaivem --foco-y 0.45
python3 $P qa     final.gif                                   # folha de quadros + emenda + deriva
python3 $P paleta final.png --marca minha-marca
```

- `--loop vaivem` (ida e volta) é o padrão seguro; `fusao` funde o fim no começo quando o movimento não
  pode voltar de ré (fumaça, partículas subindo). O `gif` reduz cores/fps/tamanho sozinho até caber em `--max-mb`.
- **Sempre** abra a folha de quadros do `qa` e olhe quadro a quadro. Os números só acham salto e mudança grande.
- Faixa do perfil do bot: o avatar cobre o canto inferior esquerdo. O personagem vai à **direita** ou ao
  centro-direita. Use `guia` antes de subir.

## 4. Entrega

- Salve em `<pasta de imagens>/<servidor>/<peça>/` (base 16:9, finais por formato, GIF e o `-qa.jpg`).
- Mostre ao usuário a peça final (imagem markdown com caminho absoluto) e diga o que verificou.
- Subir no Discord (perfil do bot, banner, mensagem) só quando pedido. Perfil do bot via API
  (`PATCH /users/@me` com `banner`/`avatar` em data URI); o Discord limita trocas seguidas de banner
  (`BANNER_RATE_LIMIT`): tente de novo a cada 5 min em segundo plano.
