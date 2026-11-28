#!/usr/bin/env python3
"""
LASTRO - video conceito 16:9, estilo editorial de colagem (explainer).
Gera os frames com Pillow e envia direto ao ffmpeg (sem arquivos intermediarios de frame).

Uso:  python3 render.py            -> out/lastro-vox-60s.mp4
      python3 render.py --still 26 -> build/still-26.0.jpg (confere um instante)
"""
import math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
IMG, AUD, BUILD, OUT = ROOT / "assets/img", ROOT / "assets/audio", ROOT / "build", ROOT / "out"
W, H, FPS = 1920, 1080, 30
DUR = 56.0                      # duracao total (limite do briefing: 60 s)
A_START, B_START = 0.6, 23.3    # entrada dos dois blocos de narracao

YELLOW, NAVY, PAPER = (245, 197, 24), (20, 33, 61), (244, 239, 228)
F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def font(path, size):
    return ImageFont.truetype(path, size)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


# ----------------------------------------------------------------------------
# Cenas: (arquivo, inicio, fim, (zoom0, cx0, cy0), (zoom1, cx1, cy1))
# cx/cy = centro do enquadramento em fracao da imagem (0..1)
# ----------------------------------------------------------------------------
SCENES = [
    ("01-gaveta.png",        0.0,  8.1, (1.00, .50, .50), (1.22, .47, .46)),
    ("02-linha-da-vida.png", 8.1, 14.9, (1.25, .38, .56), (1.25, .62, .56)),
    ("03-memorias.png",     14.9, 23.5, (1.18, .40, .45), (1.05, .52, .50)),
    ("04-caixa.png",        23.5, 33.4, (1.00, .50, .50), (1.07, .50, .52)),
    ("05-grafo.png",        33.4, 37.0, (1.22, .50, .48), (1.02, .50, .50)),
    ("06-video.png",        37.0, 44.2, (1.04, .50, .50), (1.22, .58, .52)),
    ("07-maos.png",         44.2, 49.5, (1.20, .52, .58), (1.05, .50, .52)),
    ("08-final.png",        49.5, DUR,  (1.00, .50, .50), (1.06, .52, .50)),
]
TRANS = 0.40  # duracao da transicao (push lateral) no inicio de cada cena

# ----------------------------------------------------------------------------
# Letterings: t_in, t_out, ancora (x, y), alinhamento, estilo, linhas
# estilo "y" = faixa amarela + texto azul | "n" = faixa azul + texto papel
# ----------------------------------------------------------------------------
CAPS = [
    (0.8,   4.9, (110, 800), "l", "y", ["Toda família tem", "uma gaveta assim."]),
    (5.1,   7.9, (110, 800), "l", "n", ["E uma carta que", "ninguém terminou."]),
    (8.5,  11.6, (110, 120), "l", "y", ["Uma vida inteira", "construindo uma história."]),
    (11.8, 14.7, (110, 120), "l", "n", ["Quase ninguém organiza", "o que ela vai deixar."]),
    (15.3, 19.2, (110, 800), "l", "n", ["Quando uma geração se vai,", "não se perde só o patrimônio."]),
    (19.5, 23.3, (110, 800), "l", "y", ["Perdem-se as vozes,", "os conselhos, as respostas."]),
    (26.3, 33.2, (110, 330), "l", "y", ["Um lugar seguro para", "o que você construiu."]),
    (33.8, 36.8, (1810, 830), "r", "y", ["Você decide quem", "recebe o quê. E quando."]),
    (37.3, 40.5, (1810, 80), "r", "y", ["Um vídeo para o seu filho,", "aos 18 anos."]),
    (40.7, 44.0, (1810, 80), "r", "n", ["Uma carta para os netos", "que você ainda nem conheceu."]),
    (44.6, 49.3, (110, 90), "l", "n", ["Não é sobre o fim."]),
    (46.3, 49.3, (110, 200), "l", "y", ["É sobre cuidar, hoje,", "de quem você ama."]),
]
# "Chips" da cena 4 (o que o produto reune), sincronizados com a locucao
CHIPS = [(29.7, "bens"), (30.4, "documentos"), (31.5, "memórias"), (32.2, "mensagens")]
CHIPS_OUT = 33.2

CAP_FONT = font(F_BLACK, 62)
PAD_X, PAD_Y, LINE_GAP = 26, 12, 10


def line_sprite(text, style, fnt=CAP_FONT):
    """Faixa de marca-texto com o texto dentro (RGBA)."""
    bg, fg = (YELLOW, NAVY) if style == "y" else (NAVY, PAPER)
    l, t, r, b = fnt.getbbox(text)
    asc, desc = fnt.getmetrics()
    w, h = r + PAD_X * 2, asc + desc + PAD_Y * 2
    im = Image.new("RGBA", (w, h), bg + (255,))
    ImageDraw.Draw(im).text((PAD_X, PAD_Y), text, font=fnt, fill=fg)
    return im


CAP_SPR = [[line_sprite(tx, st) for tx in lines] for (_, _, _, _, st, lines) in CAPS]
CHIP_FONT = font(F_BLACK, 46)
CHIP_SPR = [line_sprite(tx, "n", CHIP_FONT) for _, tx in CHIPS]


def paste_wipe(frame, spr, x, y, p, align="l", alpha=1.0):
    """Cola a faixa revelando da esquerda (ou direita) para simular marca-texto."""
    if p <= 0 or alpha <= 0:
        return
    w, h = spr.size
    vis = max(1, int(w * ease(p)))
    if align == "l":
        part, px = spr.crop((0, 0, vis, h)), x
    else:
        part, px = spr.crop((w - vis, 0, w, h)), x - vis
    if alpha < 1:
        part = part.copy()
        part.putalpha(int(255 * alpha))
    frame.paste(part, (int(px), int(y)), part)


def draw_caps(frame, t):
    for (t_in, t_out, (x, y), al, _st, _lines), sprs in zip(CAPS, CAP_SPR):
        if not (t_in <= t < t_out):
            continue
        alpha = min(1.0, (t_out - t) / 0.2)          # saida rapida
        for i, spr in enumerate(sprs):
            p = (t - t_in - i * 0.16) / 0.38
            yy = y + i * (spr.size[1] + LINE_GAP)
            xx = x + (14 * i if al == "l" else -14 * i)   # leve desalinhamento "recortado"
            paste_wipe(frame, spr, xx, yy, p, al, alpha)
    # chips
    cx, cy = 110, 560
    for (t_in, _), spr in zip(CHIPS, CHIP_SPR):
        if t_in <= t < CHIPS_OUT:
            p = ease((t - t_in) / 0.3)
            alpha = min(1.0, (CHIPS_OUT - t) / 0.2)
            paste_wipe(frame, spr, cx, cy + (1 - p) * 24, 1.0, "l", alpha * p)
        cx += spr.size[0] + 18
        if cx > 700:                                  # quebra em duas linhas
            cx, cy = 110, cy + spr.size[1] + 16


# ---- marca -------------------------------------------------------------------
def logo_sprite(size, color):
    f = font(F_BLACK, size)
    l, t, r, b = f.getbbox("lastro")
    dot = int(size * 0.17)
    im = Image.new("RGBA", (r + dot * 2 + 20, int(size * 1.25)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((0, 0), "lastro", font=f, fill=color)
    base = f.getmetrics()[0]
    d.ellipse((r + 8, base - dot + 2, r + 8 + dot, base + 2), fill=YELLOW)
    return im


LOGO_BIG = logo_sprite(230, NAVY)
LOGO_TAG_INNER = logo_sprite(84, PAPER)
LOGO_TAG = Image.new("RGBA", (LOGO_TAG_INNER.size[0] + 60, 128), NAVY + (255,))
LOGO_TAG.paste(LOGO_TAG_INNER, (30, 8), LOGO_TAG_INNER)
TAG_FONT, FOOT_FONT = font(F_SEMI, 50), font(F_SEMI, 24)
TAGLINE = ["Porque a sua história", "não termina em você."]


def draw_brand(frame, t):
    # etiqueta da marca quando o produto entra (cena 4)
    if 23.9 <= t < 33.2:
        alpha = min(1.0, (33.2 - t) / 0.2)
        paste_wipe(frame, LOGO_TAG, 110, 170, (t - 23.9) / 0.4, "l", alpha)
    # cartela final
    if t >= 50.0:
        d = ImageDraw.Draw(frame)
        p = ease((t - 50.0) / 0.5)
        lg = LOGO_BIG.copy()
        lg.putalpha(lg.getchannel("A").point(lambda a: int(a * p)))
        frame.paste(lg, (150, int(300 + (1 - p) * 30)), lg)
        # sublinhado amarelo desenhado a mao (wipe)
        pu = ease((t - 50.5) / 0.6)
        if pu > 0:
            d.rounded_rectangle((154, 590, 154 + int(700 * pu), 606), radius=8, fill=YELLOW)
        for i, ln in enumerate(TAGLINE):
            pt = ease((t - 51.2 - i * 0.25) / 0.5)
            if pt > 0:
                col = tuple(int(PAPER[k] + (NAVY[k] - PAPER[k]) * pt) for k in range(3))
                d.text((156, 650 + i * 68 + (1 - pt) * 16), ln, font=TAG_FONT, fill=col)
        pf = ease((t - 53.0) / 0.6)
        if pf > 0:
            col = tuple(int(PAPER[k] + (120 - PAPER[k]) * pf) for k in range(3))
            d.text((156, 930), "Conceito de produto em validação. Imagens ilustrativas geradas por IA.",
                   font=FOOT_FONT, fill=col)


# ---- camera ------------------------------------------------------------------
_cache = {}


def src(name):
    if name not in _cache:
        _cache.clear()
        _cache[name] = Image.open(IMG / name).convert("RGB")
    return _cache[name]


_cache2 = {}


def src2(name):  # segunda imagem viva durante transicoes
    if name not in _cache2:
        _cache2.clear()
        _cache2[name] = Image.open(IMG / name).convert("RGB")
    return _cache2[name]


def shot(scene, t, loader=src):
    name, t0, t1, a, b = scene
    im = loader(name)
    k = min(max((t - t0) / (t1 - t0), 0), 1)
    k = k * k * (3 - 2 * k) * 0.6 + k * 0.4          # movimento suave, sem parar
    z = a[0] + (b[0] - a[0]) * k
    cx = a[1] + (b[1] - a[1]) * k
    cy = a[2] + (b[2] - a[2]) * k
    iw, ih = im.size
    cw, ch = iw / z, ih / z
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


rng = np.random.default_rng(7)
GRAIN = [rng.normal(0, 5.5, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]


def render(t):
    idx = max(i for i, s in enumerate(SCENES) if t >= s[1])
    sc = SCENES[idx]
    frame = shot(sc, t)
    if idx > 0 and t - sc[1] < TRANS:                 # push lateral com faixa amarela
        p = ease((t - sc[1]) / TRANS)
        prev = shot(SCENES[idx - 1], t, src2)
        canvas = Image.new("RGB", (W, H), YELLOW)
        off = int(W * p)
        canvas.paste(prev, (-off, 0))
        canvas.paste(frame, (W - off + 36, 0))
        frame = canvas
    draw_caps(frame, t)
    draw_brand(frame, t)
    # grao de papel a 12 fps (textura "viva" de colagem)
    g = GRAIN[int(t * 12) % len(GRAIN)]
    arr = np.asarray(frame, dtype=np.float32)
    arr += np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)[:, :, None]
    # fade de abertura e encerramento
    fade = min(1.0, t / 0.5, (DUR - t) / 0.6)
    if fade < 1:
        arr = arr * max(fade, 0) + np.array(PAPER, dtype=np.float32) * (1 - max(fade, 0))
    return np.clip(arr, 0, 255).astype(np.uint8)


# ---- trilha (sintese propria, sem direitos de terceiros) ------------------------
def make_music(path, sr=44100):
    n = int(DUR * sr)
    tt = np.arange(n) / sr
    out = np.zeros(n, dtype=np.float64)
    chords = [[48, 55, 64, 67, 74], [45, 52, 60, 64, 71], [41, 53, 57, 60, 64], [43, 55, 59, 62, 69]]
    bar = 4.0
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
    for b in range(int(DUR / bar) + 1):
        ch = chords[b % 4]
        t0 = b * bar
        loc = tt - t0
        m = (loc >= 0) & (loc < bar + 1.5)
        env = np.clip(loc[m] / 1.2, 0, 1) * np.clip((bar + 1.5 - loc[m]) / 1.5, 0, 1)
        for note in ch[:3]:                            # colchao
            out[m] += 0.05 * env * np.sin(2 * np.pi * hz(note) * loc[m])
        for i, note in enumerate([ch[2], ch[3], ch[4], ch[3], ch[2] + 12, ch[4], ch[3], ch[4]]):
            s0 = t0 + i * 0.5                          # notas tipo piano eletrico
            l2 = tt - s0
            mm = (l2 >= 0) & (l2 < 2.5)
            e = np.exp(-l2[mm] * 2.2) * np.clip(l2[mm] / 0.01, 0, 1)
            f = hz(note)
            out[mm] += 0.06 * e * (np.sin(2 * np.pi * f * l2[mm]) + 0.3 * np.sin(4 * np.pi * f * l2[mm]))
    out *= np.clip(tt / 1.5, 0, 1) * np.clip((DUR - tt) / 2.5, 0, 1)
    out = (out / np.abs(out).max() * 0.8 * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())


def main():
    BUILD.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    if "--still" in sys.argv:
        t = float(sys.argv[sys.argv.index("--still") + 1])
        p = BUILD / f"still-{t:.1f}.jpg"
        Image.fromarray(render(t)).save(p, quality=88)
        print(p); return
    music = BUILD / "trilha.wav"
    make_music(music)
    out = OUT / "lastro-vox-60s.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(AUD / "narracao-a.mp3"), "-i", str(AUD / "narracao-b.mp3"), "-i", str(music),
           "-filter_complex",
           f"[1:a]adelay={int(A_START*1000)}:all=1[a];[2:a]adelay={int(B_START*1000)}:all=1[b];"
           "[a][b]amix=inputs=2:normalize=0,asplit[vo][sc];"
           "[3:a]volume=0.55[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=500[md];"
           "[vo][md]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[aout]",
           "-map", "0:v", "-map", "[aout]", "-t", str(DUR),
           "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for i in range(total):
        ff.stdin.write(render(i / FPS).tobytes())
        if i % 300 == 0:
            print(f"frame {i}/{total}", flush=True)
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
