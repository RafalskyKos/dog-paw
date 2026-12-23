"""Chosen v0.2 settings + tolerance test (random +-20% errors, gait and weight changes) + get-up test. Writes sim/result.json and motion.json"""
import json, sys, math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from walk import *
from sweep import BASE, evaluate
H = Path(__file__).parent
V02 = dict(BASE, off=-.013, ax=.006, az=.060, lever=.022, F0=50., k=2000., ks=3.5, s0=-10., short=.006)
def updown(p, back=.03, drop=.165):
    def tr(t):
        def seg(t0, T):
            q = min(max((t-t0)/T, 0), 1); return q*q*(3-2*q), (6*q*(1-q)/T if 0 < q < 1 else 0)
        a, da = seg(.3, 1.2); b, db = seg(2.1, 1.0); e, de = a-b, da-db
        return -back*e, -back*de, 0, .004-drop*e, -drop*de, 0
    return run(p, tr, 3.8)
def one(seed):
    g = np.random.default_rng(seed); u = lambda a: g.uniform(1-a, 1+a)
    p = dict(V02, off=V02['off']+g.uniform(-.003, .003), F0=V02['F0']*u(.2), k=V02['k']*u(.2), ks=V02['ks']*u(.25), s0=V02['s0']+g.uniform(-3, 3), short=V02['short']+g.uniform(-.003, .003), m_foot=V02['m_foot']*u(.3), m_fore=V02['m_fore']*u(.3), mu=g.uniform(.4, .9))
    r = evaluate(p, True); r['up_flex'] = updown(p)[-1, 2]; r.pop('walks'); return r
if __name__ == '__main__':
    r = evaluate(V02, True); print('nominal', {k: round(float(v), 2) for k, v in r.items() if k != 'walks'}); [print('  ', w) for w in r['walks']]
    print('locked shoulder', {k: round(float(v), 2) for k, v in evaluate(dict(V02, locked=True), True).items() if k != 'walks'})
    for s in (.0, -.006, -.012): print('leg', round((-s+.006)*1000), 'mm longer:', {k: round(float(v), 2) for k, v in evaluate(dict(V02, short=s), True).items() if k in ('peak', 'impulse', 'duty', 'buckle', 'scuff', 'lie_peak')})
    ud = updown(V02); print('get up: lying flex', round(ud[ud[:, 0] < 1.9][-1, 2]), 'after standing', round(ud[-1, 2], 1), 'peak', round(ud[:, 3].max()/BW, 2))
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(one, range(240), chunksize=8))
    S = {k: [round(float(np.percentile([x[k] for x in R], q)), 2) for q in (5, 50, 95, 100)] for k in ('lie_peak', 'lie_flex', 'buckle', 'scuff', 'duty', 'peak', 'up_flex')}
    print('240 perturbed [p5,p50,p95,max]'); [print('  ', k, v) for k, v in S.items()]
    bad = [sum(x['lie_flex'] < 50 for x in R), sum(x['buckle'] > 10 for x in R), sum(x['up_flex'] > 5 for x in R)]; print('fails: not folded / buckled walking / not straight after getting up', bad)
    _, w = walk(V02, v=.6, P=.6); ds = 40
    json.dump(dict(v=.6, walk=w[::ds, :4].round(3).tolist(), updown=ud[::ds, :4].round(3).tolist()), open(H/'motion.json', 'w'))
    json.dump(dict(params=V02, nominal={k: v for k, v in r.items()}, perturbed=S, fails=bad, n=240), open(H/'result.json', 'w'), indent=1, default=float)
