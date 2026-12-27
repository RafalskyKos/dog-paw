"""Loose sleeve over shoulder and elbow: how long must the cloth be so that it never pulls, and what a tight one would cost.
usage: sleeve.py [parts folder] [cuff on the forearm, z mm] [cuff on the mount, z mm]
Side view. A taut thread from the upper to the lower edge, over everything between them, is the hull of the parts: its length is the shortest cloth possible."""
import json, math, sys
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import ConvexHull
R = Path(__file__).resolve().parent.parent; ver = 'v0.21'
P = json.loads((R/f'designs/{ver}.json').read_text()); S, E = np.array(P['S']), np.array(P['E'])
D = Path(sys.argv[1]) if len(sys.argv) > 1 else R/f'out/parts/{ver}/stl'; ZL = float(sys.argv[2]) if len(sys.argv) > 2 else 165.; ZU = float(sys.argv[3]) if len(sys.argv) > 3 else 285.
def rot(p, o, d):                                                              # same sense as checks.rotp
    t = math.radians(d); q = p-o; return o+np.c_[q[:, 0]*math.cos(t)+q[:, 1]*math.sin(t), -q[:, 0]*math.sin(t)+q[:, 1]*math.cos(t)]
def pts(names, lo=-1e9, hi=1e9, y=30):
    out = []
    for n in names:                                                            # corners between the two heights, and the points where edges cross them
        m = trimesh.load(D/f'{n}.stl'); v = m.vertices; a, b = v[m.edges_unique[:, 0]], v[m.edges_unique[:, 1]]; q = [v[(v[:, 2] >= lo) & (v[:, 2] <= hi)]]
        for z in (lo, hi):
            c = (a[:, 2]-z)*(b[:, 2]-z) < 0; q.append(a[c]+(b[c]-a[c])*((z-a[c, 2])/(b[c, 2]-a[c, 2]))[:, None])
        v = np.vstack(q); out.append(v[abs(v[:, 1]) < y][:, [0, 2]] if y else v[:, [0, 2]])
    return np.vstack(out)
fore = pts(['forearm', 'hw_lever_pin'], ZL, y=0); up = pts(['upper', 'hw_elbow_axle', 'hw_stop_pin', 'hw_link_in', 'hw_link_out']); fix = pts(['mount', 'hw_crank_in', 'hw_crank_out', 'hw_shoulder_axle', 'hw_band_pin_in', 'hw_front_pin'], hi=ZU)
lo = fore[fore[:, 1] < ZL+.5]; L = np.array([[lo[:, 0].min(), ZL], [lo[:, 0].max(), ZL]]); hi = fix[fix[:, 1] > ZU-.5]; U = np.array([[hi[:, 0].min(), ZU], [hi[:, 0].max(), ZU]])
def lengths(h, d):
    l = rot(rot(L, E, -d), S, h); q = np.vstack([l, U, rot(rot(fore, E, -d), S, h), rot(up, S, h), fix]); H = q[ConvexHull(q).vertices]; out = []
    for i in (0, 1):                                                           # 0 back, 1 front: walk round the hull from the upper corner to the lower one, on the side away from the other corner
        a = int(np.argmin(np.hypot(*(H-U[i]).T))); b = int(np.argmin(np.hypot(*(H-l[i]).T))); n = len(H); w = []
        for s in (1, -1):
            k, path = a, [H[a]]
            while k != b: k = (k+s) % n; path.append(H[k])
            path = np.array(path); w.append((min(np.hypot(*(path-U[1-i]).T).min(), np.hypot(*(path-l[1-i]).T).min()) > 1, np.hypot(*np.diff(path, axis=0).T).sum()))
        ok = [x for f, x in w if f]; out.append(min(ok) if ok else min(x for _, x in w))
    return out
hs, ds = np.arange(P['stop'][0], P['stop'][1]+.1, 6), np.arange(0, P['flex_max']+.1, 67/12); T = np.array([[lengths(h, d) for d in ds] for h in hs])
if __name__ == '__main__':
    print(f'upper edge {U[0].round()} .. {U[1].round()}, lower edge {L[0].round()} .. {L[1].round()}')
    st = lengths(0, 0)
    for i, n in enumerate(('back', 'front')):
        a = np.unravel_index(T[..., i].argmax(), T[..., i].shape); b = np.unravel_index(T[..., i].argmin(), T[..., i].shape)
        print(f'{n}: standing {st[i]:.0f} mm, longest {T[..., i].max():.0f} at shoulder {hs[a[0]]:.0f} elbow {ds[a[1]]:.0f}, shortest {T[..., i].min():.0f} at {hs[b[0]]:.0f} / {ds[b[1]]:.0f}')
    w = 75.                                                                    # half of the girth, mm: this much cloth is stretched on one side
    for name, k in (('sport knit, .10 N/mm of width at full (100 %) stretch', .10), ('neoprene 2 mm, .5 MPa', 1.0)):
        for i, n in enumerate(('back', 'front')):
            t = lambda h, d: .5*k*w*max(0, lengths(h, d)[i]/st[i]-1)**2*st[i]       # strain energy, N mm
            me = max(abs(t(h, d+2)-t(h, d-2))/math.radians(4)/1000 for h in hs for d in ds[1:-1]); mh = max(abs(t(h+2, d)-t(h-2, d))/math.radians(4)/1000 for h in hs[1:-1] for d in ds)
            print(f'tight sleeve, {name}, {n} side: elbow {me:.2f} N m, shoulder {mh:.2f}')
    for g in (8, 30): print(f'loose sleeve of {g} g (dry / soaked): rubbing at most {g/1000*9.81*.5*.03:.4f} N m, weight on the joint at most {g/1000*9.81*.05:.3f} N m')
