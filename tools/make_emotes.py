"""Erzeugt launcher/resources/emotes.json – Keyframe-Emotes für Launcher-Vorschau und Mod.

Winkel in Grad, Launcher-Raum (y hoch, z vorne), Reihenfolge wie Minecraft (erst x, dann y, dann z):
  Arm/Bein x negativ = nach vorne/oben (-90 waagrecht nach vorne, -180 senkrecht hoch)
  armR z negativ = seitlich nach außen, armL z positiv = seitlich nach außen (Arm hängt)
  ACHTUNG: zeigt der Arm über x nach oben (x um -150..-180), dreht sich z um: armR z positiv = nach außen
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


def emote(id_, name, rarity, price, frames, loop_=False, step=False, desc="", flow=None):
    frames = sorted(frames, key=lambda f: f["t"])
    # doppelte Zeitpunkte zusammenfassen (letzter gewinnt)
    clean = []
    for f in frames:
        if clean and abs(clean[-1]["t"] - f["t"]) < 1e-6: clean[-1] = f
        else: clean.append(f)
    d = {"id": id_, "name": name, "rarity": rarity, "price": price, "loop": loop_, "frames": clean,
         "duration": clean[-1]["t"]}
    if step: d["step"] = True
    if (loop_ if flow is None else flow) and not step: d["flow"] = True   # fließende Kurve statt Halt bei jeder Pose
    if desc: d["desc"] = desc
    EMOTES.append(d)


def T(*pairs):
    """Zeitleiste: (zeit, pose), ..."""
    return [kf(t, p) for t, p in pairs]


def add(p, **kw):
    """Pose p mit Änderungen: Knochen werden addiert, y wird addiert."""
    out = {k: (list(v) if isinstance(v, list) else v) for k, v in p.items()}
    for k, v in kw.items():
        if k == "y":
            out["y"] = round(out.get("y", 0) + v, 3)
        else:
            base = out.get(k, [0, 0, 0])
            out[k] = [round(base[i] + v[i], 2) for i in range(3)]
    return out


def hold(t0, t1, p, breaths=None, amp=0.35, head=2.5):
    """Pose halten, aber lebendig: leichtes Atmen (y) und Kopf-Nachwippen."""
    n = breaths or max(1, int((t1 - t0) / 0.7))
    out = []
    for i in range(n):
        tm = t0 + (t1 - t0) * (i + 0.5) / n
        out.append(kf(tm, add(p, y=amp if i % 2 == 0 else -amp * 0.3, head=[head if i % 2 == 0 else -head * 0.5, 0, 0])))
    out.append(kf(t1, p))
    return out


R0 = P()

# =====================================================================
# kostenlos
# =====================================================================
# Winken: ausholen -> Arm hoch mit Überschwingen -> 4 Winker aus dem Handgelenk (Kopf neigt mit) -> Arm fällt nach
w_up = P(armR=[-12, 0, -150], armL=[0, 0, 7], head=[-8, -12, 0], body=[0, -4, 0])
w_lo = add(w_up, armR=[0, 0, 26], head=[0, 0, 5])
emote("wave", "Winken", "Normal", 0, T(
    (0, R0),
    (0.16, P(armR=[4, 0, -18], head=[2, -4, 0], body=[0, 3, 0], y=-0.3)),
    (0.36, add(w_up, armR=[-4, 0, -12], y=0.3)),
    (0.5, w_up),
    (0.7, w_lo), (0.9, w_up), (1.1, w_lo), (1.3, w_up), (1.5, w_lo), (1.72, add(w_up, armR=[0, 0, 4])),
    (1.98, P(armR=[-6, 0, -34], head=[-2, -5, 0], y=-0.2)),
    (2.2, P(armR=[3, 0, 3], y=0.1)),
    (2.45, R0)))

# Klatschen: Arme kurz nach hinten (ausholen), dann rhythmisch klatschen, Kopf nickt mit, Körper wippt beim Treffer
c_open = P(armR=[-70, -8, -26], armL=[-73, 8, 24], head=[2, 0, 0])
c_hit = P(armR=[-80, -4, 11], armL=[-77, 4, -11], head=[9, 0, 0], y=-0.35)
fr = [kf(0, R0), kf(0.16, P(armR=[16, 0, -12], armL=[14, 0, 12], y=-0.2)), kf(0.36, c_open)]
t = 0.36
for i in range(9):
    t += 0.12; fr.append(kf(t, add(c_hit, head=[0, (-3 if i % 2 else 3), 0])))
    t += 0.12; fr.append(kf(t, add(c_open, armR=[i % 2 * -3, 0, 0])))
fr += [kf(t + 0.25, P(armR=[-20, 0, -6], armL=[-18, 0, 6], y=-0.1)), kf(t + 0.5, R0)]
emote("clap", "Klatschen", "Normal", 0, fr)

# Zeigen: Kopf schaut zuerst hin, Arm schnellt nach (überschwingt), hält mit leichtem Nachwippen
pt = P(armR=[-92, -10, 0], armL=[4, 0, 4], head=[-5, -14, 0], body=[0, -6, 0])
emote("point", "Zeigen", "Normal", 0,
      T((0, R0), (0.12, P(head=[-3, -12, 0])), (0.22, P(armR=[-26, 0, -12], head=[-4, -14, 0], y=-0.2)),
        (0.36, add(pt, armR=[-9, -3, 0], y=0.2)), (0.48, pt))
      + hold(0.48, 1.7, pt, amp=0.25, head=1.5)
      + T((1.92, P(armR=[-18, 0, -5], head=[-2, -6, 0])), (2.15, P(armR=[3, 0, 2])), (2.35, R0)))

# Salutieren: Haltung annehmen (gerade, Beine zusammen), Hand zackig an die Stirn (Arm seitlich hoch + nach innen)
att = P(y=0.4, legL=[0, 0, -2], legR=[0, 0, 2], armL=[0, 0, -2], head=[-4, 0, 0])
sal = P(armR=[-150, 12, -15], armL=[0, 0, -2], head=[-5, 0, 0], y=0.4, legL=[0, 0, -2], legR=[0, 0, 2])
emote("salute", "Salutieren", "Normal", 0,
      T((0, R0), (0.16, att), (0.32, add(sal, armR=[-8, 4, 0])), (0.42, sal))
      + hold(0.42, 1.8, sal, amp=0.15, head=1.0)
      + T((1.94, P(armR=[10, 0, -6], y=0.3)), (2.12, add(att, armR=[0, 0, 0])), (2.4, R0)))

# T-Pose: kurz runter, dann Arme hoch mit Überschwingen, steif halten, Kopf neigt sich langsam
tp = P(armR=[0, 0, -90], armL=[0, 0, 90], y=0.2)
emote("tpose", "T-Pose", "Normal", 0,
      T((0, R0), (0.18, P(armR=[10, 0, -8], armL=[10, 0, 8], y=-0.3)), (0.42, P(armR=[0, 0, -97], armL=[0, 0, 96], y=0.35)),
        (0.56, tp), (1.2, add(tp, head=[0, 0, 6])), (1.8, add(tp, head=[0, 0, -4])), (2.2, tp),
        (2.45, P(armR=[0, 0, -30], armL=[0, 0, 28])), (2.62, P(armR=[2, 0, 4], armL=[2, 0, -4])), (2.8, R0)))

# =====================================================================
# Shop
# =====================================================================
# Facepalm: kurz aufschauen ("oh nein"), Hand klatscht ins Gesicht, Kopf schüttelt sich, Hand fällt
fp = P(armR=[-124, 26, 0], armL=[6, 0, 4], head=[26, 0, 0], body=[6, 0, 0], y=-0.3)
emote("facepalm", "Facepalm", "Selten", 200,
      T((0, R0), (0.2, P(head=[-12, 0, 0], armR=[8, 0, -8], y=0.2)), (0.42, add(fp, head=[6, 0, 0], armR=[-6, 4, 0])), (0.54, fp),
        (0.8, add(fp, head=[0, 9, 3])), (1.05, add(fp, head=[0, -9, -3])), (1.3, add(fp, head=[0, 8, 2])), (1.55, add(fp, head=[0, -6, -2])),
        (1.75, fp), (2.0, P(armR=[-24, 0, -4], head=[12, 0, 0])), (2.25, P(armR=[4, 0, 2], head=[4, 0, 0])), (2.5, R0)))

# Dab: in die Knie gehen + Arme nach hinten, dann zackig dabben mit Überschwingen, halten, lösen
dab = P(head=[40, -30, 0], armR=[-20, 0, -128], armL=[-104, 0, -50], body=[7, 0, 0], legR=[0, 0, -5], legL=[0, 0, 4], y=-0.3)
emote("dab", "Dab", "Selten", 250,
      T((0, R0), (0.14, P(armR=[22, 0, -12], armL=[20, 0, 10], head=[-6, 0, 0], y=-0.9)),
        (0.27, add(dab, head=[6, -4, 0], armR=[-4, 0, -8], armL=[-6, 0, -4])), (0.38, dab))
      + hold(0.38, 1.35, dab, amp=0.2, head=1.0)
      + T((1.55, P(armR=[-10, 0, -40], armL=[-30, 0, -6], head=[8, -8, 0])), (1.75, P(armR=[4, 0, -2], armL=[4, 0, 2])), (1.95, R0)))

# Floss: Hüfte schwingt gegen die Arme, auf jedem Schlag ein kleines Wippen
fa = P(armR=[20, 0, -30], armL=[-20, 0, -26], body=[0, 12, 0], legL=[0, 0, -8], legR=[0, 0, -8], head=[0, -8, 2])
fm = P(armR=[0, 0, -2], armL=[0, 0, 2], body=[0, 0, 0], y=0.45, head=[-2, 0, 0])
fb = P(armR=[-20, 0, 26], armL=[20, 0, 30], body=[0, -12, 0], legL=[0, 0, 8], legR=[0, 0, 8], head=[0, 8, -2])
emote("floss", "Floss", "Episch", 450, loop(0.56, [fa, fm, fb, fm], reps=5), loop_=True)

# Disco: Arm hoch nach rechts oben / runter über Kreuz, Hüfte federt auf jedem Takt
d1 = P(armR=[-168, 0, 28], armL=[4, 0, 16], head=[-14, -16, 0], body=[0, -8, 0], legR=[0, 0, -9], y=0.7)
d1b = add(d1, y=-0.6, armR=[6, 0, -4])
d2 = P(armR=[-36, 0, 28], armL=[-16, 0, 42], head=[16, 12, 0], body=[0, 8, 0], legL=[0, 0, 9], y=0)
d2b = add(d2, y=-0.6)
emote("disco", "Disco", "Episch", 450, loop(1.0, [d1, d1b, d2, d2b], reps=4), loop_=True)

# Headbang: runter schnell, hoch langsamer; Rock-Arme
hb_up = P(head=[-26, 0, 0], body=[-6, 0, 0], armR=[-40, 0, -14], armL=[-34, 0, 12], y=0.2)
hb_dn = P(head=[44, 0, 0], body=[10, 0, 0], armR=[-56, 0, -10], armL=[-50, 0, 8], y=-0.7, legL=[-4, 0, 0], legR=[-4, 0, 0])
fr = [kf(0, R0)]
t = 0.1
for i in range(8):
    fr.append(kf(t, add(hb_up, head=[0, (-4 if i % 2 else 4), 0])))
    fr.append(kf(t + 0.13, hb_dn))
    t += 0.42
fr.append(kf(t, hb_up))
emote("headbang", "Headbang", "Selten", 300, fr, loop_=True)

# Zombie: steife Arme, schlurfende Schritte, Kopf hängt und pendelt, leicht ungleich
z1 = P(armR=[-88, -4, -6], armL=[-93, 6, 4], legR=[20, 0, 0], legL=[-16, 0, 0], head=[14, 0, 14], body=[6, 4, 0], y=-0.2)
z2 = P(armR=[-95, 3, -2], armL=[-86, -2, 7], legR=[-18, 0, 0], legL=[22, 0, 0], head=[18, 0, -12], body=[6, -4, 0], y=0.1)
emote("zombie", "Zombie", "Selten", 250, loop(1.5, [z1, add(z1, y=0.3, head=[-4, 0, 0]), z2, add(z2, y=-0.3, head=[4, 0, 0])], reps=3), loop_=True)

# Hinsetzen in zwei Phasen: in die Hocke (Arme zum Balancieren), dann ganz runter; umschauen; wieder aufstehen
squat = P(legR=[-48, 6, 0], legL=[-48, -6, 0], armR=[-48, 0, -6], armL=[-44, 0, 6], body=[12, 0, 0], head=[6, 0, 0], y=-5)
sit = P(legR=[-90, 8, 0], legL=[-90, -8, 0], armR=[-32, 0, -5], armL=[-30, 0, 5], y=-11)
emote("sit", "Hinsetzen", "Selten", 200, T(
    (0, R0), (0.35, squat), (0.62, add(sit, y=-0.5, body=[4, 0, 0])), (0.78, sit),
    (1.4, add(sit, head=[-4, 18, 0], y=0.15)), (2.1, add(sit, head=[2, -16, 0])), (2.8, add(sit, head=[-2, 6, 0], y=0.15)), (3.5, sit),
    (3.75, add(sit, body=[14, 0, 0], armR=[-30, 0, 0], armL=[-30, 0, 0])), (4.05, squat), (4.35, P(y=0.2)), (4.55, R0)))

# Verbeugen: Hand auf die Brust, tiefe Verbeugung mit Nachfedern, langsam wieder hoch
bow0 = P(armR=[-55, 0, 32], armL=[10, 0, 2])
bow = P(head=[46, 0, 0], body=[20, 0, 0], armR=[-58, 0, 32], armL=[38, 0, 6], y=-0.6)
emote("bow", "Verbeugen", "Selten", 200, T(
    (0, R0), (0.22, bow0), (0.55, add(bow, head=[6, 0, 0], body=[4, 0, 0], y=-0.2)), (0.7, bow), (1.4, add(bow, y=0.1)),
    (1.75, add(bow0, head=[-4, 0, 0])), (2.0, P(armR=[-10, 0, 4])), (2.2, R0)))

# Jubeln: Anlauf in die Knie, Sprünge mit hochgerissenen Armen (Arme schwingen leicht nach)
c_dn = P(armR=[-150, 0, 12], armL=[-148, 0, -10], head=[-8, 0, 0], legL=[-10, 0, 0], legR=[-10, 0, 0], y=-0.9)
c_up = P(armR=[-176, 0, 30], armL=[-174, 0, -28], head=[-22, 0, 0], y=2.8)
fr = [kf(0, R0), kf(0.18, P(armR=[18, 0, -10], armL=[18, 0, 10], legL=[-14, 0, 0], legR=[-14, 0, 0], y=-1.2))]
t = 0.18
for i in range(4):
    fr.append(kf(t + 0.2, add(c_up, armR=[0, 0, (4 if i % 2 else 0)])))
    fr.append(kf(t + 0.42, c_dn))
    t += 0.5
fr += [kf(t + 0.2, P(armR=[-40, 0, -8], armL=[-40, 0, 8], y=0.1)), kf(t + 0.45, R0)]
emote("cheer", "Jubeln", "Episch", 350, fr)

# Schulterzucken: Schultern hoch (Körper hebt), Arme raus, Kopf kippt; Nachfedern
sh = P(armR=[-30, 0, -34], armL=[-30, 0, 34], head=[-6, 0, 14], y=0.7)
emote("shrug", "Schulterzucken", "Selten", 200, T(
    (0, R0), (0.12, P(y=-0.25)), (0.3, add(sh, y=0.25, armR=[-4, 0, -4], armL=[-4, 0, 4])), (0.42, sh),
    (0.8, add(sh, head=[0, 0, 4])), (1.1, add(sh, head=[0, 0, -2], y=-0.2)), (1.35, P(armR=[-6, 0, -6], armL=[-6, 0, 6], head=[0, 0, 4])), (1.55, R0)))

# Roboter: abgehackte, isolierte Bewegungen (schrittweise), mit kleinen "Einrast"-Rucken
r = [P(armR=[-90, 0, 0], head=[0, 30, 0]),
     P(armR=[-90, 0, 0], armL=[-90, 0, 0], head=[0, 30, 0]),
     P(armR=[0, 0, -90], armL=[-90, 0, 0], head=[0, 0, 0]),
     P(armR=[0, 0, -90], armL=[0, 0, 90], head=[0, -30, 0], y=-0.5),
     P(armR=[-180, 0, 0], armL=[0, 0, 90], head=[-15, -30, 0], legR=[-30, 0, 0]),
     P(armR=[-180, 0, 0], armL=[-180, 0, 0], head=[-15, 0, 0]),
     P(armR=[-90, 90, 0], armL=[-90, -90, 0], head=[0, 0, 0], y=-1),
     P(armR=[0, 0, 0], armL=[0, 0, 0], head=[0, 0, 0])]
emote("robot", "Roboter", "Episch", 400, loop(3.2, r, reps=2), loop_=True, step=True)

# Hype: Faust ausholen und hochstoßen, Körper federt, Kopf geht mit
h_dn = P(armR=[-100, 0, -24], armL=[-20, 0, 8], head=[4, 0, 0], legL=[-6, 0, 0], legR=[-6, 0, 0], y=-0.6)
h_up = P(armR=[-178, 0, 8], armL=[-26, 0, 10], head=[-14, 0, 0], y=1.0)
fr = [kf(0, R0), kf(0.16, P(armR=[-60, 0, -30], y=-0.8))]
t = 0.16
for i in range(5):
    fr.append(kf(t + 0.14, add(h_up, head=[0, (-6 if i % 2 else 6), 0])))
    fr.append(kf(t + 0.42, h_dn))
    t += 0.45
fr += [kf(t + 0.2, P(armR=[-20, 0, -4], y=0.1)), kf(t + 0.4, R0)]
emote("hype", "Hype", "Selten", 300, fr)

# Running Man: Bein vorziehen, über den Boden zurückgleiten; Arme pumpen gegenläufig, Kopf nickt im Takt
rmA = P(legR=[-50, 0, 0], legL=[18, 0, 0], armR=[36, 0, -6], armL=[-50, 0, 6], head=[6, 0, 0], body=[4, 0, 0], y=0.8)
rmA2 = P(legR=[-8, 0, 0], legL=[24, 0, 0], armR=[10, 0, -6], armL=[-20, 0, 6], head=[-2, 0, 0], y=-0.4)
rmB = P(legR=[18, 0, 0], legL=[-50, 0, 0], armR=[-50, 0, -6], armL=[36, 0, 6], head=[6, 0, 0], body=[4, 0, 0], y=0.8)
rmB2 = P(legR=[24, 0, 0], legL=[-8, 0, 0], armR=[-20, 0, -6], armL=[10, 0, 6], head=[-2, 0, 0], y=-0.4)
emote("running-man", "Running Man", "Episch", 450, loop(0.8, [rmA, rmA2, rmB, rmB2], reps=4), loop_=True)

# Siegerpose: Anlauf, Sprung mit Armen in V, Landung mit Nachfedern, stolz halten
vi = P(armR=[-165, 0, 36], armL=[-165, 0, -36], head=[-24, 0, 0], y=0.6)
emote("victory", "Siegerpose", "Legendär", 600,
      T((0, R0), (0.18, P(armR=[20, 0, -10], armL=[20, 0, 10], legL=[-16, 0, 0], legR=[-16, 0, 0], y=-1.3)),
        (0.42, add(vi, y=3.2, armR=[-8, 0, 6], armL=[-8, 0, -6], legL=[-10, 0, 4], legR=[-10, 0, -4])),
        (0.62, add(vi, y=-0.9, legL=[-10, 0, 0], legR=[-10, 0, 0])), (0.78, vi))
      + hold(0.78, 2.4, vi, amp=0.3, head=3)
      + T((2.65, P(armR=[-50, 0, -14], armL=[-50, 0, 14], head=[-6, 0, 0])), (2.85, P(armR=[3, 0, 2], armL=[3, 0, -2])), (3.0, R0)))

# Pinguin: watscheln (Körper kippt zur Standbein-Seite), steife Flossen flattern, Füße abwechselnd
pd1 = P(armR=[-6, 0, -38], armL=[-6, 0, 22], body=[0, 0, 9], head=[0, 0, 12], legR=[0, 0, -10], legL=[-14, 0, 0], y=0.5)
pd1b = add(pd1, armR=[0, 0, 14], armL=[0, 0, -10], y=-0.5)
pd2 = P(armR=[-6, 0, -22], armL=[-6, 0, 38], body=[0, 0, -9], head=[0, 0, -12], legL=[0, 0, 10], legR=[-14, 0, 0], y=0.5)
pd2b = add(pd2, armR=[0, 0, 10], armL=[0, 0, -14], y=-0.5)
emote("penguin", "Pinguin-Tanz", "Episch", 400, loop(0.64, [pd1, pd1b, pd2, pd2b], reps=6), loop_=True)

# Arme hoch: Y – M – C – A mit Wippen auf jedem Buchstaben
Y = P(armR=[-168, 0, 36], armL=[-168, 0, -36], head=[-10, 0, 0], y=0.5)
M = P(armR=[-172, 0, -10], armL=[-172, 0, 10], head=[6, 0, 0], y=-0.3)
Cc = P(armR=[-152, 0, -22], armL=[-48, 0, 12], head=[-4, -14, 0], body=[0, -8, 0], y=0.3)
A = P(armR=[-170, 0, -8], armL=[-170, 0, 8], head=[-14, 0, 0], y=0.6)
emote("ymca", "Arme hoch", "Episch", 350,
      loop(2.0, [Y, add(Y, y=-0.7), M, add(M, y=-0.6), Cc, add(Cc, y=-0.7), A, add(A, y=-0.7)], reps=2), loop_=True)


# =====================================================================
# Trend-Emotes mit eigener Musik (tools/make_sounds.py -> MUSIK). Eigene Bewegungen im Stil aktueller Kurzvideo-Tänze.
# Dauer = 8 Schläge, damit Bewegung und Musik genau zusammen laufen.
# =====================================================================
MUSIC = {}


def trend(id_, name, rarity, price, bpm, poses, beats=8, desc=""):
    """poses gleichmäßig über `beats` Schläge verteilt, Schleife."""
    MUSIC[id_] = (bpm, beats)
    emote(id_, name, rarity, price, loop(beats * 60 / bpm, poses), loop_=True, desc=desc)


def bounce(ps, dn=-0.6, nod=5):
    """Zwischen je zwei Posen ein Wippen auf den Schlag."""
    out = []
    for p in ps: out += [p, add(p, y=dn, head=[nod, 0, 0])]
    return out


def mirror(p):
    sw = {"armL": "armR", "armR": "armL", "legL": "legR", "legR": "legL"}
    return {sw.get(k, k): ([v[0], -v[1], -v[2]] if isinstance(v, list) else v) for k, v in p.items()}


# Kampfkunst: Deckung, Schlag rechts, Schlag links, Tritt, Blocken, Kranich
g_ = P(armR=[-78, -18, 8], armL=[-92, 24, -8], legR=[14, 0, -8], legL=[-14, 0, 8], body=[4, -10, 0], y=-0.9)
pR = add(g_, armR=[-14, 10, -6], armL=[34, 0, 14], body=[2, 26, 0], head=[0, 8, 0], y=-0.3)
pL = add(g_, armL=[-2, -20, 6], armR=[36, 0, -12], body=[2, -18, 0], head=[0, -6, 0], y=-0.3)
kick = P(armR=[-40, 0, -40], armL=[-60, 0, 30], legR=[-98, 0, 0], legL=[8, 0, 2], body=[-12, 0, 0], head=[8, 0, 0], y=0.6)
crane = P(armR=[-20, 0, -122], armL=[-20, 0, 122], legR=[-62, 0, 4], legL=[0, 0, 0], head=[-4, 0, 0], y=1.0)
trend("kung-fu", "Kampfkunst", "Episch", 450, 116, [g_, pR, g_, pL, pR, pL, g_, kick, add(kick, y=-0.5), g_, crane, add(crane, armR=[0, 0, 26], armL=[0, 0, -26]), crane, mirror(kick), g_, g_])

# Weihnachts-Samba: schnelle Schritte, Hüfte, Arme wechseln hoch und runter
s1 = P(armR=[-168, 0, 26], armL=[-28, 0, 40], legR=[-24, 0, 0], legL=[14, 0, 6], body=[0, 14, 4], head=[-8, -10, 6], y=0.7)
s1b = add(s1, legR=[30, 0, -8], legL=[-24, 0, 0], body=[0, -10, -6], y=-0.9)
s2, s2b = mirror(s1), mirror(s1b)
s3 = P(armR=[-160, 0, 44], armL=[-160, 0, -44], legR=[-18, 0, -8], legL=[10, 0, 8], head=[-16, 0, 8], body=[0, 8, 5], y=1.4)
trend("xmas-samba", "Weihnachts-Samba", "Legendär", 600, 132, [s1, s1b, s1, s1b, s2, s2b, s2, s2b, s3, add(s3, y=-1.6), mirror(s3), add(mirror(s3), y=-1.6), s3, add(s3, y=-1.6), mirror(s3), add(s2b, y=0)])

# Tauchgang: Nase zuhalten, Arm winkt nach oben, in Wellen nach unten sinken und wieder auftauchen
u0 = P(armR=[-128, 26, 0], armL=[-172, 0, -14], head=[4, 0, 0], y=0.6)
def dive(d, side): return P(armR=[-128, 26, 0], armL=[-172, 0, -14 + side * 22], legR=[-9 * d, 4, 0], legL=[-9 * d, -4, 0], body=[1.4 * d, 0, side * 6], head=[4, 0, side * 10], y=-1.0 * d)
swim = P(armR=[-84, 0, -58], armL=[-84, 0, 58], legR=[-16, 0, 0], legL=[12, 0, 0], body=[14, 0, 0], head=[-14, 0, 0], y=0.4)
swim2 = P(armR=[-172, 0, 10], armL=[-172, 0, -10], legR=[12, 0, 0], legL=[-16, 0, 0], body=[14, 0, 0], head=[-14, 0, 0], y=0.8)
trend("scuba", "Tauchgang", "Episch", 450, 124, [u0, dive(1, 1), dive(2, -1), dive(3, 1), dive(4, -1), dive(5, 1), dive(4, -1), dive(2, 1), u0, swim2, swim, swim2, swim, swim2, swim, u0])

# Party-Shuffle: T-Step und Kick, Arme pumpen
t1 = P(legR=[-42, 0, -10], legL=[10, 0, 10], armR=[-34, 0, -30], armL=[-58, 0, 20], body=[4, 10, 0], head=[4, -6, 0], y=1.0)
t2 = P(legR=[6, 0, 14], legL=[-4, 0, -12], armR=[-58, 0, -10], armL=[-30, 0, 8], body=[4, -6, 0], head=[-2, 4, 0], y=-0.6)
t3 = P(legR=[-64, 0, 0], legL=[18, 0, 0], armR=[30, 0, -12], armL=[-86, 0, 10], body=[-4, 0, 0], y=1.1)
trend("shuffle", "Party-Shuffle", "Legendär", 600, 128, [t1, t2, mirror(t1), mirror(t2), t1, t2, t3, t2, mirror(t1), mirror(t2), t1, t2, mirror(t1), mirror(t2), mirror(t3), mirror(t2)])

# Handtanz: Welle über die Hände, Rollen, Herz, Zeigen
roll1 = P(armR=[-92, 30, 4], armL=[-72, -30, -4], head=[4, 0, 5], y=0.3)
roll2 = P(armR=[-72, 30, 4], armL=[-92, -30, -4], head=[4, 0, -5], y=-0.3)
hrt = P(armR=[-180, 0, -24], armL=[-180, 0, 24], head=[-8, 0, 10], body=[0, 0, 4], y=0.5)
you = P(armR=[-94, -8, 0], armL=[-30, 0, 30], head=[4, -10, 0], body=[0, -10, 0], y=0.4)
chin = P(armR=[-118, 34, 0], armL=[-118, -34, 0], head=[-6, 0, 14], y=0.2)
trend("hand-dance", "Handtanz", "Episch", 450, 104, [you, add(you, y=-0.7), mirror(you), add(mirror(you), y=-0.7), roll1, roll2, roll1, roll2, hrt, add(hrt, head=[0, 0, -20], body=[0, 0, -8]), hrt, add(hrt, y=-0.7, head=[0, 0, -20]), chin, add(chin, head=[0, 0, -28]), chin, add(chin, y=-0.6)])

# Aura: ganz ruhig, Arme rollen langsam, kaum eine Miene
a1 = P(armR=[-90, 26, -6], armL=[-64, -30, 6], body=[0, 8, 0], head=[8, 6, 0], legR=[0, 0, -5], legL=[0, 0, 5], y=-0.2)
a2 = P(armR=[-60, 30, -4], armL=[-90, -26, 8], body=[0, -8, 0], head=[8, -6, 0], legR=[0, 0, -5], legL=[0, 0, 5], y=0.2)
a3 = P(armR=[-94, 0, -30], armL=[-8, 0, 12], body=[0, 14, 0], head=[10, -16, 0], legR=[0, 0, -5], legL=[0, 0, 5], y=-0.4)
trend("aura-flow", "Aura", "Legendär", 600, 92, [a1, a2, a1, a2, a3, add(a3, armR=[0, 0, 30]), mirror(a3), add(mirror(a3), armL=[0, 0, -30])])

# Welle: Bewegung läuft von einer Hand über die Schultern zur anderen
def wv(a, b, h, bz, y): return P(armR=[0, 0, a], armL=[0, 0, b], head=[0, 0, h], body=[0, 0, bz], y=y)
trend("arm-wave", "Welle", "Episch", 450, 112, [wv(-118, 78, -8, 0, 0), wv(-70, 82, 6, 4, 0.6), wv(-84, 70, 12, 2, 0.9), wv(-92, 112, 6, -4, 0.4), wv(-88, 128, -4, -5, -0.4), wv(-82, 104, -10, -3, 0.3), wv(-96, 76, -12, 0, 0.8), wv(-126, 72, -10, 3, 0.2)])

# Turbo-Tanz: überdreht schnell, Knie hoch, Fäuste kreisen
b1 = P(armR=[-108, 0, -26], armL=[-66, 0, 20], legR=[-66, 0, 0], legL=[6, 0, 0], head=[0, 0, 12], body=[0, 10, 0], y=1.3)
b1b = P(armR=[-66, 0, -14], armL=[-108, 0, 30], head=[8, 0, 0], y=-0.7)
b3 = P(armR=[-174, 0, 22], armL=[-174, 0, -22], legR=[-10, 0, -12], legL=[-10, 0, 12], head=[-14, 0, 0], y=2.4)
trend("turbo", "Turbo-Tanz", "Legendär", 600, 152, [b1, b1b, mirror(b1), mirror(b1b), b1, b1b, mirror(b1), mirror(b1b), b1, b1b, mirror(b1), mirror(b1b), b3, b1b, b3, mirror(b1b)])


# Trends 2025/2026 (tools/trends.py)
import trends
for id_, name, rar, price, bpm, beats, frames in trends.build():
    MUSIC[id_] = (bpm, beats)
    emote(id_, name, rar, price, frames, loop_=True)
emote("salto", "Salto", "Episch", 450, trends.salto(), flow=True)


# Sounds zur Bewegung (Zeit in Sekunden, Name -> sounds/emote/<name>.ogg bzw. Launcher-Ton)
def cues(e):
    fr, id_ = e["frames"], e["id"]
    if id_ in MUSIC: return [{"t": 0.02, "s": "m-" + id_}]   # ganze Musikschleife, startet bei jedem Durchgang neu
    if id_ == "clap":   # Hände treffen sich (Unterarme nach innen)
        return [{"t": f["t"], "s": "clap"} for f in fr if f.get("armL") and f["armL"][2] < 0 and f["t"] > 0.3]
    if id_ == "hype":
        return [{"t": f["t"], "s": "pop"} for f in fr if f.get("armR") and f["armR"][0] <= -170]
    if id_ == "headbang":
        return [{"t": f["t"], "s": "beat"} for f in fr if f.get("armL") and f["armL"][0] <= -50]
    if id_ == "disco":
        return [{"t": round(i * 0.5, 2), "s": "beat"} for i in range(int(e["duration"] / 0.5))]
    if id_ == "robot":
        return [{"t": f["t"], "s": "beep"} for i, f in enumerate(fr) if i % 2 == 1]
    one = {"wave": (0.3, "pop"), "point": (0.3, "pop"), "salute": (0.25, "whoosh"), "tpose": (0.2, "whoosh"),
           "facepalm": (0.42, "slap"), "dab": (0.22, "whoosh"), "sit": (0.3, "whoosh"), "bow": (0.3, "whoosh"),
           "cheer": (0.38, "fanfare"), "shrug": (0.3, "pop"), "victory": (0.42, "fanfare")}
    if id_ == "salto": return [{"t": 0.4, "s": "whoosh"}, {"t": 0.75, "s": "whoosh"}, {"t": 1.18, "s": "slap"}, {"t": 1.45, "s": "fanfare"}]
    return [{"t": one[id_][0], "s": one[id_][1]}] if id_ in one else []


def main():
    for e in EMOTES:
        e["sounds"] = cues(e)
        shot = {"lone-penguin": .06, "zen": .03, "salto": .7, "headspin": .53, "six-seven": .02, "criss-cross": .41, "samba-whisk": .07, "jumpstyle": .13, "beach-party": .44, "shush": .02, "catwalk": .28, "ghost-glide": .2, "smooth-flow": .1, "head-nod": .03, "hip-groove": .6}.get(e["id"])
        if shot is not None: e["shot"] = shot   # schönster Moment fürs Shop-Bild
    for e in EMOTES:
        for f in e["frames"]:
            for k in list(f):
                if k in BONES: f[k] = [round(float(v), 1) for v in f[k]]
                elif k != 't': f[k] = round(float(f[k]), 2)
    json.dump({"emotes": EMOTES}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(EMOTES)} Emotes -> {OUT}")


if __name__ == "__main__":
    main()
