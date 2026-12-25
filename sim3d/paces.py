"""Different paces: calm walk, ordinary walk, trot, run. Every dog finds its own way of moving at each pace.
Control: a sound four-legged dog must walk (paws one by one, on the floor more than half the time) when slow and trot (diagonal pairs) when fast.
A dog this size goes from walk to trot at about 1.1 m/s: v^2/(9.81*0.28 m) = 0.45.
usage: paces.py [-d sound,none,v0.17] [-g 16] [-w 10] [-s 2] [-from 0] [-p trot,walk] [-b v0.17 -v variants.json] [-turn 1] [-o out.json]   -turn 1: the hind paws are held to stepping in turn"""
from gait_check import *
PACE = dict(calm=.45, walk=.9, trot=1.5, run=2.2)
LOW, HIGH = lo.copy(), hi.copy(); LOW[:3] = .28, .28, .28; HIGH[0] = 1.0      # no dog of this size takes more than about 3.5 strides a second, even galloping
def begin(pace):
    P, d = dict(calm=((.8, .65), .68), walk=((.6, .5), .60), trot=((.45, .38), .46), run=((.40, .32), .38))[pace]
    X = [np.array([p, d, d, h, hh, 0, -.02, .02, 0, .02, 0, 0, 0, f]) for p in P for h, hh, f in ((.75, .5, .5), (.5, .5, .5), (.25, .5, .5), (.5, .1, .1), (.5, .9, .1), (.25, .0, .5))]      # walk, trot, pace, two gallops, half-bound
    return X+[np.r_[P[0], d, d, x[3:]] for x in ([q[1] for q in json.loads((R/'sim3d/found_gaits.json').read_text())][2:])]
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; T0 = time.time(); DD = {n: None if n in ('sound', 'none') else design(n) for n in opt('-d', 'sound,none,v0.17').split(',')}; B = design(opt('-b', 'v0.17')); DD.update({n: {**B, **c} for n, c in json.loads(Path(opt('-v', '')).read_text()).items()} if '-v' in a else {}); PP = opt('-p', ','.join(PACE)).split(','); [vest_stiffness(D) for D in DD.values() if D]
    legs = lambda n: L4 if n == 'sound' else ('FL', 'HL', 'HR'); W = lambda v: [(None, v, 1.), (dict(mu=.55, vest=.85), v*1.1, 1.)]; NEW = lambda v: [(None, v, 1.), (dict(mu=.8, short=1.), v*.9, 1.03), (dict(mu=.6, foot=1.1), v*1.05, .97)]
    HOLD = (lambda x: held(x, 'turn')) if opt('-turn', 0) else (lambda x: x)
    with ProcessPoolExecutor(opt('-w', 10)) as ex:
        def many(J, W): r = list(ex.map(one, [(DD[n], legs(n), x, w, 4.) for n, p, x in J for w in W(PACE[p])], chunksize=2)); k = len(W(1.)); return [r[k*i:k*i+k] for i in range(len(J))]
        f = lambda r: float(np.mean([q[0] for q in r])); S = [(n, p, HOLD(np.clip(x, LOW, HIGH))) for n in DD for p in PP for x in begin(p)]; e = [f(r) for r in many(S, W)]; runs = []
        for n in DD:
            for p in PP:
                o = sorted([(e[i], i) for i, s in enumerate(S) if s[:2] == (n, p)]); first = S[o[0][1]][2]; kind = lambda x: apart(x) > .25; other = next((S[i][2] for _, i in o if kind(S[i][2]) != kind(first)), first)
                for k, x in enumerate(((first, other, S[o[1][1]][2], first)*3)[:opt('-s', 2)]): runs.append([n, p, cma.CMAEvolutionStrategy((x-LOW)/(HIGH-LOW), .08, dict(bounds=[0, 1], popsize=12, seed=k+1+opt('-from', 0), verbose=-9)), (9e9, x)])
        for g in range(opt('-g', 16)):
            U = [q[2].ask() for q in runs]; X = [[HOLD(LOW+np.array(u)*(HIGH-LOW)) for u in us] for us in U]; r = many([(q[0], q[1], x) for q, xs in zip(runs, X) for x in xs], W)
            for i, q in enumerate(runs): c = [f(z) for z in r[12*i:12*i+12]]; q[2].tell(U[i], c); j = int(np.argmin(c)); q[3] = min(q[3], (c[j], X[i][j]), key=lambda z: z[0])
            if g % 4 == 3: print(g+1, f'{time.time()-T0:.0f}s', [round(q[3][0], 2) for q in runs], flush=True)
        r = many([(q[0], q[1], q[3][1]) for q in runs], NEW)
        for q, z in zip(runs, r):
            x = q[3][1]; ok = [t for _, t in z if t]; pair = abs(((x[3]+x[4]) % 1+.5) % 1-.5)      # 0: hind right lands together with front left, a trot
            print(f'{q[0]:14} {q[1]:5} effort {f(z):6.2f} falls {len(z)-len(ok)} of {len(z)} | hind apart {apart(x):.2f}, diagonal gap {pair:.2f}, floor time F {x[1]:.2f} H {x[2]:.2f}, period {x[0]:.2f} |', ' '.join(f'{k} {np.mean([t[k] for t in ok]):.2f}' for k in ok[0]) if ok else '', flush=True)
        print('--- mean over dogs: unseen conditions (a fall counts about 20), then the practised ones')
        for n in DD:
            for p in PP: e = [f(z) for q, z in zip(runs, r) if q[:2] == [n, p]]; print(f'{n:14} {p:5} {np.mean(e):.2f} +- {np.std(e, ddof=1)/len(e)**.5:.2f} best {min(e):.2f}', np.round(e, 2).tolist(), '| practised', (lambda u: f'{np.mean(u):.2f} +- {np.std(u, ddof=1)/len(u)**.5:.2f} {np.round(u, 2).tolist()}')([q[3][0] for q in runs if q[:2] == [n, p]]))
        Path(opt('-o', 'out/scratch/paces.json')).write_text(json.dumps([[q[0], q[1], q[3][1].tolist(), f(z)] for q, z in zip(runs, r)]))
