"""Quick look: many design variants, each judged by the same dog on a shortened benchmark (no strength, no skin). Only for finding a direction; the full bench decides.
usage: explore.py base.json-name variants.json|- [-w 8]   variants: {"name": {"param": value, "band.F0": 60}}"""
import json, sys, copy, time
from bench import *
def apply(D, ch):
    D = copy.deepcopy(D)
    for k, v in ch.items():
        o = D; *p, l = k.split('.')
        for q in p: o = o[q]
        o[l] = v
    return D
LIB = json.loads((R/'bench/gaits.json').read_text())
class Serial:
    def map(s, f, X, **k): return [f(x) for x in X]
KEEP = ('walk', 'fast', 'first', 'turn', 'shove', 'bump', 'lie', 'stand', 'slip')
def quick(a):
    name, D, seed, base, *lib = a; x, e = ad.learn(D, Serial(), lib[0] if lib else LIB, seed, gens=6, pop=10); xn = base['gaits'][seed % 3]; S = [s for s in scenes(seed*1000+300) if s[1] in KEEP and int(s[0][-1]) < (6 if s[1] == 'walk' else 4 if s[1] == 'lie' else 2)]
    M = [scene((D, x, xn, s)) for s in S]; sc = score(M, None, base['base']); l = [m for m in M if m['kind'] == 'lie']; w = [m for m in M if m['kind'] in ('walk', 'fast')]
    r = sc['raw']; g = sc['groups']; lp = np.mean([m['lie_peak'] for m in l]); up = np.mean([m['up_ok'] for m in l]); rs = max(m['rest'] for m in l); fold = np.mean([m.get('fold_walk', 60) for m in w]); g['lie_down'] = round((.7*clip(lp, 1.5, .5)+.3*clip(np.median([m['rest'] for m in l]), .25, .06))*up, 1)
    g['firm_leg'] = round(clip(fold, 45, 5), 1); W = dict(relief=16, energy=8, natural=8, smooth=8, stable=16, first_steps=6, stand=6, lie_down=10, firm_leg=4); g.setdefault('natural', 0.); t = sum(W[k]*g[k] for k in W)/sum(W.values())
    return name, seed, round(t, 1), g, dict(n=len(S), falls=r['falls'], which=' '.join(r['falls_list']), peak=round(r['front_peak'], 2), mean=round(r['front_mean'], 2), energy=round(r['energy'], 2), share=round(r['share'], 2), pros=round(r.get('pros_peak', 0), 2), roll=round(r['roll'], 1), drift=round(r['drift']), fold=round(fold), lie=round(lp, 2), side=round(float(np.mean([m['pros']['side'] for m in w if 'pros' in m])), 2), gait=list(map(float, x)))
if __name__ == '__main__':
    a = sys.argv; D = design(a[1]); V = json.loads(Path(a[2]).read_text() if a[2] != '-' else sys.stdin.read()); seeds = int(a[a.index('-s')+1]) if '-s' in a else 1; base = json.loads((R/f'bench/results_v{VERSION}/none.json').read_text()); vest_stiffness(D)
    J = [(n, apply(D, c), s, base) for s in range(seeds) for n, c in V.items()]; t = time.time(); res = {}
    from concurrent.futures import as_completed
    with ProcessPoolExecutor(8) as ex:
        for f in as_completed([ex.submit(quick, j) for j in J]): n, s, tot, g, r = f.result(); res.setdefault(n, []).append(tot); print(f'{n:18} s{s} {tot:5}', g, r, flush=True)
    print(f'--- {time.time()-t:.0f}s'); [print(f'{n:18} {np.mean(v):.1f} +- {np.std(v):.1f}', v) for n, v in sorted(res.items(), key=lambda q: -np.mean(q[1]))]
