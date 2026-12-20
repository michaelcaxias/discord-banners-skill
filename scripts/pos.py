#!/usr/bin/env python3
"""Pós-produção dos banners e GIFs para Discord (corte, GIF, QA, paleta).

Uso:
  pos.py formatos
  pos.py cortar  ENTRADA SAIDA --formato cabecalho [--foco-y 0.5] [--foco-x 0.5]
  pos.py guia    ENTRADA SAIDA --formato perfil-bot          # desenha as áreas proibidas por cima
  pos.py gif     VIDEO SAIDA.gif --formato perfil-bot [--loop vaivem|fusao|nenhum] [--fps 15]
                 [--foco-y 0.5] [--max-mb 9.5] [--inicio 0] [--duracao 0]
  pos.py qa      ARQUIVO [--saida folha.jpg]                  # folha de quadros + emenda do loop + deriva
  pos.py paleta  ARQUIVO [--marca minha-marca]                   # cores dominantes e distância da paleta

Só usa ffmpeg/ffprobe e Pillow. Nada é enviado para fora.
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile

from PIL import Image, ImageDraw

# largura, altura, áreas a manter livres (frações x0,y0,x1,y1 da imagem final) e observação
FORMATOS = {
    "perfil-bot":   (680, 240,  [(0.0, 0.55, 0.20, 1.0)], "faixa do perfil do bot/usuário (17:6). Avatar cobre o canto inferior esquerdo; botão '…' no canto superior direito."),
    "banner-servidor": (960, 540, [], "banner do servidor (16:9), aparece pequeno no topo da lista de canais: tudo grande e legível."),
    "convite":      (1920, 1080, [(0.30, 0.30, 0.70, 0.70)], "fundo do convite (invite splash, 16:9): o cartão do convite cobre o centro."),
    "cabecalho":    (1600, 500, [], "cabeçalho de painel/mensagem (16:5)."),
    "cabecalho-4x1": (2000, 500, [], "cabeçalho 4:1."),
    "faixa-fina":   (1065, 150, [], "faixa fina ~7:1. Título à esquerda, ilustração à direita."),
    "quadrado":     (1024, 1024, [], "avatar/ícone 1:1. Personagem centralizado, legível em 64px e em círculo."),
    "gif-mensagem": (960, 540, [], "GIF para mensagem/painel (16:9)."),
}
# ffmpeg precisa de dimensões pares
def _even(n): return int(n) // 2 * 2

# paletas do usuário: copie paletas.exemplo.json para paletas.json
_PALETAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "paletas.json")
MARCAS = {}
if os.path.exists(_PALETAS):
    with open(_PALETAS, encoding="utf-8") as f:
        MARCAS = json.load(f)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"falhou: {' '.join(cmd[:6])}…\n{r.stderr[-1500:]}")
    return r.stdout


def probe(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
               "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets:format=duration",
               "-of", "json", path])
    d = json.loads(out); s = d["streams"][0]
    num, den = (s.get("r_frame_rate") or "0/1").split("/")
    return {"w": int(s["width"]), "h": int(s["height"]), "fps": float(num) / float(den or 1),
            "frames": int(s.get("nb_read_packets") or 0), "dur": float(d.get("format", {}).get("duration") or 0)}


def crop_box(w, h, tw, th, fx=0.5, fy=0.5):
    """Maior retângulo na proporção tw:th, centrado no foco (0..1)."""
    target = tw / th
    if w / h > target:
        cw, ch = round(h * target), h
    else:
        cw, ch = w, round(w / target)
    x = min(max(round(fx * w - cw / 2), 0), w - cw)
    y = min(max(round(fy * h - ch / 2), 0), h - ch)
    return x, y, cw, ch


def cmd_formatos(_):
    for k, (w, h, zonas, obs) in FORMATOS.items():
        print(f"{k:16} {w}x{h}  ({w/h:.2f}:1)  {obs}")


def cmd_cortar(a):
    tw, th, _, _ = FORMATOS[a.formato]
    im = Image.open(a.entrada).convert("RGB")
    x, y, cw, ch = crop_box(im.width, im.height, tw, th, a.foco_x, a.foco_y)
    out = im.crop((x, y, x + cw, y + ch)).resize((tw, th), Image.LANCZOS)
    if cw < tw or ch < th:
        print(f"aviso: o corte ({cw}x{ch}) é menor que o formato ({tw}x{th}); vai ampliar e perder nitidez.")
    out.save(a.saida, quality=92)
    print(f"{a.saida}: {tw}x{th} (corte {cw}x{ch} em {x},{y})")


def cmd_guia(a):
    tw, th, zonas, obs = FORMATOS[a.formato]
    im = Image.open(a.entrada).convert("RGB")
    if (im.width, im.height) != (tw, th):
        x, y, cw, ch = crop_box(im.width, im.height, tw, th, a.foco_x, a.foco_y)
        im = im.crop((x, y, x + cw, y + ch)).resize((tw, th), Image.LANCZOS)
    d = ImageDraw.Draw(im, "RGBA")
    for x0, y0, x1, y1 in zonas:
        box = (x0 * tw, y0 * th, x1 * tw, y1 * th)
        if a.formato == "perfil-bot":
            d.ellipse((16, th - 92, 108, th), fill=(20, 20, 28, 230))  # avatar real
        else:
            d.rectangle(box, fill=(255, 0, 80, 90), outline=(255, 0, 80, 255), width=3)
    if a.formato == "perfil-bot":
        d.ellipse((tw - 44, 8, tw - 12, 40), fill=(0, 0, 0, 140))  # botão "…"
    im.save(a.saida, quality=90)
    print(f"{a.saida}: {obs}")


def _gif_filter(src, tw, th, fx, fy, fps, loop, colors, dither):
    x, y, cw, ch = crop_box(src["w"], src["h"], tw, th, fx, fy)
    base = f"crop={cw}:{ch}:{x}:{y},fps={fps},scale={_even(tw)}:{_even(th)}:flags=lanczos"
    if loop == "vaivem":
        chain = f"[0:v]{base},split[a][b];[b]reverse,trim=start_frame=1,setpts=PTS-STARTPTS[r];[a][r]concat=n=2:v=1"
    elif loop == "fusao":
        # As últimas 0,5 s se fundem no começo: o fim encontra o primeiro quadro sem salto.
        d = max(src["dur"], 0.6); f = 0.5
        chain = (f"[0:v]{base},split[m][h];[h]trim=0:{f},setpts=PTS-STARTPTS[head];"
                 f"[m]trim={f}:{d},setpts=PTS-STARTPTS[body];"
                 f"[body][head]xfade=transition=fade:duration={f}:offset={d - 2 * f}")
    else:
        chain = f"[0:v]{base}"
    pal = f"palettegen=max_colors={colors}:stats_mode=diff"
    use = f"paletteuse=dither={dither}:diff_mode=rectangle"
    return f"{chain},split[x][y];[x]{pal}[p];[y][p]{use}"


def cmd_gif(a):
    tw, th, _, _ = FORMATOS[a.formato]
    src_path = a.video
    if a.inicio or a.duracao:
        tmp = tempfile.mktemp(suffix=".mp4")
        cut = ["ffmpeg", "-v", "error", "-y", "-ss", str(a.inicio), "-i", a.video]
        if a.duracao: cut += ["-t", str(a.duracao)]
        run(cut + ["-an", "-c:v", "libx264", "-crf", "12", tmp]); src_path = tmp
    src = probe(src_path)
    tentativas = [(a.fps, 1.0, 192, "sierra2_4a"), (a.fps, 1.0, 160, "bayer:bayer_scale=4"),
                  (max(a.fps - 3, 10), 1.0, 128, "bayer:bayer_scale=4"),
                  (12, 0.85, 128, "bayer:bayer_scale=3"), (10, 0.75, 96, "bayer:bayer_scale=3")]
    for fps, esc, cores, dither in tentativas:
        w, h = _even(tw * esc), _even(th * esc)
        filt = _gif_filter(src, w, h, a.foco_x, a.foco_y, fps, a.loop, cores, dither)
        run(["ffmpeg", "-v", "error", "-y", "-i", src_path, "-filter_complex", filt, "-loop", "0", a.saida])
        mb = os.path.getsize(a.saida) / 1e6
        print(f"  {w}x{h} {fps}fps {cores} cores → {mb:.2f} MB")
        if mb <= a.max_mb:
            print(f"{a.saida}: ok ({mb:.2f} MB ≤ {a.max_mb} MB)")
            return
    sys.exit(f"{a.saida}: ainda passa de {a.max_mb} MB. Encurte (--duracao) ou simplifique o movimento.")


def _frames(path, n=8, w=320):
    info = probe(path)
    tmpd = tempfile.mkdtemp()
    total = max(info["frames"], 1)
    step = max(total // n, 1)
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"select='not(mod(n\\,{step}))',scale={w}:-2",
         "-vsync", "vfr", os.path.join(tmpd, "f%03d.png")])
    files = sorted(os.listdir(tmpd))
    imgs = [Image.open(os.path.join(tmpd, f)).convert("RGB") for f in files]
    # primeiro e último quadro de verdade, para medir a emenda do loop
    last = os.path.join(tmpd, "last.png")
    run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.2", "-i", path, "-update", "1", "-frames:v", "1",
         "-vf", f"scale={w}:-2", last])
    shutil_last = Image.open(last).convert("RGB") if os.path.exists(last) else imgs[-1]
    return info, imgs, shutil_last


def _diff(a, b):
    a = a.resize((160, 90)).convert("L"); b = b.resize((160, 90)).convert("L")
    pa, pb = a.tobytes(), b.tobytes()
    return sum(abs(x - y) for x, y in zip(pa, pb)) / len(pa) / 255 * 100


def cmd_qa(a):
    ext = os.path.splitext(a.arquivo)[1].lower()
    if ext in (".png", ".jpg", ".jpeg", ".webp"):
        im = Image.open(a.arquivo)
        print(f"imagem {im.width}x{im.height} ({im.width/im.height:.2f}:1), {os.path.getsize(a.arquivo)/1e6:.2f} MB")
        return
    info, imgs, last = _frames(a.arquivo)
    cols = 4; rows = math.ceil(len(imgs) / cols)
    W, H = imgs[0].size
    sheet = Image.new("RGB", (W * cols, H * rows), "black")
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * W, (i // cols) * H))
    out = a.saida or os.path.splitext(a.arquivo)[0] + "-qa.jpg"
    sheet.save(out, quality=85)
    seam = _diff(imgs[0], last)
    drift = max(_diff(imgs[0], im) for im in imgs)
    mb = os.path.getsize(a.arquivo) / 1e6
    print(f"{info['w']}x{info['h']}, {info['fps']:.1f} fps, {info['frames']} quadros, {info['dur']:.2f} s, {mb:.2f} MB")
    print(f"emenda do loop (1º vs último): {seam:.1f}%  {'ok' if seam < 4 else 'SALTO visível: use --loop vaivem ou fusao'}")
    print(f"maior mudança vs 1º quadro: {drift:.1f}%  {'ok' if drift < 18 else 'MUITA mudança: confira na folha se algo surgiu, sumiu ou deformou'}")
    print(f"folha de quadros: {out}  (abra e confira quadro a quadro)")


def _hex(c): return "#%02x%02x%02x" % c
def _rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _dist(a, b): return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def cmd_paleta(a):
    path = a.arquivo
    if os.path.splitext(path)[1].lower() in (".gif", ".mp4", ".webm"):
        _, imgs, _ = _frames(path, n=1, w=480); im = imgs[0]
    else:
        im = Image.open(path).convert("RGB")
    im = im.resize((320, max(1, round(320 * im.height / im.width))))
    q = im.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    total = im.width * im.height
    cores = [(c, tuple(pal[i * 3:i * 3 + 3])) for c, i in sorted(q.getcolors(), reverse=True)]
    print("dominantes:", " ".join(f"{_hex(rgb)} {c * 100 // total}%" for c, rgb in cores))
    if a.marca:
        if a.marca not in MARCAS:
            sys.exit(f"paleta '{a.marca}' não está em paletas.json")
        ref = [_rgb(h) for h in MARCAS[a.marca]]
        fora = [(c, rgb) for c, rgb in cores if min(_dist(rgb, r) for r in ref) > 90 and c / total > 0.04]
        if fora:
            print(f"FORA da paleta '{a.marca}':", " ".join(f"{_hex(rgb)} {c * 100 // total}%" for c, rgb in fora))
        else:
            print(f"dentro da paleta '{a.marca}'")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("formatos").set_defaults(f=cmd_formatos)
    for name, fn in (("cortar", cmd_cortar), ("guia", cmd_guia)):
        s = sp.add_parser(name); s.add_argument("entrada"); s.add_argument("saida")
        s.add_argument("--formato", required=True, choices=FORMATOS)
        s.add_argument("--foco-x", type=float, default=0.5); s.add_argument("--foco-y", type=float, default=0.5)
        s.set_defaults(f=fn)
    s = sp.add_parser("gif"); s.add_argument("video"); s.add_argument("saida")
    s.add_argument("--formato", required=True, choices=FORMATOS)
    s.add_argument("--loop", default="vaivem", choices=["vaivem", "fusao", "nenhum"])
    s.add_argument("--fps", type=int, default=15); s.add_argument("--max-mb", type=float, default=9.5)
    s.add_argument("--foco-x", type=float, default=0.5); s.add_argument("--foco-y", type=float, default=0.5)
    s.add_argument("--inicio", type=float, default=0); s.add_argument("--duracao", type=float, default=0)
    s.set_defaults(f=cmd_gif)
    s = sp.add_parser("qa"); s.add_argument("arquivo"); s.add_argument("--saida"); s.set_defaults(f=cmd_qa)
    s = sp.add_parser("paleta"); s.add_argument("arquivo"); s.add_argument("--marca"); s.set_defaults(f=cmd_paleta)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
