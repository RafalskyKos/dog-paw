"""How high should the low mount sit? Pivot and elbow move up together; each height is retuned, then shaken with +-20% errors."""
import sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from robust import V03, one, f
from sweep import evaluate
LIM = dict(off=(-.028, -.006), F0=(35, 120), k=(800, 3500), ax=(-.004, .010), ks=(2, 7), s0=(-16, 0))
def tune(a):
    h, s, q = a; g = np.random.default_rng(s); p = dict(V03, zs=.240+h, ze=.185+h)
    if s:
        for k, (lo, hi) in LIM.items(): p[k] = float(np.clip((q or V03)[k]+g.normal(0, .12)*(hi-lo), lo, hi))
    p['k'] = max(p['k'], p['F0']/(.6*np.hypot(p['ax']+p['lever'], p['az'])))
    return evaluate(p)['score'], s, p
if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex:
        for h in [float(x)/1000 for x in sys.argv[1:]] or (0, .008, .016, .024):
            r0 = evaluate(dict(V03, zs=.240+h, ze=.185+h), True); print(f'h +{h*1000:.0f} untuned', f(r0))
            R = sorted(ex.map(tune, [(h, s, None) for s in range(60)], chunksize=3), key=lambda r: r[:2])
            R = sorted(R+list(ex.map(tune, [(h, 100+i, R[i % 4][2]) for i in range(36)], chunksize=2)), key=lambda r: r[:2]); p = R[0][2]
            print('   tuned', f(evaluate(p, True)), {k: round(p[k], 4) for k in LIM})
            S = list(ex.map(one, [(p, i) for i in range(60)], chunksize=4))
            print('   of 60: not folded, buckled, not straight, lie_peak>1, rest>.1:', *[sum(c(x) for x in S) for c in (lambda x: x['lie_flex'] < 50, lambda x: x['buckle'] > 10, lambda x: x['up_flex'] > 5, lambda x: x['lie_peak'] > 1, lambda x: x['rest'] > .1)], flush=True)
