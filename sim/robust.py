"""Chosen v0.3 settings + tolerance test (random +-20% errors, gait and weight changes) + get-up test. Writes sim/result.json and motion.json"""
import json, sys, math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from walk import *
from sweep import BASE, evaluate
H = Path(__file__).parent
V02 = dict(BASE, off=-.013, ax=.006, az=.060, lever=.022, F0=50., k=2000., ks=3.5, s0=-10., short=0.)
V03 = dict(BASE, zs=.256, ze=.201, off=-.0175, ax=.004, az=.045, lever=.022, F0=60., k=2600., ks=5.9, s0=-14., stop_back=58., short=0., m_up=.045)
def updown(p, back=.03, drop=CHEST):
    def tr(t):
        def seg(t0, T):
            q = min(max((t-t0)/T, 0), 1); return q*q*(3-2*q), (6*q*(1-q)/T if 0 < q < 1 else 0)
        a, da = seg(.3, 1.2); b, db = seg(2.1, 1.0); e, de = a-b, da-db
        return -back*e, -back*de, 0, .004-drop*e, -drop*de, 0
    return run(p, tr, 3.8)
def one(a):
    p0, seed = a; g = np.random.default_rng(seed); u = lambda a: g.uniform(1-a, 1+a)
    p = dict(p0, off=p0['off']+g.uniform(-.003, .003), F0=p0['F0']*u(.2), k=p0['k']*u(.2), ks=p0['ks']*u(.25), s0=p0['s0']+g.uniform(-3, 3), m_foot=p0['m_foot']*u(.3), m_fore=p0['m_fore']*u(.3), mu=g.uniform(.4, .9))
    r = evaluate(p, True); r['up_flex'] = updown(p)[-1, 2]; r.pop('walks'); return r
f = lambda r, ks=None: {k: round(float(v), 2) for k, v in r.items() if k != 'walks' and (ks is None or k in ks)}
if __name__ == '__main__':
    r = evaluate(V03, True); print('nominal', f(r))
    print('leg effectively longer (body sits lower):')
    for s in (0., .004, .010, .016): print(f'   {s*1000:.0f} mm', f(walk(V03, sink=s)[0], ('peak', 'impulse', 'duty', 'buckle', 'scuff')))
    ud = updown(V03); print('lying flex', round(ud[ud[:, 0] < 1.9][-1, 2]), 'after standing', round(ud[-1, 2], 1), 'peak', round(ud[:, 3].max()/BW, 2))
    N = 180; out = {}
    with ProcessPoolExecutor(6) as ex:
        for n, p in (('v0.2', V02), ('v0.3', V03)):
            R = list(ex.map(one, [(p, i) for i in range(N)], chunksize=6))
            bad = [sum(x['lie_flex'] < 50 for x in R), sum(x['buckle'] > 10 for x in R), sum(x['up_flex'] > 5 for x in R)]; bad = list(map(int, bad))
            S = {k: [round(float(np.percentile([x[k] for x in R], q)), 2) for q in (5, 50, 95, 100)] for k in ('lie_peak', 'lie_flex', 'rest', 'buckle', 'duty', 'impulse', 'peak')}
            print(n, 'fails of', N, 'not folded / buckled or no support / not straight:', bad); [print('  ', k, v) for k, v in S.items()]
            out[n] = dict(params=p, nominal=f(evaluate(p, True)), perturbed=S, fails=bad, n=N)
    _, w = walk(V03, v=.6, P=.6); ds = 40
    json.dump(dict(v=.6, walk=w[::ds, :4].round(3).tolist(), updown=ud[::ds, :4].round(3).tolist()), open(H/'motion.json', 'w'))
    json.dump(out, open(H/'result.json', 'w'), indent=1, default=float)
