"""Whole-reality test: every sample gets random build errors, floor grip, vest softness, gait and way of lying down.
usage: robust.py v0.3 v0.4 [-n 240]"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from legsim import *
def sample(i):
    g = np.random.default_rng(i); u = lambda a: float(g.uniform(1-a, 1+a)); v = float(g.uniform(.4, .85))
    q = dict(dE=float(g.uniform(-3, 3)), band=u(.2), bandk=u(.2), sw=u(.2), swk=u(.2), m=u(.15), foot=float(np.exp(g.uniform(np.log(.65), np.log(1.5)))), mu=float(g.uniform(.4, .9)), vest=float(np.exp(g.uniform(np.log(4), np.log(30)))))
    return q, dict(v=v, P=(.8-.36*v)*u(.1), sink=float(g.uniform(0, .010))), dict(back=float(g.uniform(0, .06)), T=float(g.uniform(.7, 1.5)))
def one(a):
    D, i = a; q, gait, how = sample(i); r = walk(D, q, **gait)[0]; r.update(liedown(D, q, **how)[0]); r['i'] = i; return {k: float(v) for k, v in r.items()}
FAIL = dict(pressure=lambda r: r['lie'] > 1, rests_on_leg=lambda r: r['rest'] > .10, no_fold=lambda r: r['fold'] < 50,
            buckles=lambda r: r['buckle'] > 10 and r['duty'] >= .1, no_support=lambda r: r['duty'] < .1, trips=lambda r: r['scuff'] > .15, stays_bent=lambda r: r['up'] > 5)
def summary(R):
    s = {k: int(sum(f(r) for r in R)) for k, f in FAIL.items()}; s['ANY'] = int(sum(any(f(r) for f in FAIL.values()) for r in R)); s['n'] = len(R)
    s['pct'] = {k: np.percentile([r[k] for r in R], (5, 50, 95, 100)).round(2).tolist() for k in ('lie', 'rest', 'fold', 'buckle', 'support', 'peak', 'scuff')}; return s
def test(D, n=240, ex=None, start=0): return list(ex.map(one, [(D, i) for i in range(start, start+n)], chunksize=4))
if __name__ == '__main__':
    a = sys.argv[1:]; n = int(a[a.index('-n')+1]) if '-n' in a else 240; F = R/'sim/result.json'; out = json.loads(F.read_text()) if F.exists() else {}
    with ProcessPoolExecutor(8) as ex:
        for v in [x for x in a if x.startswith('v')]:
            out[v] = s = summary(test(design(v), n, ex, 10000)); print(v, {k: x for k, x in s.items() if k != 'pct'}); [print('   ', k, x) for k, x in s['pct'].items()]
    F.write_text(json.dumps(out, indent=1))
