"""Prüft, ob Flügel in Kopf/Körper/Arme/Beine ragen: python3 check.py [ids...]  (ENV DEFS)"""
import json, math, sys, os
import numpy as np
DEFS = os.environ.get('DEFS', '/home/claude/qeekers-client/launcher/resources/cosmetics.json')
defs = {d['id']: d for d in json.load(open(DEFS))['cosmetics']} if os.path.exists(DEFS) else {}
D = math.pi / 180
def Rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def wave(shape, x):
    if shape == 'flap':
        p = ((x / (2*math.pi)) % 1 + 1) % 1
        return math.cos(math.pi*p/0.35) if p < 0.35 else -math.cos(math.pi*(p-0.35)/0.65)
    if shape == 'noise': return (math.sin(x)+0.5*math.sin(2.3*x+1.7)+0.25*math.sin(4.1*x+3.1))/1.75
    return math.sin(x)
def cube_pts(c):
    x, y, z = c['from']; w, h, d = c['size']
    if abs(w) * abs(h) > 9 and abs(d) <= 1.2 and 'f' in c.get('faces', {}): return np.zeros((0, 3))  # Bild-Platte: Pixelkanten zählen
    pts = np.array([[x+i*w, y+j*h, z+k*d] for i in (0, .5, 1) for j in (0, .25, .5, .75, 1) for k in (0, 1)], float)
    if c.get('rot'):
        a, b, cc = [v*D for v in c['rot']]
        R = Rx(a) @ Ry(b) @ Rz(cc); ctr = np.array([x+w/2, y+h/2, z+d/2])
        pts = (pts-ctr) @ R.T + ctr
    return pts
# Körperteile (Hals-Ursprung, y hoch, z vorne), etwas geschrumpft gegen Rundungsfehler
BOX = {'Kopf': ((-4,0,-4),(4,8,4)), 'Körper': ((-4,-12,-2),(4,0,2)), 'ArmL': ((4,-12,-2),(8,0,2)), 'ArmR': ((-8,-12,-2),(-4,0,2)),
       'Beine': ((-4,-24,-2),(4,-12,2))}
def penet(P):
    res = {}
    for n, (lo, hi) in BOX.items():
        lo = np.array(lo)+0.25; hi = np.array(hi)-0.25
        inside = np.all((P > lo) & (P < hi), axis=1)
        if inside.any():
            Q = P[inside]; d = np.minimum(Q-lo, hi-Q).min(axis=1)
            res[n] = float(d.max())
    return res
def pose(def_, t, motion):
    gs = def_['groups']; mats = []
    for g in gs:
        rot = list(g.get('rot', [0,0,0]))
        for o in g.get('osc', []):
            amp = o['amp']*(1+o.get('move',0)*motion); sp = o['speed']*(1+o.get('moveSpeed',0)*motion)
            rot['xyz'.index(o['axis'])] += wave(o.get('shape'), t*sp*2+o.get('phase',0))*amp
        if g.get('moveRot'):
            for k in range(3): rot[k] += g['moveRot'][k]*motion
        if g.get('spin'): rot[1] += t*g['spin']
        R = Rx(rot[0]*D) @ Ry(rot[1]*D) @ Rz(rot[2]*D)
        if g.get('scale'): R = R*g['scale']
        p = np.array(g['pivot'], float)
        if g.get('bob'): p[1] += math.sin(t*g['bob']['speed']*2)*g['bob']['amp']
        par = g.get('parent')
        if par is not None and par < len(mats):
            PR, Pp = mats[par]; mats.append((PR @ R, PR @ p + Pp))
        else: mats.append((R, p))
    return mats
def check(id_, motions=(0, 1)):
    d = defs[id_]; worst = {}
    cps = [[cube_pts(c) for c in g.get('cubes', [])] for g in d['groups']]
    for motion in motions:
        for t in np.arange(0, 6, 0.04):
            mats = pose(d, t, motion)
            for gi, (R, p) in enumerate(mats):
                for P in cps[gi]:
                    for n, v in penet(P @ R.T + p).items():
                        if v > worst.get(n, (0,))[0]: worst[n] = (round(v, 2), motion, round(float(t), 2))
    return worst
if __name__ == '__main__':
    ids = sys.argv[1:] or [k for k, v in defs.items() if v['slot'] == 'wings']
    for i in ids: print(f'{i:24s}', check(i))
