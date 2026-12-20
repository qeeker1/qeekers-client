"""Erzeugt launcher/resources/emotes.json – Keyframe-Emotes für Launcher-Vorschau und Mod.

Winkel in Grad, Launcher-Raum (y hoch, z vorne), Reihenfolge wie Minecraft (erst x, dann y, dann z):
  Arm/Bein x negativ = nach vorne/oben (-90 waagrecht nach vorne, -180 senkrecht hoch)
  armR z negativ = seitlich nach außen, armL z positiv = seitlich nach außen
  Kopf x positiv = nach unten schauen, y positiv = zur linken Seite des Spielers drehen
  y (Position) = ganzer Körper hoch/runter in Pixeln
Die Mod rechnet um: pitch = x, yaw = -y, roll = -z.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources", "emotes.json"))

BONES = ("head", "body", "armL", "armR", "legL", "legR")


def P(**kw):
    """Pose: nur angegebene Knochen, Rest 0."""
    out = {}
    for k, v in kw.items():
        out[k] = v
    return out


def kf(t, pose):
    return {"t": round(t, 3), **pose}


def loop(period, poses, reps=1):
    """Gleichmäßig verteilte Posen über eine Periode (letzte = erste)."""
    frames = []
    n = len(poses)
    for r in range(reps):
        for i, p in enumerate(poses):
            frames.append(kf(r * period + i * period / n, p))
    frames.append(kf(reps * period, poses[0]))
    return frames


def seq(start, period, poses, reps=1):
    return [dict(f, t=round(f["t"] + start, 3)) for f in loop(period, poses, reps)]


EMOTES = []


def emote(id_, name, rarity, price, frames, loop_=False, step=False, desc=""):
    d = {"id": id_, "name": name, "rarity": rarity, "price": price, "loop": loop_, "frames": frames,
         "duration": frames[-1]["t"]}
    if step: d["step"] = True
    if desc: d["desc"] = desc
    EMOTES.append(d)


# ---------- kostenlos ----------
up = P(armR=[-10, 0, -150], head=[-8, -10, 0])
emote("wave", "Winken", "Normal", 0, [
    kf(0, P()), kf(0.25, up),
    kf(0.5, P(armR=[-10, 0, -125], head=[-8, -10, 4])), kf(0.75, up),
    kf(1.0, P(armR=[-10, 0, -125], head=[-8, -10, 4])), kf(1.25, up),
    kf(1.5, P(armR=[-10, 0, -125], head=[-8, -10, 4])), kf(1.8, up), kf(2.2, P())])

open_ = P(armR=[-75, 0, -18], armL=[-75, 0, 18], head=[6, 0, 0])
shut = P(armR=[-78, 0, 12], armL=[-78, 0, -12], head=[10, 0, 0])
emote("clap", "Klatschen", "Normal", 0, [kf(0, P())] + [kf(0.2 + i * 0.22, open_ if i % 2 == 0 else shut) for i in range(10)] + [kf(2.6, P())])

emote("point", "Zeigen", "Normal", 0, [kf(0, P()), kf(0.25, P(armR=[-92, -8, 0], head=[-4, -8, 0])), kf(1.6, P(armR=[-92, -8, 0], head=[-4, -8, 0])), kf(1.9, P())])

sal = P(armR=[-115, -30, 62], head=[-4, 0, 0])
emote("salute", "Salutieren", "Normal", 0, [kf(0, P()), kf(0.3, sal), kf(1.7, sal), kf(2.0, P())])

tp = P(armR=[0, 0, -90], armL=[0, 0, 90])
emote("tpose", "T-Pose", "Normal", 0, [kf(0, P()), kf(0.35, tp), kf(2.2, tp), kf(2.5, P())])

# ---------- Shop ----------
fp = P(armR=[-128, -10, 42], head=[28, 0, 0])
emote("facepalm", "Facepalm", "Selten", 200, [kf(0, P()), kf(0.35, fp), kf(0.8, P(armR=[-128, -10, 42], head=[32, 0, 5])),
                                               kf(1.3, P(armR=[-128, -10, 42], head=[32, 0, -5])), kf(1.9, fp), kf(2.2, P())])

dab = P(head=[38, -30, 0], armR=[-20, 0, -128], armL=[-105, 0, -48], body=[6, 0, 0])
emote("dab", "Dab", "Selten", 250, [kf(0, P()), kf(0.18, dab), kf(1.4, dab), kf(1.7, P())])

fa = P(armR=[18, 0, -28], armL=[-18, 0, -28], body=[0, 10, 0], legL=[0, 0, -6], legR=[0, 0, -6], head=[0, -6, 0])
fb = P(armR=[-18, 0, 28], armL=[18, 0, 28], body=[0, -10, 0], legL=[0, 0, 6], legR=[0, 0, 6], head=[0, 6, 0])
emote("floss", "Floss", "Episch", 450, loop(0.6, [fa, fb], reps=5), loop_=True)

d1 = P(armR=[-165, 0, -25], armL=[0, 0, 15], head=[-12, -15, 0], legR=[0, 0, -8], y=0.6)
d2 = P(armR=[-40, 0, 25], armL=[-20, 0, 40], head=[15, 10, 0], legL=[0, 0, 8], y=0)
emote("disco", "Disco", "Episch", 450, loop(0.9, [d1, d2], reps=4), loop_=True)

hb1 = P(head=[-28, 0, 0], body=[-6, 0, 0], armR=[-30, 0, -10], armL=[-30, 0, 10])
hb2 = P(head=[42, 0, 0], body=[8, 0, 0], armR=[-50, 0, -10], armL=[-50, 0, 10], y=-0.5)
emote("headbang", "Headbang", "Selten", 300, loop(0.42, [hb1, hb2], reps=7), loop_=True)

z1 = P(armR=[-90, 0, -4], armL=[-92, 0, 4], legR=[22, 0, 0], legL=[-22, 0, 0], head=[8, 0, 12])
z2 = P(armR=[-94, 0, -4], armL=[-88, 0, 4], legR=[-22, 0, 0], legL=[22, 0, 0], head=[8, 0, -12])
emote("zombie", "Zombie", "Selten", 250, loop(1.2, [z1, z2], reps=3), loop_=True)

sit = P(legR=[-90, 8, 0], legL=[-90, -8, 0], armR=[-35, 0, -5], armL=[-35, 0, 5], y=-11)
emote("sit", "Hinsetzen", "Selten", 200, [kf(0, P()), kf(0.4, sit), kf(4.0, sit), kf(4.4, P())])

bow = P(head=[45, 0, 0], body=[18, 0, 0], armR=[-55, 0, 32], armL=[35, 0, 6])
emote("bow", "Verbeugen", "Selten", 200, [kf(0, P()), kf(0.45, bow), kf(1.5, bow), kf(1.9, P())])

c1 = P(armR=[-172, 0, -28], armL=[-172, 0, 28], head=[-18, 0, 0], y=2.5)
c2 = P(armR=[-160, 0, -8], armL=[-160, 0, 8], head=[-10, 0, 0], y=0)
emote("cheer", "Jubeln", "Episch", 350, [kf(0, P())] + seq(0.25, 0.5, [c2, c1], reps=4) + [kf(2.6, P())])

sh = P(armR=[-28, 0, -32], armL=[-28, 0, 32], head=[-6, 0, 14], y=0.5)
emote("shrug", "Schulterzucken", "Selten", 200, [kf(0, P()), kf(0.25, sh), kf(1.2, sh), kf(1.5, P())])

r1 = P(armR=[-90, 0, 0], armL=[0, 0, 0], head=[0, 30, 0])
r2 = P(armR=[0, 0, -90], armL=[-90, 0, 0], head=[0, 0, 0])
r3 = P(armR=[0, 0, 0], armL=[0, 0, 90], head=[0, -30, 0], legR=[-30, 0, 0])
r4 = P(armR=[-180, 0, 0], armL=[-180, 0, 0], head=[-15, 0, 0])
emote("robot", "Roboter", "Episch", 400, loop(2.4, [r1, r2, r3, r4], reps=2), loop_=True, step=True)

h1 = P(armR=[-175, 0, -10], head=[-12, 0, 0], y=0.8)
h2 = P(armR=[-118, 0, -18], head=[-4, 0, 0], y=0)
emote("hype", "Hype", "Selten", 300, [kf(0, P())] + seq(0.25, 0.45, [h2, h1], reps=5) + [kf(2.75, P())])

rm1 = P(legR=[-45, 0, 0], legL=[30, 0, 0], armR=[40, 0, -6], armL=[-45, 0, 6], y=0.6)
rm2 = P(legR=[30, 0, 0], legL=[-45, 0, 0], armR=[-45, 0, -6], armL=[40, 0, 6], y=0)
emote("running-man", "Running Man", "Episch", 450, loop(0.7, [rm1, rm2], reps=4), loop_=True)

vi = P(armR=[-165, 0, -35], armL=[-165, 0, 35], head=[-25, 0, 0], y=1.0)
emote("victory", "Siegerpose", "Legendär", 600, [kf(0, P()), kf(0.25, P(armR=[-120, 0, -20], armL=[-120, 0, 20], y=3)), kf(0.5, vi), kf(2.4, vi), kf(2.8, P())])

pd1 = P(armR=[-10, 0, -40], armL=[-10, 0, 40], body=[0, 0, 8], head=[0, 0, 10], legR=[0, 0, -10], y=0.4)
pd2 = P(armR=[-10, 0, -40], armL=[-10, 0, 40], body=[0, 0, -8], head=[0, 0, -10], legL=[0, 0, 10], y=0)
emote("penguin", "Pinguin-Tanz", "Episch", 400, loop(0.5, [pd1, pd2], reps=6), loop_=True)

ys1 = P(armR=[-170, 0, -35], armL=[-170, 0, 35], y=0)
ys2 = P(armR=[-165, 0, 20], armL=[-170, 0, 35], head=[0, 0, -8])
emote("ymca", "Arme hoch", "Episch", 350, loop(1.0, [ys1, ys2], reps=3), loop_=True)


def main():
    for e in EMOTES:
        for f in e["frames"]:
            for k in list(f):
                if k in BONES: f[k] = [round(v, 2) for v in f[k]]
    json.dump({"emotes": EMOTES}, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"{len(EMOTES)} Emotes -> {OUT}")


if __name__ == "__main__":
    main()
