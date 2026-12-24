"""Fair check of variants on scenes no search has seen: every dog learns to walk again with the same number of tries from the same starting walks,
then many lyings with free and with stiff joints. Difference to the unchanged design is taken dog by dog. Not a replacement for bench.py.
usage: fresh.py v0.17 variants.json [-s 5] [-from 40] [-gaits extra.json] [-w 9]   variants: {"name": {"param": value}}"""
from explore import *
from concurrent.futures import as_completed
def lie(a): n, D, x, xn, s, f = a; m = scene((dict(D, joint_friction=f) if f else D, x, xn, s)); return n, f, m.get('fell') is not None or not m.get('up_ok'), m.get('lie_peak', 2), m.get('rest', 9)
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; B = design(a[1]); vest_stiffness(B); V = {'base': B, **{n: apply(B, c) for n, c in json.loads(Path(a[2]).read_text()).items()}}
    for D in V.values(): vest_stiffness(D)
    s0 = opt('-from', 40); S = range(s0, s0+opt('-s', 5)); lib = LIB+(json.loads(Path(opt('-gaits', '')).read_text()) if '-gaits' in a else []); base = json.loads((R/f'bench/results_v{VERSION}/none.json').read_text()); Q = {n: {} for n in V}; t = time.time()
    with ProcessPoolExecutor(opt('-w', 9)) as ex:
        for f in as_completed([ex.submit(quick, (n, D, s, base, lib)) for s in S for n, D in V.items()]): n, s, tot, g, r = f.result(); Q[n][s] = (tot, g, r); print(f'{n} s{s} {tot}', r['which'], flush=True)
        L = list(ex.map(lie, [(n, V[n], np.array(Q[n][s][2]['gait']), np.array(base['gaits'][s % 3]), q, f) for n in V for s in S for q in scenes(s*1000+500) if q[1] == 'lie' for f in (0, .5)], chunksize=4))
    print(f'--- {time.time()-t:.0f}s'); d = lambda n, f: np.array([f(Q[n][s])-f(Q['base'][s]) for s in S]); G = list(Q['base'][s0][1])
    for n in V:
        l = [[z for z in L if z[0] == n and z[1] == f] for f in (0, .5)]; w = d(n, lambda q: q[0]); e = lambda z: np.std(z, ddof=1)/len(z)**.5
        print(f"{n:12} {np.mean([q[0] for q in Q[n].values()]):.1f} ({w.mean():+.1f} +- {e(w):.1f}) lying bad {sum(z[2] for z in l[0])}, stiff {sum(z[2] for z in l[1])} of {len(l[0])}, rest {np.median([z[4] for z in l[0]]):.3f} |", ' '.join(f"{k} {np.mean([q[1][k] for q in Q[n].values()]):.0f} ({z.mean():+.1f}+-{e(z):.1f})" for k in G for z in [d(n, lambda q: q[1][k])]))
