"""Do dogs that drag the leg trip more on a real floor? Known gaits walk over a plank (24 mm wide) of different heights; the dog lifts its own paws over it, the prosthesis knows nothing.
Control: height 0. Several speeds, so that the plank is met at different moments of the stride.
usage: step_check.py v0.17 gaits.json [-only v0.17] [-h 0,10,20] [-p walk] [-w 10]"""
from paces import *
def over(a):
    D, x, h, v = a; k = args(x); drags = one((D, ('FL', 'HL', 'HR'), x, (None, v, 1.), 4.))[1] if h < 0 else None
    if h < 0: return bool(drags and drags['p_floor'] > .9)
    def lift(t, b, d): b.bump = h/1000; u = b.com()[0]; b.ref['lift'] = b.cmd['lift'] = .055 if 1. < u < 2.15 else .035      # same for height 0, so that only the plank differs
    T = 2.9/v; ro = rollout(D, dict(bump=h), legs=('FL', 'HL', 'HR'), T=T, v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), script=lift, **k); m = metrics(ro, T*.3); fell = m.get('fell') is not None
    return fell, (m['roll']+m['pitch']) if not fell else np.nan, (m['v']/v) if not fell else np.nan, m['pros']['peak'] if not fell else np.nan
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; D = design(a[1]); vest_stiffness(D); p = opt('-p', 'walk'); H = [float(h) for h in opt('-h', '0,10,20').split(',')]; S = [PACE[p]*f for f in (.93, 1., 1.07)]
    G = [np.array(x) for n, q, x, _ in json.loads(Path(a[2]).read_text()) if q == p and n == opt('-only', a[1])]
    with ProcessPoolExecutor(opt('-w', 10)) as ex:
        dr = np.array(list(ex.map(over, [(D, x, -1, PACE[p]) for x in G]))); r = np.array(list(ex.map(over, [(D, x, h, v) for x in G for h in H for v in S], chunksize=2)), float).reshape(len(G), len(H), len(S), 4)
    for n, I in (('drags', dr), ('swings', ~dr)):
        for j, h in enumerate(H): z = r[I, j]; per = z[..., 0].mean(1); print(f'{n:7} {I.sum()} dogs, plank {h:3.0f} mm: falls {int(z[..., 0].sum())} of {z[..., 0].size} (per dog {per.mean():.2f} +- {per.std(ddof=1)/len(per)**.5:.2f}) | rocking {np.nanmean(z[..., 1]):.1f} deg, speed kept {np.nanmean(z[..., 2]):.2f}, peak on the prosthesis {np.nanmean(z[..., 3]):.2f} BW')
