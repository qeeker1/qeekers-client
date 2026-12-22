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
    if kind == "chip": return (np.sign(np.sin(2 * np.pi * f * t)) * .4 + np.sin(2 * np.pi * f * t + .4 * np.sin(2 * np.pi * 7 * t))) * a * np.exp(-t * 3)
    if kind == "saw": return flt(sum(2 * ((f * k * t + i * .3) % 1) - 1 for i, k in enumerate((.994, 1, 1.006))) / 2, 80, 3400) * a * np.exp(-t * 2)
    return np.tanh((np.sin(2 * np.pi * f * t) + .35 * (2 * ((f * t) % 1) - 1)) * 1.4) * a * np.exp(-t * 1.5)   # Bass


def song(bpm, kick, clap, hat, bass, lead, lk, extra=None, chords=None, swing=0.0):
    """Muster in 16teln (32 je Schleife); bass/lead: (16tel, Ton, Länge in 16teln)."""
    s = 60 / bpm / 4; N = int(round(SR * s * 32)); out = np.zeros(N + SR)
    def put(x, k, g):
        i = int((k + (swing if k % 2 else 0)) * s * SR); out[i:i + len(x)] += x[:len(out) - i] * g
    K = mix((tone(150, 46, .3, d=.12) * 1.1, 0), (noise(.02, 2000, 9000, .005) * .3, 0)); C = mix((noise(.2, 900, 6000, .06), 0), (noise(.05, 900, 6000, .01) * .7, .012)); H = noise(.06, 7000, 16000, .015)
    for k in range(32):
        if kick[k % len(kick)] == "x": put(K, k, .95)
        if clap[k % len(clap)] == "x": put(C, k, .9)
        c = hat[k % len(hat)]
        if c in "xo": put(H if c == "x" else noise(.2, 6500, 15000, .07), k, .5)
    for k, m, l in bass: put(vox("bass", m, l * s), k, .42)
    for k, m, l in lead: put(vox(lk, m, l * s), k, .30)
    for k, ms, l in chords or []:
        for m in ms: put(vox("saw", m, l * s), k, .10)
    for k, x, g in extra or []: put(x, k, g)
    out[:SR] += np.concatenate([out[N:], np.zeros(SR)])[:SR] if False else 0
    y = out[:N].copy(); y[:SR // 4] += out[N:N + SR // 4]          # Ausklang an den Anfang falten = nahtlos
    f = int(.004 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return np.tanh(y * 1.1)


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
