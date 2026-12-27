"""Pushed sideways at every moment of the stride (the benchmark pushes always at 2.6 s, so a walk always meets the push the same way, which is luck). Every dog walks its own learned walk.
usage: shove.py none v0.17 ... [-F 45,60,75] [-n 12] [-w 10] [-seed 60000] [-json variants.json -walks v0.17] [-walk "name:10-.015,3+.06;..."]   -n: moments per stride; -json: also these designs, with the walks of -walks. -walk: the first design again with numbers of its walks shifted (index and shift). minus: pushed towards the side of the missing leg.
-slip .35,.3,.25: no push, straight walking on a floor of this friction instead, -n different disturbances per dog"""
from bench import *
import re
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; N = opt('-n', 12); SL = '-slip' in a; FF = [float(q) for q in opt('-slip' if SL else '-F', '45,60,75').split(',')]; J = []
    V = {n: (None if n == 'none' else design(n), n) for n, y in zip(a[1:], a) if (n == 'none' or n.startswith('v0')) and y != '-walks'}
    if '-json' in a: V.update({n: (c, opt('-walks', 'v0.17')) for n, c in json.loads(Path(opt('-json', '')).read_text()).items()})
    V = {n: (*q, {}) for n, q in V.items()}
    for w in [q for q in opt('-walk', '').split(';') if q]:
        n, e = w.split(':'); V[n] = (*next(iter(V.values()))[:2], {int(re.match(r'\d+', q)[0]): float(q[re.match(r'\d+', q).end():]) for q in e.split(',')})
    S = [s for i in range(math.ceil(N/3)) for s in scenes(opt('-seed', 60000)+200*i) if s[1] == 'shove' and s[3]['script'][1] > 0][:N]      # disturbances: leg length, grip, bands, vest
    if SL: S = [s for i in range(math.ceil(N/4)) for s in scenes(opt('-seed', 60000)+200*i) if s[1] == 'slip'][:N]
    for n, (D, w, e) in V.items():
        D and vest_stiffness(D)
        for f in ('', '_s1'):
            for k, x in enumerate(json.loads((R/f'bench/results_v{VERSION}{f}/{w}.json').read_text())['gaits']):
                x = [q+e.get(i, 0) for i, q in enumerate(x)]
                if SL: J += [((n, f+str(k), F), (D, x, x, (s[0], s[1], {**s[2], 'mu': F}, s[3]))) for F in FF for s in S]; continue
                J += [((n, f+str(k), g*F), (D, x, x, (s[0], s[1], s[2], {**s[3], 'script': ('shove', g*F, 2.6+j/N*x[0])}))) for F in FF for g in (-1, 1) for j, s in enumerate(S)]
    with ProcessPoolExecutor(opt('-w', 10)) as ex: r = [m.get('fell') is not None for m in ex.map(scene, [j for _, j in J], chunksize=4)]
    base = None
    for n in V:
        p = lambda c: float(np.mean([q for (k, _), q in zip(J, r) if k[0] == n and c(k)])); dogs = list(dict.fromkeys(k[1] for k, _ in J)); d = np.array([p(lambda k: k[1] == g) for g in dogs])
        print(f'{n:14} fell {d.mean():.3f} +- {d.std(ddof=1)/len(d)**.5:.3f} |', ' '.join(f'floor {F} {p(lambda k: k[2] == F):.3f}' for F in FF) if SL else ' '.join(f'{F*g:+.0f} N {p(lambda k: k[2] == F*g):.2f}' for F in FF for g in (-1, 1)), '| dogs', np.round(d, 2), end=' ')
        base = d if base is None else base; print(f'| minus first {(d-base).mean():+.3f} +- {(d-base).std(ddof=1)/len(d)**.5:.3f}', flush=True)
