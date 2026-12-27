"""Two legs compared pair by pair: every known gait is practised further with both legs, same start, same random numbers, same number of tries.
The luck of which gait a dog happened to find then cancels out. Starts should come in equal numbers from both legs.
usage: paired.py v0.17 v0.19 gaits.json [-p walk] [-g 10] [-w 10] [-o out.json]   gaits.json as written by paces.py
       paired.py v0.17 -v variants.json gaits.json [-each 7]: changes of one design, every one against the unchanged leg; -each 7: only 7 gaits that drag the leg and 7 that do not; -turn 1: hind paws held to stepping in turn; -plank 15: the dog also practises stepping over a plank of 15 mm"""
from paces import *
def own(seed):
    """its own stream of random numbers: cma draws from the one global stream, so legs in one run got different numbers and the result depended on how many legs were compared (found 2026-12-27)"""
    g = np.random.RandomState(seed); return lambda *n: g.standard_normal(n if n else None)
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; T0 = time.time(); V = json.loads(Path(opt('-v', '')).read_text()) if '-v' in a else None; N = [a[1], *V] if V is not None else a[1:3]; B = design(a[1]); DD = {n: {**B, **V[n]} if V and n in V else design(n) for n in N}; src = a[4] if V is not None else a[3]; [vest_stiffness(D) for D in DD.values()]; p = opt('-p', 'walk'); v = PACE[p]
    G = [(n, np.clip(x, LOW, HIGH)) for n, q, x, _ in json.loads(Path(src).read_text()) if q == p and n in N]; print('starts', {n: sum(g[0] == n for g in G) for n in N}, flush=True)
    lost = [n for n, q, *_ in json.loads(Path(src).read_text()) if q == p and n not in N]; '-drop' in a or not lost or sys.exit(f'{len(lost)} starts belong to {sorted(set(lost))}, not to the compared legs: relabel them or pass -drop')
    W = [(None, v, 1.), (dict(mu=.55, vest=.85), v*1.1, 1.)]+([(dict(bump=opt('-plank', 15.)), v, 1.)] if '-plank' in a else []); NEW = [(None, v, 1.), (dict(mu=.8, short=1.), v*.9, 1.03), (dict(mu=.6, foot=1.1), v*1.05, .97), (dict(mu=.7, short=-1.), v*.95, 1.), (dict(mu=.55, foot=.9), v*1.1, 1.02)]; f = lambda r: float(np.mean([q[0] for q in r]))
    held_back = lambda z: np.mean([t['p_floor'] for _, t in z if t] or [0]) > .9      # never lifts the leg. Time at the rear stop, used before, went blind when the stop was moved
    kind = ['start']*len(G)
    if '-each' in a:
        with ProcessPoolExecutor(opt('-w', 10)) as ex: r = list(ex.map(one, [(DD[N[0]], ('FL', 'HL', 'HR'), x, w, 4.) for _, x in G for w in W[:2]]))
        t = ['drags' if held_back(r[2*i:2*i+2]) else 'swings' for i in range(len(G))]; k = opt('-each', 7); I = [i for c in ('drags', 'swings') for i in [j for j, u in enumerate(t) if u == c][:k]]; print('found', {c: t.count(c) for c in ('drags', 'swings')}, flush=True); G = [G[i] for i in I]; kind = [t[i] for i in I]
    HOLD = (lambda x: held(x, 'turn')) if opt('-turn', 0) else (lambda x: x); G = [(n, HOLD(x)) for n, x in G]
    runs = [[n, i, cma.CMAEvolutionStrategy((x-LOW)/(HIGH-LOW), .05, dict(bounds=[0, 1], popsize=12, seed=i+1, randn=own(i+1), verbose=-9)), (9e9, x)] for i, (_, x) in enumerate(G) for n in N]
    with ProcessPoolExecutor(opt('-w', 10)) as ex:
        def many(J, W): r = list(ex.map(one, [(DD[n], ('FL', 'HL', 'HR'), x, w, 4.) for n, x in J for w in W], chunksize=2)); k = len(W); return [r[k*i:k*i+k] for i in range(len(J))]
        for q, r in zip(runs, many([(q[0], q[3][1]) for q in runs], W)): q[3] = (f(r), q[3][1])
        for g in range(opt('-g', 10)):
            U = [q[2].ask() for q in runs]; X = [[HOLD(LOW+np.array(u)*(HIGH-LOW)) for u in us] for us in U]; r = many([(q[0], x) for q, xs in zip(runs, X) for x in xs], W)
            for i, q in enumerate(runs): c = [f(z) for z in r[12*i:12*i+12]]; q[2].tell(U[i], c); j = int(np.argmin(c)); q[3] = min(q[3], (c[j], X[i][j]), key=lambda z: z[0])
            if g % 3 == 0: print(g+1, f'{time.time()-T0:.0f}s', flush=True)
        r = many([(q[0], q[3][1]) for q in runs], NEW)
    m = len(N); P = np.array([q[3][0] for q in runs]).reshape(-1, m); E = np.array([f(z) for z in r]).reshape(-1, m); falls = np.array([sum(not t for _, t in z) for z in r]).reshape(-1, m).sum(0); drag = np.array([held_back(z) for z in r]).reshape(-1, m); src_ = [g[0] for g in G] if kind[0] == 'start' else kind
    for j, n in enumerate(N): z = [t for i in range(j, len(r), m) for _, t in r[i] if t]; print(f'{n:14}', ' '.join(f'{k} {np.mean([t[k] for t in z]):.2f}' for k in ('fl', 'hind', 'bob_mm', 'rock', 'energy', 'brake', 'p_mean', 'p_peak', 'p_floor', 'fold', 'sh_back', 'scuff')))
    print('effort practised, per dog', dict(zip(N, np.round(P.T, 2).tolist())))
    for j in range(1, m):
        for k, M in (('practised', P), ('unseen', E)): d = M[:, 0]-M[:, j]; e = d.std(ddof=1)/len(d)**.5; print(f'{k}: {N[0]} {M[:, 0].mean():.2f}, {N[j]} {M[:, j].mean():.2f} | {N[j]} easier by {d.mean():.3f} +- {e:.3f} = {d.mean()/e:.1f} errors, in {int((d > 0).sum())} of {len(d)} pairs | by start', {n: round(float(np.mean([y for y, c in zip(d, src_) if c == n])), 3) for n in dict.fromkeys(src_)}, np.round(d, 2).tolist())
    print('falls', dict(zip(N, falls.tolist())), 'of', len(G)*len(NEW), 'each; dogs that drag the leg', {n: {c: f'{sum(drag[i, j] for i in range(len(G)) if src_[i] == c)} of {src_.count(c)}' for c in dict.fromkeys(src_)} for j, n in enumerate(N)})
    Path(opt('-o', 'out/scratch/paired.json')).write_text(json.dumps([[q[0], p, q[3][1].tolist(), f(z)] for q, z in zip(runs, r)]))
