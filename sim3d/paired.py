"""Two legs compared pair by pair: every known gait is practised further with both legs, same start, same random numbers, same number of tries.
The luck of which gait a dog happened to find then cancels out. Starts should come in equal numbers from both legs.
usage: paired.py v0.17 v0.19 gaits.json [-p walk] [-g 10] [-w 10] [-o out.json]   gaits.json as written by paces.py"""
from paces import *
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; T0 = time.time(); N = a[1:3]; DD = {n: design(n) for n in N}; [vest_stiffness(D) for D in DD.values()]; p = opt('-p', 'walk'); v = PACE[p]
    G = [(n, np.clip(x, LOW, HIGH)) for n, q, x, _ in json.loads(Path(a[3]).read_text()) if q == p and n in N]; print('starts', {n: sum(g[0] == n for g in G) for n in N}, flush=True)
    W = [(None, v, 1.), (dict(mu=.55, vest=.85), v*1.1, 1.)]; NEW = [(None, v, 1.), (dict(mu=.8, short=1.), v*.9, 1.03), (dict(mu=.6, foot=1.1), v*1.05, .97), (dict(mu=.7, short=-1.), v*.95, 1.), (dict(mu=.55, foot=.9), v*1.1, 1.02)]; f = lambda r: float(np.mean([q[0] for q in r]))
    runs = [[n, i, cma.CMAEvolutionStrategy((x-LOW)/(HIGH-LOW), .05, dict(bounds=[0, 1], popsize=12, seed=i+1, verbose=-9)), (9e9, x)] for i, (_, x) in enumerate(G) for n in N]
    with ProcessPoolExecutor(opt('-w', 10)) as ex:
        def many(J, W): r = list(ex.map(one, [(DD[n], ('FL', 'HL', 'HR'), x, w, 4.) for n, x in J for w in W], chunksize=2)); k = len(W); return [r[k*i:k*i+k] for i in range(len(J))]
        for q, r in zip(runs, many([(q[0], q[3][1]) for q in runs], W)): q[3] = (f(r), q[3][1])
        for g in range(opt('-g', 10)):
            U = [q[2].ask() for q in runs]; X = [[LOW+np.array(u)*(HIGH-LOW) for u in us] for us in U]; r = many([(q[0], x) for q, xs in zip(runs, X) for x in xs], W)
            for i, q in enumerate(runs): c = [f(z) for z in r[12*i:12*i+12]]; q[2].tell(U[i], c); j = int(np.argmin(c)); q[3] = min(q[3], (c[j], X[i][j]), key=lambda z: z[0])
            if g % 3 == 0: print(g+1, f'{time.time()-T0:.0f}s', flush=True)
        r = many([(q[0], q[3][1]) for q in runs], NEW)
    P = np.array([q[3][0] for q in runs]).reshape(-1, 2); E = np.array([f(z) for z in r]).reshape(-1, 2); falls = np.array([sum(not t for _, t in z) for z in r]).reshape(-1, 2).sum(0); drag = np.array([np.mean([t['at_back'] for _, t in z if t] or [0]) > .3 for z in r]).reshape(-1, 2).sum(0)
    for k, M in (('practised', P), ('unseen', E)): d = M[:, 0]-M[:, 1]; e = d.std(ddof=1)/len(d)**.5; print(f'{k}: {N[0]} {M[:, 0].mean():.2f}, {N[1]} {M[:, 1].mean():.2f} | {N[1]} easier by {d.mean():.3f} +- {e:.3f} = {d.mean()/e:.1f} errors, in {int((d > 0).sum())} of {len(d)} pairs | by origin of the start', {n: round(float(np.mean([y for y, g in zip(d, G) if g[0] == n])), 3) for n in N}, np.round(d, 2).tolist())
    print('falls', dict(zip(N, falls.tolist())), 'of', len(G)*len(NEW), 'each; dogs that drag the leg', dict(zip(N, drag.tolist())))
    Path(opt('-o', 'out/scratch/paired.json')).write_text(json.dumps([[q[0], p, q[3][1].tolist(), f(z)] for q, z in zip(runs, r)]))
