"""Macht aus den fertigen Mod-Dateien ein kleines Paket für den Launcher: Bilder, Sounds und Modelle, die in jeder
Version gleich sind, liegen nur einmal in gemeinsam.zip. Der Launcher setzt beides beim Start wieder zusammen.
python3 tools/duenn.py launcher/resources/mods"""
import os, sys, zipfile

d = sys.argv[1]
jars = sorted(f for f in os.listdir(d) if f.endswith(".jar"))
if len(jars) < 2: sys.exit("zu wenige Mods, nichts zu tun")
infos = {j: {i.filename: i.CRC for i in zipfile.ZipFile(os.path.join(d, j)).infolist() if not i.is_dir()} for j in jars}
first = infos[jars[0]]
same = {n for n, c in first.items() if n.startswith("assets/") and all(infos[j].get(n) == c for j in jars)}


def copy(src, dst, take):
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as b:
        for i in a.infolist():
            if not i.is_dir() and take(i.filename):
                z = zipfile.ZipInfo(i.filename, (2026, 1, 1, 0, 0, 0)); z.compress_type = i.compress_type
                b.writestr(z, a.read(i))


old = sum(os.path.getsize(os.path.join(d, j)) for j in jars)
copy(os.path.join(d, jars[0]), os.path.join(d, "gemeinsam.zip"), lambda n: n in same)
for j in jars:
    p = os.path.join(d, j); copy(p, p + ".neu", lambda n: n not in same); os.replace(p + ".neu", p)
new = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d))
print(f"{len(jars)} Mods, {len(same)} gemeinsame Dateien, {old // 1048576} MB -> {new // 1048576} MB")
