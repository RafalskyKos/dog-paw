"""Fair comparison of mount concepts: each gets the same number of random tunings and the same tolerance test."""
import json, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from sweep import BASE, evaluate
from robust import updown
import sys
C = dict(high_side=dict(zs=.320, ze=.195, az=.060, locked=False),       # v0.2
         low_rigid=dict(zs=.256, ze=.201, az=.045, locked=True),        # like the reference photo: elbow only
         low_pivot=dict(zs=.256, ze=.201, az=.045, locked=False))       # low mount + short swinging link
KEYS = ('lie_peak', 'lie_flex', 'rest', 'buckle', 'scuff', 'duty', 'impulse', 'peak')
LIM = dict(off=(-.028, 0), short=(-.004, .012), F0=(35, 150), k=(500, 3000), ax=(-.004, .010), ks=(.3, 6), s0=(-14, 6), stop_back=(26, 55))
def tune(a):
    n, s, parent = a; g = np.random.default_rng(s); p = dict(BASE, **C[n])
    for k, (lo, hi) in LIM.items():
        p[k] = g.uniform(lo, hi) if parent is None else float(np.clip(parent[k]+g.normal(0, .08)*(hi-lo), lo, hi))
    if n != 'high_side': p['m_up'] = .045
    p['k'] = max(p['k'], p['F0']/(.6*np.hypot(p['ax']+p['lever'], p['az'])))      # band must have a positive free length
    try: r = evaluate(p)
    except Exception: return 1000., s, p
    return (r['score'] if r['score'] < 90 else 50+4*max(0, r['lie_peak']-.8)+max(0, 80-r['lie_flex'])/20), s, p
def shake(a):
    p, s = a; g = np.random.default_rng(s); u = lambda r: g.uniform(1-r, 1+r)
    q = dict(p, off=p['off']+g.uniform(-.003, .003), F0=p['F0']*u(.2), k=p['k']*u(.2), ks=p['ks']*u(.25), s0=p['s0']+g.uniform(-3, 3), short=p['short']+g.uniform(-.003, .003), mu=g.uniform(.4, .9))
    try: r = evaluate(q, True); return r['lie_flex'] >= 50 and r['lie_peak'] < 1.3, r['buckle'] <= 10
    except Exception: return False, False
if __name__ == '__main__':
    out = {}; F = Path(__file__).parent/'compare_mounts.json'
    names = sys.argv[1:] or list(C)
    if F.exists(): out = json.loads(F.read_text())
    with ProcessPoolExecutor(3) as ex:
        for n in names:
            t = time.time(); R = sorted(ex.map(tune, [(n, s, None) for s in range(300)], chunksize=10), key=lambda r: r[:2])
            for gen in range(1, 6): R = sorted(R+list(ex.map(tune, [(n, 1000*gen+i, R[i % 6][2]) for i in range(48)], chunksize=2)), key=lambda r: r[:2])
            sc, _, p = R[0]
            r = evaluate(p, True); T = list(ex.map(shake, [(p, s) for s in range(60)], chunksize=3))
            out[n] = dict(score=round(sc, 2), viable=sum(x[0] < 50 for x in R), fold_ok=sum(x[0] for x in T), walk_ok=sum(x[1] for x in T), up_flex=round(float(updown(p)[-1, 2]), 1),
                          **{k: round(float(r[k]), 2) for k in KEYS}, swing=[round(float(np.mean([w[k] for w in r['walks']])), 1) for k in ('front', 'back')], params={k: round(v, 4) if isinstance(v, float) else v for k, v in p.items()})
            print(n, {k: v for k, v in out[n].items() if k != 'params'}, f'{time.time()-t:.0f}s', flush=True); print('   ', {k: out[n]['params'][k] for k in ('off', 'short', 'F0', 'k', 'ax', 'ks', 's0', 'stop_back')})
    F.write_text(json.dumps(out, indent=1, default=float))
