"""Random search for a load-limiting elbow. Every candidate is tested on several gaits and lie-downs."""
import json, math, time, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from walk import walk, lie
BASE = dict(zs=.320, ze=.195, off=-.012, short=0., F0=80., k=1000., lever=.022, ax=0., az=.060, ks=1., s0=0.,
            m_up=.080, m_fore=.060, m_foot=.070, locked=False)
GAITS = [dict(v=.4, P=.7), dict(v=.6, P=.6), dict(v=.8, P=.5), dict(v=.6, P=.6, sink=.010), dict(v=.6, P=.6, sink=0.)]
def evaluate(p, full=False):
    L = [lie(p, b) for b in (0, .06)]
    r = dict(lie_peak=max(l['peak'] for l in L), lie_flex=min(l['flex'] for l in L), rest=max(l['rest'] for l in L))
    if not full and (r['lie_peak'] > 1.3 or r['lie_flex'] < 60): return dict(r, score=99)
    W = [walk(p, **g)[0] for g in GAITS]
    r.update(buckle=max(w['buckle'] for w in W), scuff=max(w['scuff'] for w in W), duty=min(w['duty'] for w in W),
             impulse=float(np.mean([w['impulse'] for w in W])), peak=max(w['peak'] for w in W), walks=[{k: round(float(v), 3) for k, v in w.items()} for w in W])
    r['score'] = max(0, r['rest']-.05)*20+max(0, r['lie_peak']-.8)*4+max(0, 80-r['lie_flex'])/20+max(0, r['buckle']-8)/8+r['scuff']*15+max(0, .40-r['duty'])*10+max(0, .18-r['impulse'])*15
    return r
def job(seed):
    g = np.random.default_rng(seed); u = g.uniform
    p = dict(BASE, off=u(-.025, .0), short=u(0, .012), F0=u(40, 180), k=u(300, 2500), ax=u(-.006, .010), ks=u(.1, 4), s0=u(-12, 6), lever=u(.018, .026))
    try: return evaluate(p)['score'], p
    except Exception as e: return 98, p
if __name__ == '__main__':
    t = time.time(); best = []
    with ProcessPoolExecutor(6) as ex:
        for s in range(0, 100000, 120):
            best += ex.map(job, range(s, s+120), chunksize=5)
            if time.time()-t > 50: break
        n = len(best); feas = sum(b[0] < 90 for b in best); best = sorted(best, key=lambda b: b[0])[:5]
    print('tried', n, 'passed lie-down', feas)
    for s, p in best:
        r = evaluate(p, True); w = r.pop('walks'); print(round(s, 2), {k: round(float(v), 4) for k, v in p.items() if k in ('off','short','F0','k','ax','ks','s0','lever')}, {k: round(float(v), 2) for k, v in r.items()})
    json.dump(best[0][1], open(Path(__file__).parent.parent/'out/best.json', 'w'), indent=1); [print('  ', x) for x in evaluate(best[0][1], True)['walks']]
