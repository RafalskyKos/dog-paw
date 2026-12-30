"""Does the leg still help if the dog, the foot or the vest differ from what was assumed? The leg is not retuned: this is what happens when a measurement is wrong.
Every variation is lived with: 12 known gaits without a prosthesis and 12 with it are practised further in it, then judged on new conditions. Help = effort without minus effort with (none and leg have different gaits, so the two groups are not pairs).
usage: otherdog.py v0.23 none_gaits.json leg_gaits.json -p walk|calm [-only lighter,heavier] [-g 6] [-n 12] [-w 10] [-o out.json]"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'sim3d'))
from paces import *
from paired import own
VAR = {'as assumed': {}, 'lighter 15 %': dict(mass=.815), 'heavier 15 %': dict(mass=1.185), 'soft foot': dict(foot=.7), 'stiff foot': dict(foot=1.4), 'loose vest': dict(vest=.6), 'firm vest': dict(vest=1.5), 'leg 10 mm long': dict(short=-10.), 'leg 10 mm short': dict(short=10.)}      # mass scales the trunk only, so .815 and 1.185 of it make 15 % of the whole dog
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; p = opt('-p', 'walk'); v = PACE[p]; D = design(a[1]); vest_stiffness(D); T0 = time.time(); N = opt('-n', 12); f = lambda r: float(np.mean([q[0] for q in r]))
    V = {k: c for k, c in VAR.items() if '-only' not in a or any(k.startswith(o) for o in opt('-only', '').split(','))}
    G = {n: [np.clip(x, LOW, HIGH) for m, q, x, _ in json.loads(Path(s).read_text()) if q == p and m == n][:N] for n, s in (('none', a[2]), (a[1], a[3]))}; print({n: len(g) for n, g in G.items()}, flush=True); assert min(map(len, G.values())) >= 2
    def mix(c, w):      # the disturbances of the usual test come on top of the variation
        q = dict(w[0] or {}); [q.__setitem__(k, q.get(k, dict(short=0.).get(k, 1.))+y if k == 'short' else q.get(k, 1.)*y) for k, y in c.items()]; return q, *w[1:]
    W = [(None, v, 1.), (dict(mu=.55, vest=.85), v*1.1, 1.)]; NEW = [(None, v, 1.), (dict(mu=.8, short=1.), v*.9, 1.03), (dict(mu=.6, foot=1.1), v*1.05, .97), (dict(mu=.7, short=-1.), v*.95, 1.), (dict(mu=.55, foot=.9), v*1.1, 1.02)]
    # what does not touch a dog without a prosthesis is not computed twice for it
    for_none = {k: 'as assumed' if 'mass' not in c else k for k, c in V.items()}; need = list(dict.fromkeys(for_none.values())); R_ = [('none', k, i) for k in need for i in range(len(G['none']))]+[(a[1], k, i) for k in V for i in range(len(G[a[1]]))]
    ES = [cma.CMAEvolutionStrategy((G[n][i]-LOW)/(HIGH-LOW), .05, dict(bounds=[0, 1], popsize=12, seed=i+1, randn=own(i+1), verbose=-9)) for n, k, i in R_]; best = [(9e9, G[n][i]) for n, k, i in R_]
    with ProcessPoolExecutor(opt('-w', 10)) as ex:
        def many(J, W): r = list(ex.map(one, [(None if n == 'none' else D, ('FL', 'HL', 'HR'), x, mix(VAR[k], w), 4.) for n, k, x in J for w in W], chunksize=4)); m = len(W); return [r[m*i:m*i+m] for i in range(len(J))]
        best = [(f(z), b[1]) for b, z in zip(best, many([(n, k, b[1]) for (n, k, i), b in zip(R_, best)], W))]
        for g in range(opt('-g', 6)):
            U = [e.ask() for e in ES]; X = [[LOW+np.array(u)*(HIGH-LOW) for u in us] for us in U]; r = many([(n, k, x) for (n, k, i), xs in zip(R_, X) for x in xs], W)
            for i, e in enumerate(ES): c = [f(z) for z in r[12*i:12*i+12]]; e.tell(U[i], c); j = int(np.argmin(c)); best[i] = min(best[i], (c[j], X[i][j]), key=lambda z: z[0])
            print(g+1, f'{time.time()-T0:.0f}s', flush=True)
        r = many([(n, k, b[1]) for (n, k, i), b in zip(R_, best)], NEW)
    E = {}; F = {}; Q = {}
    for (n, k, i), z in zip(R_, r): E.setdefault((n, k), []).append(f(z)); F[n, k] = F.get((n, k), 0)+sum(t is None for _, t in z); Q.setdefault((n, k), []).extend(t for _, t in z if t)
    for k in V:
        x, y = np.array(E['none', for_none[k]]), np.array(E[a[1], k]); d = x.mean()-y.mean(); e = (x.var(ddof=1)/len(x)+y.var(ddof=1)/len(y))**.5; m = lambda n, h, k: np.mean([t[h] for t in Q[n, k]]) if Q.get((n, k)) else float('nan')
        print(f'{k:16} none {x.mean():.2f}, leg {y.mean():.2f} | help {d:+.2f} +- {e:.2f} = {d/e:.1f} errors | falls {F["none", for_none[k]]} and {F[a[1], k]} of {5*len(y)} | peak on the sound front leg {m("none", "fl", for_none[k]):.2f} -> {m(a[1], "fl", k):.2f}, leg carries {m(a[1], "p_mean", k):.2f}', flush=True)
    if '-o' in a: Path(opt('-o', '')).write_text(json.dumps([[n, k, p, b[1].tolist(), f(z)] for (n, k, i), b, z in zip(R_, best, r)]))
