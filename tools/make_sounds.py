"""Erzeugt die Emote-Sounds der Mod (assets/qeekers/sounds/emote/*.ogg + sounds.json).
Alle Töne werden hier berechnet – keine fremden Dateien. Braucht numpy und ffmpeg (libvorbis).
Start:  python3 tools/make_sounds.py"""
import json, os, subprocess, tempfile, wave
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
            os.unlink(tmp.name)
        reg[f"emote.{name}"] = {"subtitle": f"qeekers.subtitle.emote", "sounds": [f"qeekers:emote/{name}"]}
    json.dump(reg, open(os.path.join(OUT, "sounds.json"), "w"), indent=1)
    print(f"{len(reg)} Sounds -> {OUT}/sounds")


if __name__ == "__main__":
    main()
