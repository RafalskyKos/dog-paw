"""First days: the dog still walks as it does on three legs. Which setting of the same leg disturbs it least?
usage: first.py v0.23 variants.json [-w 10] [-seed 0] [-n 6] [-v .5]   variants: {"name": {changes}}; "band_x", "swing_x" multiply force and stiffness. 10 dogs, their three-legged walks, -n disturbances each; compared dog by dog with the first design and with no prosthesis"""
from bench import *
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; B = design(a[1]); V = {'none': None, a[1]: B}; N, v = opt('-n', 6), opt('-v', .5)
    for n, c in json.loads(Path(a[2]).read_text()).items():
        c = dict(c); D = json.loads(json.dumps(B))
        for k in ('band', 'swing'): x = c.pop(k+'_x', 1.); D[k] = {q: z*x for q, z in D[k].items()}
        V[n] = {**D, **c}
    J = []
    for n, D in V.items():
        D and vest_stiffness(D)
        for f in ('', '_s1'):
            for k, x in enumerate(json.loads((R/f'bench/results_v{VERSION}{f}/none.json').read_text())['gaits']):
                S = [s for i in range(math.ceil(N/6)) for s in scenes(opt('-seed', 0)+200*(k+5*bool(f))+5000*i) if s[1] == 'first'][:N]; J += [(n, (D, x, x, (*s[:3], {**s[3], 'v': v}))) for s in S]
    with ProcessPoolExecutor(opt('-w', 10)) as ex: r = list(ex.map(scene, [j for _, j in J], chunksize=2))
    P = {}
    for n in V:
        m = [q for (k, _), q in zip(J, r) if k == n]; good = [q for q in m if q.get('fell') is None]; e = np.array([ad.effort(q) if q.get('fell') is None else np.nan for q in m]).reshape(-1, N); P[n] = np.nanmean(e, 1); g = lambda f: np.mean([f(q) for q in good])
        t = '' if n == 'none' else ' | '.join(f'against {o} {(P[n]-P[o]).mean():+.3f} +- {(P[n]-P[o]).std(ddof=1)/len(P[n])**.5:.3f}' for o in ('none', a[1]) if o != n)
        print(f"{n:16} fell {len(m)-len(good):2d} of {len(m)} effort {P[n].mean():.2f} speed {g(lambda q: q['v']):.2f} nods {g(lambda q: q['pitch']):.1f} energy {g(lambda q: q['energy']):.2f} | {t}", flush=True)
