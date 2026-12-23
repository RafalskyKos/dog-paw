"""Builds bench/gaits.json: long practice (about 1500 tries each) from very different ways of walking, without and with legs of different versions.
The library is the common starting knowledge of every simulated dog. usage: make_gaits.py [workers]"""
import sys, json, warnings; warnings.filterwarnings('ignore'); from explore import *; import cma
START = dict(old=[.351, .625, .722, .504, .686, .006, -.011, .05, .004, .001, -.002, -.004, .022], tripod=[.40, .60, .70, .88, .48, .026, -.036, .016, .008, .034, .014, -.007, .042],
             walk=[.62, .68, .68, .75, .5, 0, -.01, .02, 0, .02, 0, 0, 0], trot=[.5, .62, .62, .5, .5, 0, -.01, .02, 0, .02, 0, 0, 0])
def f(a): D, x = a; return float(np.mean([ad.hard((D, x, h, 3.8))[0] for h in ad.HARD[:3]]))
def run(ex, n, s, gens=20):
    D = None if n == 'none' else design(n); D and vest_stiffness(D); es = cma.CMAEvolutionStrategy((np.array(START[s])-ad.LO)/(ad.HI-ad.LO), .12, dict(bounds=[0, 1], popsize=16, seed=3, verbose=-9))
    for k in range(gens): U = es.ask(); es.tell(U, list(ex.map(f, [(D, ad.LO+np.array(u)*(ad.HI-ad.LO)) for u in U])))
    x = ad.LO+es.best.x*(ad.HI-ad.LO); m = ad.hard((D, x, ad.HARD[0], 5.))[1]; print(n, s, round(es.best.f, 2), x.round(2).tolist(), {k: ad.rr(m[k]) for k in ('FL', 'HL', 'HR', 'pros', 'roll') if k in m}, 'energy', round(ad.energy(m, x[0]), 2) if 'FL' in m else '', flush=True); return dict(design=n, start=s, effort=round(es.best.f, 3), x=x.round(4).tolist())
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    J = [(n, s) for n in ('none', 'v0.10', 'v0.12') for s in START]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex, ThreadPoolExecutor(4) as th: L = list(th.map(lambda j: run(ex, *j), J))
    (R/'out/gaits_new.json').write_text(json.dumps(L))
