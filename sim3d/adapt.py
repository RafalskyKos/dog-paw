"""The dog gets used to a leg: it tries many ways of walking and keeps the one that costs it least.
lib: walks that worked for other designs, tried first (search only). Every design gets the same tries (same seeds), then the winners are repeated in disturbed conditions so luck does not count."""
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
    return m['FL']['peak']+.7*max(m['HL']['peak'], m['HR']['peak'])+2*m['FL']['mean']+.04*m['roll']+.04*m['pitch']+.006*m['bob']+.002*max(m['drift']-30, 0)+3*max(.9-m['v']/m['v_ref'], 0)+(2 if m['chest'] > .02 else 0)+1.2*max(m['pros']['peak']-.6, 0)      # last: the vest presses on the chest, a dog does not lean on it harder than on a real leg
def trial(a):
    D, x, q, v, T = a; z = 0.; r = rollout(D, q, T=T, v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), **args(x)); m = metrics(r, T*.5); m['v_ref'] = v; return effort(m), m
def adapt(D, ex, n=(64, 32, 24), v=.6, T=4.4, seed=0, lib=()):
    X = [np.array(x, float) for x in lib]+[gait(seed+i) for i in range(n[0])]; S = [s for s, _ in ex.map(trial, [(D, x, None, v, T) for x in X])]
    for k, nn in enumerate(n[1:]):
        o = np.argsort(S)[:4]; Y = [gait(seed+1000*(k+1)+i, X[o[i % 4]], .22/(k+1)) for i in range(nn)]; S += [s for s, _ in ex.map(trial, [(D, x, None, v, T) for x in Y])]; X += Y
    # robust winner: four best, repeated on a slightly different floor and speed
    o = np.argsort(S)[:4]; Q = [(None, v), (dict(mu=.55), v*1.1), (dict(mu=.85), v*.9)]; A = [(D, X[i], q, w, 6.) for i in o for q, w in Q]; R = list(ex.map(trial, A)); mean = [np.mean([R[3*j+k][0] for k in range(3)]) for j in range(4)]; j = int(np.argmin(mean))
    return X[o[j]], float(mean[j]), [m for _, m in R[3*j:3*j+3]]
HARD = [(None, .6, 1.), (dict(mu=.5, vest=.75), .66, 1.), (dict(mu=.85, vest=1.35, short=2.), .5, 1.), (dict(mu=.7, short=-2., foot=.8), .9, .85), (dict(mu=.6, foot=1.25, band=.9), .75, .92)]
def hard(a): D, x, (q, v, sp), T = a; x = np.array(x, float); x[0] *= sp; return trial((D, x, q, v, T))
def learn(D, ex, lib, seed=0, n=(30, 30, 24), top=8, tune=12, T=4.4):
    """Weeks of practice. Starts from walks known to work with any leg, tries its own, keeps what holds on slippery, grippy, fast and slow walks,
    then polishes the winner in the same mixed conditions. Same number of tries for every design."""
    X = [np.array(x, float) for x in lib]+[gait(seed*5000+i) for i in range(n[0])]; S = [s for s, _ in ex.map(trial, [(D, x, None, .6, T) for x in X])]
    for k, nn in enumerate(n[1:]):
        o = np.argsort(S)[:6]; Y = [gait(seed*5000+1000*(k+1)+i, X[o[i % 6]], .22/(k+1)) for i in range(nn)]; S += [s for s, _ in ex.map(trial, [(D, x, None, .6, T) for x in Y])]; X += Y
    many = lambda Z: np.array([s for s, _ in ex.map(hard, [(D, x, h, 5.) for x in Z for h in HARD])]).reshape(len(Z), -1).mean(1)
    Z = [X[i] for i in np.argsort(S)[:top]]; E = many(Z)
    if tune: b = Z[int(np.argmin(E))]; Y = [gait(seed*5000+9000+i, b, .10) for i in range(tune)]; Z += Y; E = np.r_[E, many(Y)]
    j = int(np.argmin(E)); return Z[j], float(E[j])
rr = lambda x: {k: rr(y) for k, y in x.items()} if isinstance(x, dict) else (None if x is None else round(float(x), 2))
if __name__ == '__main__':
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as ex:
        D = None if sys.argv[1] == 'none' else design(sys.argv[1]); x, s, M = adapt(D, ex); print(sys.argv[1], 'effort', round(s, 2), 'gait', x.round(3).tolist())
        for m in M: print('  ', {k: v for k, v in rr(m).items() if k not in ('chest', 'v_ref')})
