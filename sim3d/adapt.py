"""The dog gets used to a leg: it tries many ways of walking and keeps the one that costs it least.
Every design gets the same tries (same seeds), then the winners are repeated in disturbed conditions so luck does not count."""
import sys, json
from concurrent.futures import ProcessPoolExecutor
from run import *
def gait(i, best=None, sc=.25):
    g = np.random.default_rng(i); u = g.uniform
    lo = np.array([.34, .50, .56, 0, .3, -.03, -.055, 0, -.02, 0, -.02, -.012, -.05]); hi = np.array([.56, .74, .76, 1, .7, .03, .01, .05, .02, .05, .02, .012, .05])
    x = u(lo, hi) if best is None else np.clip(best+g.normal(0, sc, 13)*(hi-lo)*.5, lo, hi); return x
def args(x): return dict(period=x[0], duty=dict(F=x[1], H=x[2]), phase=dict(FL=0., HL=x[3] % 1, HR=(x[3]+x[4]) % 1), home=dict(FL=(x[5], x[6]), HL=(x[7], x[8]), HR=(x[9], x[10])), )
def effort(m):
    """what the dog avoids: hard landings on the paws it has left, rocking, drifting sideways. Lower is better"""
    if m.get('fell') is not None or 'FL' not in m: return 20.-m.get('fell', 0)
    return m['FL']['peak']+.7*max(m['HL']['peak'], m['HR']['peak'])+2*m['FL']['mean']+.04*m['roll']+.04*m['pitch']+.006*m['bob']+.002*max(m['drift']-30, 0)+3*max(.9-m['v']/m['v_ref'], 0)+(2 if m['chest'] > .02 else 0)
def trial(a):
    D, x, q, v, T = a; z = 0.; r = rollout(D, q, T=T, v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), **args(x)); m = metrics(r, T*.5); m['v_ref'] = v; return effort(m), m
def adapt(D, ex, n=(64, 32, 24), v=.6, T=4.4, seed=0):
    X = [gait(seed+i) for i in range(n[0])]; S = [s for s, _ in ex.map(trial, [(D, x, None, v, T) for x in X])]
    for k, nn in enumerate(n[1:]):
        o = np.argsort(S)[:4]; Y = [gait(seed+1000*(k+1)+i, X[o[i % 4]], .22/(k+1)) for i in range(nn)]; S += [s for s, _ in ex.map(trial, [(D, x, None, v, T) for x in Y])]; X += Y
    # robust winner: four best, repeated on a slightly different floor and speed
    o = np.argsort(S)[:4]; Q = [(None, v), (dict(mu=.55), v*1.1), (dict(mu=.85), v*.9)]; A = [(D, X[i], q, w, 6.) for i in o for q, w in Q]; R = list(ex.map(trial, A)); mean = [np.mean([R[3*j+k][0] for k in range(3)]) for j in range(4)]; j = int(np.argmin(mean))
    return X[o[j]], float(mean[j]), [m for _, m in R[3*j:3*j+3]]
rr = lambda x: {k: rr(y) for k, y in x.items()} if isinstance(x, dict) else (None if x is None else round(float(x), 2))
if __name__ == '__main__':
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as ex:
        D = None if sys.argv[1] == 'none' else design(sys.argv[1]); x, s, M = adapt(D, ex); print(sys.argv[1], 'effort', round(s, 2), 'gait', x.round(3).tolist())
        for m in M: print('  ', {k: v for k, v in rr(m).items() if k not in ('chest', 'v_ref')})
