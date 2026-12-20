# discord-banners

Skill para o Claude Code que cria banners, cabeçalhos, avatares e GIFs para servidores do Discord:
gera a arte no Google Flow e finaliza localmente (corte por formato, GIF em loop, QA de quadros e paleta).

## Instalação

```bash
git clone <url-deste-repositório> ~/.claude/skills/discord-banners
```

## Requisitos

- `ffmpeg`, Python 3 e Pillow
- um MCP de automação do Google Flow chamado `google-flow-browser` e uma conta Google com acesso ao Flow

## Personalização

1. Some suas referências em `refs/`.
2. Descreva o seu estilo em `references/estilo.md`.
3. Copie `paletas.exemplo.json` para `paletas.json` e use as cores da sua marca.

## Licença

MIT para o código e os textos. As imagens em `refs/` são exemplos de estilo e não entram na licença.
