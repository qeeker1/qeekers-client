"""Erzeugt die Emote-Sounds der Mod (assets/qeekers/sounds/emote/*.ogg + sounds.json).
Alle Töne werden hier berechnet – keine fremden Dateien. Braucht numpy und ffmpeg (libvorbis).
Start:  python3 tools/make_sounds.py"""
import json, os, shutil, subprocess, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "mod", "src", "main", "resources", "assets", "qeekers"))
SR = 44100
rng = np.random.default_rng(7)


def env(n, a=0.003, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def tone(f0, f1, length, kind="sine", d=0.15):
    n = int(SR * length); t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / length)
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.sin(ph) if kind == "sine" else 2 / np.pi * np.arcsin(np.sin(ph)) if kind == "tri" else np.sign(np.sin(ph)) * 0.5
    return w * env(n, d=d)


def noise(length, lo, hi, d=0.05):
    n = int(SR * length)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(X, n) / 3 * env(n, d=d)


def mix(*parts):
    n = max(len(p) for p, _ in parts)
    out = np.zeros(n)
    for p, at in parts:
        i = int(at * SR); out[i:i + len(p)] += p[:n - i]
    return out


SOUNDS = {
    "clap": lambda: mix((noise(0.18, 900, 5200, 0.03), 0), (noise(0.12, 1200, 3000, 0.02) * 0.7, 0.008)),
    "slap": lambda: mix((noise(0.2, 300, 2500, 0.04), 0), (tone(180, 90, 0.12, d=0.05) * 0.5, 0)),
    "whoosh": lambda: noise(0.38, 400, 3200, 0.16) * np.sin(np.linspace(0, np.pi, int(SR * 0.38))) * 1.4,
    "pop": lambda: tone(520, 1180, 0.12, "tri", 0.05),
    "fanfare": lambda: mix(*[(tone(f, f, 0.45, "tri", 0.25) * 0.55, i * 0.09) for i, f in enumerate([523, 659, 784, 1047])]),
    "beat": lambda: mix((tone(140, 45, 0.25, d=0.1), 0), (noise(0.06, 3000, 9000, 0.01) * 0.25, 0)),
    "beep": lambda: tone(880, 880, 0.09, "square", 0.06) * 0.6,
}


# ---------- Eigene Musik für die Trend-Emotes (8 Schläge, nahtlos) ----------
M = lambda m: 440 * 2 ** ((m - 69) / 12)


def flt(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / hi) ** 6) * (1 - 1 / (1 + (f / max(lo, 1)) ** 6)); return np.fft.irfft(X, len(x))


def vox(kind, m, d):
    n = int(SR * d); t = np.arange(n) / SR; f = M(m); a = np.minimum(1, t / .006) * np.minimum(1, (d - t) / .02)
    if kind == "bell": return (np.sin(2 * np.pi * f * t + 2.2 * np.sin(2 * np.pi * f * 3.5 * t) * np.exp(-t * 9))) * np.exp(-t * 6) * a
    if kind == "cow": return flt(np.sign(np.sin(2 * np.pi * f * t)) + np.sign(np.sin(2 * np.pi * f * 1.504 * t)), 500, 4200) * np.exp(-t * 9) * a * .6
    if kind == "flute": return (np.sin(2 * np.pi * f * t + .25 * np.sin(2 * np.pi * 5.5 * t)) + .25 * np.sin(4 * np.pi * f * t)) * a * np.exp(-t * 1.2)
    if kind == "pluck": return flt((2 * ((f * t) % 1) - 1) + .5 * np.sin(2 * np.pi * f * t), 100, 5200) * np.exp(-t * 10) * a
    if kind == "pad": return sum(np.sin(2 * np.pi * f * k * t + i) for i, k in enumerate((.997, 1, 1.004, 2.002))) / 3 * np.minimum(1, t / .08) * np.minimum(1, (d - t) / .08)
    if kind == "whistle": return np.sin(2 * np.pi * f * t + .5 * np.sin(2 * np.pi * 5.8 * t) * np.minimum(1, t / .15)) * np.minimum(1, t / .03) * np.minimum(1, (d - t) / .04)
    if kind == "organ": return sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 2, 3, 4)) * .55 * a * np.exp(-t * 3)
    if kind == "hard": return np.tanh(2.6 * sum(2 * ((f * k * t + i * .37) % 1) - 1 for i, k in enumerate((.99, .997, 1.003, 1.01)))) * .6 * a * np.exp(-t * 1.2)
    if kind == "epiano": return (np.sin(2 * np.pi * f * t + 1.1 * np.sin(2 * np.pi * f * t) * np.exp(-t * 5)) + .2 * np.sin(2 * np.pi * f * 14 * t) * np.exp(-t * 25)) * np.exp(-t * 2.2) * a
    if kind == "chip": return (np.sign(np.sin(2 * np.pi * f * t)) * .4 + np.sin(2 * np.pi * f * t + .4 * np.sin(2 * np.pi * 7 * t))) * a * np.exp(-t * 3)
    if kind == "saw": return flt(sum(2 * ((f * k * t + i * .3) % 1) - 1 for i, k in enumerate((.994, 1, 1.006))) / 2, 80, 3400) * a * np.exp(-t * 2)
    return np.tanh((np.sin(2 * np.pi * f * t) + .35 * (2 * ((f * t) % 1) - 1)) * 1.4) * a * np.exp(-t * 1.5)   # Bass


_ir = {}


def hall(x, wet, d=0.35):
    """Hall als Kreisfaltung: der Ausklang läuft vom Ende in den Anfang, die Schleife bleibt nahtlos."""
    n = len(x); L = min(n, int(SR * d * 4)); r = np.random.default_rng(3).standard_normal(L) * np.exp(-np.arange(L) / SR / d); r[:int(.012 * SR)] = 0
    r = flt(r, 250, 5200); r /= np.sqrt((r ** 2).sum()); y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(r, n), n)
    return x + y * wet


def song(bpm, kick, clap, hat, bass, lead, lk, extra=None, chords=None, swing=0.0, n=32, ck="saw", wet=.22, lead2=None, lk2="bell", kg=.95, bg=.42, lg=.30, cg=.10):
    """Muster in 16teln (n je Schleife); bass/lead: (16tel, Ton, Länge in 16teln). Alles läuft im Kreis = nahtlos."""
    s = 60 / bpm / 4; N = int(round(SR * s * n)); drums, tone_, pad = np.zeros(N), np.zeros(N), np.zeros(N)
    def put(bus, x, k, g):
        i = int((k + (swing if k % 2 else 0)) * s * SR); idx = (i + np.arange(len(x))) % N; np.add.at(bus, idx, x * g)
    K = mix((tone(150, 46, .3, d=.12) * 1.1, 0), (noise(.02, 2000, 9000, .005) * .3, 0)); C = mix((noise(.2, 900, 6000, .06), 0), (noise(.05, 900, 6000, .01) * .7, .012)); H = noise(.06, 7000, 16000, .015)
    duck = np.ones(N); t = np.arange(int(SR * .22)); shape = .35 + .65 * (t / len(t)) ** .7
    for k in range(n):
        if kick[k % len(kick)] == "x": put(drums, K, k, kg); i = int(k * s * SR); idx = (i + t) % N; duck[idx] = np.minimum(duck[idx], shape)
        if clap[k % len(clap)] == "x": put(drums, C, k, .9)
        c = hat[k % len(hat)]
        if c in "xo": put(drums, H if c == "x" else noise(.2, 6500, 15000, .07), k, .5 if k % 2 == 0 else .34)
    rep = lambda ev: [(k + o, *r) for o in range(0, n, 32) for k, *r in ev] if ev and n > 32 and max(e[0] for e in ev) < 32 else ev
    for k, m, l in rep(bass): put(pad, vox("bass", m, l * s), k, bg)
    for k, m, l in lead: put(tone_, vox(lk, m, l * s), k, lg)
    for k, m, l in lead2 or []: put(tone_, vox(lk2, m, l * s), k, lg * .7)
    for k, ms, l in rep(chords or []):
        for m in ms: put(pad, vox(ck, m, l * s), k, cg)
    for k, x, g in rep(extra or []): put(drums, x, k, g)
    y = drums + hall(tone_, wet) + hall(pad, wet * .4) * duck
    f = int(.002 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return np.tanh(y * 1.1)


def snare(d=.09): return mix((noise(.18, 700, 8000, d * .6), 0), (tone(210, 170, .1, d=.04) * .8, 0))
def tom(f): return tone(f * 1.5, f, .28, d=.1)
def rim(): return mix((tone(1700, 1650, .03, "square", .008), 0), (noise(.03, 1500, 6000, .006), 0))
def shaker(): return noise(.05, 5000, 14000, .02)
def snap(): return mix((noise(.09, 1500, 5000, .012) * 1.3, 0), (tone(1250, 1100, .05, d=.012) * .5, 0))


jing = lambda: flt(sum(np.sin(2 * np.pi * f * np.arange(int(SR * .14)) / SR) for f in (4100, 5230, 6420, 7600)) / 4, 3000, 12000) * env(int(SR * .14), d=.05)
bub = lambda f: tone(f, f * 2.6, .11, d=.06)
bs = lambda pat, l=2: [(k, m, l) for k, m in pat]
MUSIK = {
    "kung-fu": lambda: song(116, "x...x...", "....x...", "..x.", bs([(0, 38), (3, 38), (6, 41), (8, 43), (11, 43), (14, 41), (16, 38), (19, 38), (22, 36), (24, 33), (27, 36), (30, 36)]),
        [(0, 74, 3), (3, 77, 1), (4, 79, 4), (10, 81, 2), (12, 79, 2), (14, 77, 2), (16, 74, 3), (20, 72, 2), (22, 74, 2), (24, 69, 6)], "flute", extra=[(2, noise(.25, 500, 3500, .1), .8), (6, noise(.25, 500, 3500, .1), .8), (14, noise(.3, 400, 3000, .12), .9), (26, noise(.3, 400, 3000, .12), .9)]),
    "xmas-samba": lambda: song(132, "x..xx..x", "...x..x.", "xxox", bs([(0, 43), (3, 50), (4, 43), (8, 48), (11, 55), (12, 48), (16, 50), (19, 57), (20, 50), (24, 43), (27, 50), (28, 47)]),
        [(0, 79, 2), (3, 83, 1), (4, 86, 2), (6, 83, 2), (8, 84, 2), (11, 88, 1), (12, 84, 3), (16, 81, 2), (19, 78, 1), (20, 81, 2), (22, 84, 2), (24, 83, 2), (26, 81, 2), (28, 79, 4)], "bell", extra=[(k, jing(), .55) for k in range(0, 32, 2)]),
    "scuba": lambda: song(124, "x...", "....x...", "..o.", bs([(2, 41), (5, 41), (6, 44), (10, 41), (13, 39), (14, 41), (18, 37), (21, 37), (22, 41), (26, 39), (29, 39), (30, 36)], 1.6),
        [(0, 68, 1), (3, 72, 1), (6, 75, 2), (11, 72, 1), (16, 68, 1), (19, 73, 1), (22, 77, 2), (27, 75, 1)], "bell", extra=[(k, bub(300 + (k * 97) % 400), .5) for k in (1, 7, 8, 13, 15, 20, 23, 28, 29, 31)], chords=[(0, (65, 68, 72), 3), (6, (65, 68, 72), 2), (16, (61, 65, 68), 3), (22, (63, 67, 70), 2)]),
    "shuffle": lambda: song(128, "x...", "....x...", "xxox", bs([(2, 45), (3, 45), (6, 45), (7, 57), (10, 45), (11, 45), (14, 48), (15, 48), (18, 41), (19, 41), (22, 41), (23, 53), (26, 43), (27, 43), (30, 43), (31, 55)], 1),
        [(0, 81, 1), (3, 81, 1), (6, 84, 1), (8, 88, 2), (11, 86, 1), (14, 84, 2), (16, 81, 1), (19, 81, 1), (22, 84, 1), (24, 86, 2), (27, 83, 1), (30, 79, 2)], "saw", chords=[(0, (69, 72, 76), 4), (8, (69, 72, 76), 3), (16, (65, 69, 72), 4), (24, (67, 71, 74), 4)]),
    "hand-dance": lambda: song(104, "x.....x.x.......", "....x.......x...", "x.x.x.xx", bs([(0, 36), (6, 36), (8, 43), (16, 41), (22, 41), (24, 43)], 4),
        [(0, 76, 2), (2, 79, 2), (4, 84, 3), (8, 83, 2), (10, 79, 3), (14, 76, 2), (16, 77, 2), (18, 81, 2), (20, 84, 3), (24, 86, 2), (26, 83, 2), (28, 79, 4)], "bell", chords=[(0, (60, 64, 67), 7), (8, (59, 64, 67), 7), (16, (60, 65, 69), 7), (24, (59, 62, 67), 7)], swing=.12),
    "aura-flow": lambda: song(92, "x..x..x.x..x....", "....x.......x...", "x.xx", bs([(0, 29), (3, 29), (6, 32), (8, 29), (11, 27), (16, 25), (19, 25), (22, 29), (24, 27), (27, 24)], 3),
        [(0, 77, 1), (2, 77, 1), (3, 80, 1), (6, 77, 1), (8, 84, 1), (10, 82, 1), (12, 80, 2), (16, 77, 1), (18, 77, 1), (19, 73, 1), (22, 77, 1), (24, 75, 1), (26, 80, 1), (28, 79, 2)], "cow"),
    "arm-wave": lambda: song(112, "x..x..x.", "....x...", "x.xx", bs([(0, 40), (3, 52), (4, 40), (7, 50), (10, 40), (12, 43), (14, 45), (16, 36), (19, 48), (20, 36), (23, 47), (26, 38), (28, 38), (30, 50)], 1.5),
        [(1, 71, 1), (4, 76, 2), (7, 79, 1), (9, 78, 1), (12, 74, 2), (17, 71, 1), (20, 76, 2), (23, 83, 1), (25, 81, 1), (28, 78, 3)], "saw", chords=[(0, (64, 67, 71), 2), (8, (64, 67, 71), 2), (16, (60, 64, 67), 2), (24, (62, 66, 69), 2)]),
    "turbo": lambda: song(152, "x...", "..x.", "x.o.", bs([(k, [38, 38, 34, 36][k // 8] + (12 if k % 4 == 2 else 0)) for k in range(0, 32, 2)], 1.5),
        [(0, 86, 1), (2, 89, 1), (3, 86, 1), (5, 93, 1), (6, 91, 2), (8, 89, 1), (10, 86, 1), (12, 88, 1), (14, 89, 2), (16, 82, 1), (18, 86, 1), (19, 82, 1), (21, 89, 1), (22, 86, 2), (24, 84, 1), (26, 88, 1), (28, 91, 1), (30, 96, 2)], "chip"),
}
A = lambda *g: [(k, m, l) for o, ev in g for k, m, l in [(o + e[0], e[1], e[2]) for e in ev]]
MUSIK.update({
    # Trap mit wippender Glocke: zwei Töne hin und her, wie die Hände
    "six-seven": lambda: song(116, "x.....x...x.....", "....x.......x...", "x.xxx.x.x.x.xxxx", bs([(0, 33), (6, 33), (10, 36), (16, 29), (22, 29), (26, 31)], 4),
        A((0, [(0, 76, 3), (4, 81, 3), (8, 76, 3), (12, 81, 3), (16, 77, 3), (20, 81, 3), (24, 76, 1), (25, 81, 1), (26, 76, 1), (27, 81, 1), (28, 84, 3)])), "bell", chords=[(0, (57, 60, 64), 14), (16, (53, 57, 60), 14)], ck="pad", cg=.07, extra=[(4, snap(), .8), (12, snap(), .8), (20, snap(), .8), (28, snap(), .8)]),
    # Verspielte Flöte auf schnellem Funk-Beat
    "criss-cross": lambda: song(132, "x..x..x.x..x....", "...x..x....x..x.", "x.x.", bs([(0, 40), (3, 40), (6, 40), (8, 43), (11, 43), (16, 38), (19, 38), (22, 38), (24, 35), (27, 35), (30, 38)], 2),
        A((0, [(0, 76, 2), (3, 79, 1), (4, 76, 2), (6, 74, 2), (8, 79, 2), (11, 78, 1), (12, 76, 3), (16, 74, 2), (19, 78, 1), (20, 74, 2), (22, 71, 2), (24, 71, 1), (26, 74, 1), (28, 76, 3)]),
          (32, [(0, 83, 2), (3, 83, 1), (4, 81, 2), (6, 79, 2), (8, 83, 2), (11, 86, 1), (12, 83, 3), (16, 81, 2), (19, 78, 1), (20, 81, 2), (22, 74, 2), (24, 71, 1), (25, 74, 1), (26, 78, 1), (27, 81, 1), (28, 88, 4)])), "flute", n=64, extra=[(k, rim(), .5) for k in (2, 5, 10, 13, 18, 21, 26, 29)], lg=.36),
    # Weicher Sommer-House
    "samba-whisk": lambda: song(108, "x..xx..xx..xx..x", "....x.......x...", "xxox", bs([(0, 41), (3, 48), (4, 41), (7, 48), (8, 45), (11, 52), (12, 45), (16, 38), (19, 45), (20, 38), (23, 45), (24, 43), (27, 50), (28, 43)], 2),
        A((0, [(2, 81, 3), (6, 79, 2), (8, 76, 5), (18, 77, 3), (22, 76, 2), (24, 74, 6)]), (32, [(2, 81, 3), (6, 84, 2), (8, 88, 5), (14, 86, 2), (18, 84, 3), (22, 81, 2), (24, 79, 3), (28, 76, 4)])), "epiano", n=64,
        chords=[(0, (65, 69, 72, 76), 3), (6, (65, 69, 72, 76), 2), (8, (64, 67, 69, 72), 5), (16, (62, 65, 69, 72), 3), (22, (62, 65, 69, 72), 2), (24, (62, 65, 67, 71), 6)], ck="epiano", cg=.09, wet=.4, extra=[(k, shaker(), .4) for k in range(0, 32)]),
    # Harter 150er-Beat
    "jumpstyle": lambda: song(150, "x...", "....x...", "..o.", [(k, [33, 33, 29, 31][k // 8], 1.6) for k in range(2, 32, 4)],
        A((0, [(0, 81, 2), (3, 81, 1), (4, 84, 2), (6, 81, 2), (8, 88, 3), (12, 86, 2), (14, 84, 2), (16, 81, 2), (19, 81, 1), (20, 84, 2), (22, 86, 2), (24, 83, 4), (28, 79, 3)]), (32, [(0, 93, 2), (3, 93, 1), (4, 91, 2), (6, 88, 2), (8, 91, 3), (12, 88, 2), (14, 86, 2), (16, 84, 2), (18, 86, 2), (20, 88, 2), (22, 84, 2), (24, 86, 4), (28, 83, 3)])), "hard", n=64, kg=1.15, bg=.5, lg=.16, wet=.35),
    # Synthpop mit springendem Bass
    "hip-groove": lambda: song(100, "x...x...", "....x...", "x.xx", bs([(0, 38), (2, 50), (4, 38), (7, 38), (8, 34), (10, 46), (12, 34), (15, 34), (16, 41), (18, 53), (20, 41), (23, 41), (24, 36), (26, 48), (28, 36), (30, 37)], 1.6),
        A((0, [(0, 77, 2), (3, 76, 1), (4, 74, 3), (8, 77, 2), (11, 79, 1), (12, 81, 3), (16, 84, 2), (19, 81, 1), (20, 79, 3), (24, 76, 2), (26, 77, 2), (28, 79, 3)]), (32, [(0, 86, 3), (4, 84, 1), (6, 81, 2), (8, 82, 3), (12, 81, 1), (14, 77, 2), (16, 81, 2), (18, 79, 2), (20, 77, 3), (24, 76, 1), (25, 77, 1), (26, 79, 1), (28, 73, 4)])), "saw", n=64, chords=[(2, (62, 65, 69), 1.5), (6, (62, 65, 69), 1.5), (10, (58, 62, 65), 1.5), (14, (58, 62, 65), 1.5), (18, (57, 60, 65), 1.5), (22, (57, 60, 65), 1.5), (26, (55, 60, 64), 1.5), (30, (57, 61, 64), 1.5)], cg=.12, lg=.2),
    # Tropisch, Steeldrum-Glocken
    "beach-party": lambda: song(126, "x...", "....x...", "x.ox", bs([(0, 43), (3, 43), (6, 47), (8, 48), (11, 48), (14, 50), (16, 40), (19, 40), (22, 43), (24, 48), (27, 50), (30, 50)], 2),
        A((0, [(0, 79, 1), (3, 83, 1), (6, 86, 2), (8, 84, 1), (11, 79, 1), (14, 76, 2), (16, 79, 1), (19, 83, 1), (22, 88, 2), (24, 86, 2), (27, 84, 1), (28, 81, 3)]), (32, [(0, 91, 1), (3, 90, 1), (6, 86, 2), (8, 88, 1), (11, 84, 1), (14, 79, 2), (16, 83, 1), (18, 86, 1), (19, 88, 1), (22, 91, 2), (24, 90, 1), (26, 88, 1), (27, 86, 1), (28, 90, 3)])), "bell", n=64, wet=.4, chords=[(2, (67, 71, 74), 1.5), (5, (67, 71, 74), 1.5), (10, (64, 67, 72), 1.5), (13, (64, 67, 72), 1.5), (18, (64, 67, 71), 1.5), (21, (64, 67, 71), 1.5), (26, (66, 69, 72), 1.5), (29, (66, 69, 74), 1.5)], ck="pluck", cg=.2, extra=[(k, tom(f), .35) for k, f in ((13, 190), (14, 240), (15, 290), (29, 290), (30, 240), (31, 190))]),
    # Schleichender Zupfbass mit Schnipsen
    "shush": lambda: song(104, "x.......x.x.....", "................", "..x.", bs([(0, 40), (4, 43), (6, 45), (7, 46), (8, 47), (12, 46), (14, 45), (16, 40), (20, 43), (22, 45), (24, 38), (26, 39), (28, 40), (30, 35)], 1.4),
        A((0, [(2, 76, .8), (3, 79, .8), (10, 82, .8), (11, 81, 2), (18, 76, .8), (19, 79, .8), (22, 74, 1), (28, 76, 2)]), (32, [(0, 88, .8), (2, 87, .8), (4, 86, .8), (6, 83, .8), (8, 82, 2), (14, 81, 1), (16, 79, .8), (18, 76, .8), (19, 79, .8), (20, 82, 1), (22, 81, 1), (28, 76, 1), (30, 64, 2)])), "pluck", n=64, bg=.55, lg=.42, wet=.3, extra=[(k, snap(), 1.0) for k in (4, 12, 20, 28)]),
    # Ruhige Klangschalen
    "zen": lambda: song(84, "................", "................", "................", bs([(0, 36), (16, 41)], 15),
        A((0, [(0, 72, 6), (6, 79, 6), (12, 76, 6), (16, 77, 6), (22, 84, 6), (28, 81, 6)]), (32, [(0, 84, 6), (4, 83, 6), (8, 79, 8), (16, 81, 6), (20, 79, 6), (24, 74, 8)])), "bell", n=64, wet=.9, bg=.25, lg=.24, chords=[(0, (60, 64, 67, 71), 16), (16, (60, 65, 69, 72), 16)], ck="pad", cg=.09),
    # Geisterhaftes Pfeifen über Halbtakt-Beat
    "ghost-glide": lambda: song(96, "x.........x.....", "........x.......", "x...x...x..xx.x.", bs([(0, 33), (10, 33), (16, 29), (26, 28)], 6),
        A((0, [(0, 76, 5), (6, 81, 2), (8, 80, 6), (16, 77, 5), (22, 76, 2), (24, 71, 7)]), (32, [(0, 84, 5), (6, 83, 2), (8, 81, 6), (16, 80, 4), (20, 77, 4), (24, 76, 7)])), "whistle", n=64, wet=.75, lg=.24, chords=[(0, (57, 60, 64), 16), (16, (53, 57, 60), 8), (24, (52, 56, 59), 8)], ck="pad", cg=.08, extra=[(k, rim(), .35) for k in (6, 14, 22, 27, 30)]),
    # Warmer R&B
    "smooth-flow": lambda: song(94, "x.....x..x......", "....x.......x...", "x.x.x.xxx.x.x.x.", bs([(0, 41), (6, 41), (9, 48), (16, 40), (22, 40), (25, 45), (28, 38)], 4),
        A((0, [(2, 76, 2), (4, 79, 2), (6, 81, 4), (12, 79, 2), (14, 76, 3), (18, 74, 2), (20, 76, 2), (22, 79, 5), (30, 84, 2)]), (32, [(0, 83, 3), (4, 81, 2), (6, 79, 4), (12, 76, 1), (13, 79, 1), (14, 81, 3), (18, 79, 2), (20, 76, 2), (22, 74, 3), (26, 72, 5)])), "epiano", n=64, chords=[(0, (65, 69, 72, 76), 9), (9, (65, 69, 72, 79), 6), (16, (64, 67, 71, 74), 9), (25, (61, 67, 70, 76), 3), (28, (62, 65, 69, 72), 4)], ck="epiano", cg=.1, wet=.45, swing=.14, lg=.26),
    # Boom-Bap
    "head-nod": lambda: song(88, "x..x......x.x...", "....x.......x...", "x.x.x.x.x.x.x.xx", bs([(0, 38), (3, 38), (10, 41), (12, 36), (16, 34), (19, 34), (26, 33), (28, 33)], 3),
        A((0, [(0, 74, 2), (2, 77, 2), (4, 81, 3), (10, 79, 1), (11, 77, 1), (12, 76, 3), (16, 74, 2), (18, 77, 2), (20, 82, 3), (26, 81, 2), (28, 73, 4)])), "epiano", chords=[(0, (62, 65, 69), 7), (8, (62, 65, 69), 3), (16, (58, 62, 65), 7), (24, (57, 61, 64), 7)], ck="organ", cg=.06, swing=.18, wet=.3, extra=[(4, snare(), .5), (12, snare(), .5), (20, snare(), .5), (28, snare(), .5)]),
    # Traurig-lustige Spieluhr
    "lone-penguin": lambda: song(100, "x.......x.......", "....x.......x...", "..x...x...x...x.", bs([(0, 45), (4, 52), (8, 41), (12, 48), (16, 48), (20, 55), (24, 43), (28, 40)], 3),
        A((0, [(0, 81, 3), (4, 84, 2), (6, 83, 2), (8, 81, 3), (12, 77, 4), (16, 79, 3), (20, 84, 2), (22, 83, 2), (24, 79, 6)]), (32, [(0, 88, 3), (4, 84, 2), (6, 86, 2), (8, 84, 3), (12, 81, 4), (16, 79, 6), (24, 80, 7)])), "bell", n=64, wet=.55, chords=[(2, (69, 72, 76), 1.5), (6, (69, 72, 76), 1.5), (10, (65, 69, 72), 1.5), (14, (65, 69, 72), 1.5), (18, (64, 67, 72), 1.5), (22, (64, 67, 72), 1.5), (26, (62, 67, 71), 1.5), (30, (64, 68, 71), 1.5)], ck="pluck", cg=.16, kg=.7),
    # Trommelkorps + Synth
    "catwalk": lambda: song(120, "x...x...", "....x...", "..o.", bs([(0, 36), (3, 36), (6, 36), (8, 36), (11, 39), (14, 41), (16, 36), (19, 36), (22, 36), (24, 34), (27, 34), (30, 35)], 1.8),
        A((0, [(0, 72, 1), (3, 75, 1), (6, 79, 2), (12, 78, 1), (14, 77, 1), (16, 75, 1), (19, 72, 1), (22, 70, 2), (28, 72, 3)]), (32, [(0, 84, 1), (3, 84, 1), (6, 87, 2), (10, 82, 1), (12, 84, 2), (16, 79, 1), (18, 78, 1), (20, 77, 1), (22, 75, 2), (26, 70, 1), (28, 72, 3)])), "saw", n=64, chords=[(0, (60, 63, 67), 1), (6, (60, 63, 67), 1), (16, (60, 63, 67), 1), (22, (58, 62, 65), 1)], ck="hard", cg=.05, extra=[(k, snare(.04), .32) for k in (1, 2, 3, 5, 7, 9, 10, 11, 13, 14, 15, 17, 18, 19, 21, 23, 25, 26, 27, 28, 29, 30, 31)]),
    # Breakbeat
    "headspin": lambda: song(128, "x.x.......x..x..", "................", "x.x.x.x.x.xxx.x.", bs([(0, 40), (2, 40), (6, 43), (10, 40), (13, 38), (16, 40), (18, 40), (22, 45), (26, 43), (28, 38)], 1.6),
        A((0, [(0, 76, 1), (4, 76, 1), (7, 79, 1), (10, 81, 2), (16, 76, 1), (20, 76, 1), (23, 74, 1), (26, 71, 3)]), (32, [(0, 88, 1), (3, 86, 1), (6, 83, 2), (10, 81, 1), (12, 79, 1), (14, 76, 2), (18, 79, 1), (20, 81, 1), (22, 83, 1), (24, 86, 1), (26, 88, 4)])), "organ", n=64, extra=[(4, snare(), .9), (7, snare(), .3), (9, snare(), .3), (12, snare(), .9), (15, snare(), .3), (20, snare(), .9), (23, snare(), .3), (25, snare(), .35), (28, snare(), .9), (30, snare(), .5), (31, snare(), .4)], lg=.24, wet=.25),
})
for _k, _f in MUSIK.items(): SOUNDS["m-" + _k] = _f


def main():
    os.makedirs(os.path.join(OUT, "sounds", "emote"), exist_ok=True)
    reg = {}
    for name, fn in SOUNDS.items():
        x = fn(); x = x / (np.abs(x).max() + 1e-9) * 0.8
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            w = wave.open(tmp.name, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes()); w.close()
            dst = os.path.join(OUT, "sounds", "emote", f"{name}.ogg")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-c:a", "libvorbis", "-q:a", "4", dst], check=True)
            if name.startswith("m-"):   # der Launcher spielt dieselbe Musik in der Vorschau
                ld = os.path.join(HERE, "..", "launcher", "renderer", "sounds"); os.makedirs(ld, exist_ok=True); shutil.copy(dst, os.path.join(ld, f"{name}.ogg"))
            os.unlink(tmp.name)
        reg[f"emote.{name}"] = {"subtitle": f"qeekers.subtitle.emote", "sounds": [f"qeekers:emote/{name}"]}
    json.dump(reg, open(os.path.join(OUT, "sounds.json"), "w"), indent=1)
    print(f"{len(reg)} Sounds -> {OUT}/sounds")


if __name__ == "__main__":
    main()
