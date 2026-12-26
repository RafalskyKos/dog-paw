"""Planks again, on scenes no benchmark set has seen, with the dogs of the current benchmark. usage: plank.py v0.17 v0.19 none [-walks v0.19] [-n 8] [-w 10]   -walks: every leg walks the way the dogs of that version learned, to tell the leg from the walk"""
from bench import *
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; J = []; print('walks of', opt('-walks', 'their own dogs'))
    for n in [x for x, y in zip(a[1:], a) if (x == 'none' or x.startswith('v')) and y != '-walks']:
        D = None if n == 'none' else design(n); D and vest_stiffness(D)
        for f in ('', '_s1'):
            for k, x in enumerate(json.loads((R/f'bench/results_v{VERSION}{f}/{opt('-walks', n)}.json').read_text())['gaits']): J += [((n, f+str(k)), (D, x, x, s)) for i in range(opt('-n', 8)) for s in scenes(20000+200*i) if s[1] == 'bump']
    with ProcessPoolExecutor(opt('-w', 10)) as ex: r = list(ex.map(scene, [j for _, j in J], chunksize=4))
    for n in dict.fromkeys(k[0] for k, _ in J):
        d = {}; [d.setdefault(k[1], []).append(m.get('fell') is not None) for (k, _), m in zip(J, r) if k[0] == n]; p = np.array([np.mean(v) for v in d.values()]); print(f'{n}: falls {sum(map(sum, d.values()))} of {sum(map(len, d.values()))}, per dog {p.mean():.3f} +- {p.std(ddof=1)/len(p)**.5:.3f}', {k: sum(v) for k, v in d.items()}, flush=True)
