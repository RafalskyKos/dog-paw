"""Which feature of a walk makes it trip on the plank: in walks that fall, one number at a time is replaced by the mean of the safe walks.
usage: plank_why.py LEG FALLING_WALKS SAFE_WALKS dogs(4,_s13,..) [-n 8] [-w 10] [-seed 40000] [-only 2,4]   -only: test just these numbers (confirmation on new scenes)"""
from bench import *
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; D = design(a[1]); vest_stiffness(D)
    G = lambda v: {f+str(k): x for f in ('', '_s1') for k, x in enumerate(json.loads((R/f'bench/results_v{VERSION}{f}/{v}.json').read_text())['gaits'])}
    bad, safe = G(a[2]), np.mean(list(G(a[3]).values()), 0); I = [int(q) for q in opt('-only', '').split(',') if q] or range(len(safe)); J = []
    S = [s for i in range(opt('-n', 8)) for s in scenes(opt('-seed', 40000)+200*i) if s[1] == 'bump']
    for k in a[4].split(','):
        V = {'as learned': bad[k], 'all safe': list(safe)}
        for i in I: x = list(bad[k]); x[i] = float(safe[i]); V[f'number {i}'] = x
        J += [((n, k), (D, x, x, s)) for n, x in V.items() for s in S]
    with ProcessPoolExecutor(opt('-w', 10)) as ex: r = list(ex.map(scene, [j for _, j in J], chunksize=4))
    for n in dict.fromkeys(q[0] for q, _ in J):
        c = {k: sum(m.get('fell') is not None for (q, _), m in zip(J, r) if q == (n, k)) for k in a[4].split(',')}; print(f'{n:11} falls {sum(c.values())} of {len(S)*len(c)}', c, flush=True)
