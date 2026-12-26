"""At what moment of the stride does the prosthesis brake? Known gaits, no relearning: a hint where to look, not a verdict on a variant.
usage: brake_where.py v0.17 pace gaits.json [variants.json] [-w 10]
+ pushes the dog on, - brakes. Shares are parts of the net force, body weights averaged over the whole stride. Shoulder angle: - forward, + back."""
from paces import *
Q = [None, dict(mu=.55), dict(mu=.85)]
def run1(a):
    n, D, x, q, v = a; r = rollout(D, q, legs=('FL', 'HL', 'HR'), T=5., v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), **args(x))
    if r['fell'] is not None: return n, None
    L = r['log']; s = L[L[:, 0] >= 2.][::2]; P = smooth(s[:, 5:8], 5); an = s[:, 25]; w = np.gradient(smooth(an[:, None], 5)[:, 0], .002*1.); on = P[:, 2] > .03; X = P[:, 0]*on; N = len(s); up = np.r_[False, on[1:] & ~on[:-1]]
    age = np.zeros(N); c = 0
    for i in range(N): c = 0 if not on[i] else c+1; age[i] = c*.002
    fwd = on & (w < -60); st = on & ~fwd; A = (-90, -10, 0, 10, 20, 90); o = dict(net=X.mean(), brake=np.minimum(X, 0).mean(), push=np.maximum(X, 0).mean(), swinging=(X*fwd).mean(), first50ms=(X*(st & (age < .05))).mean(), later=(X*(st & (age >= .05))).mean(), land=np.mean(an[up]) if up.any() else np.nan, load=P[:, 2].mean())
    for i in range(5): k = st & (an >= A[i]) & (an < A[i+1]); o[f'x{A[i]}..{A[i+1]}'] = (X*k).mean(); o[f'z{A[i]}..{A[i+1]}'] = (P[:, 2]*k).mean()
    return n, o
if __name__ == '__main__':
    a = sys.argv; B = design(a[1]); p = a[2]; V = {a[1]: B, **({n: {**B, **c} for n, c in json.loads(Path(a[4]).read_text()).items()} if len(a) > 4 and a[4].endswith('.json') else {})}; [vest_stiffness(D) for D in V.values()]; w = int(a[a.index('-w')+1]) if '-w' in a else 10
    G = [np.array(x) for n, q, x, _ in json.loads(Path(a[3]).read_text()) if q == p and n == a[1]]
    with ProcessPoolExecutor(w) as ex: r = list(ex.map(run1, [(n, D, x, q, PACE[p]) for n, D in V.items() for x in G for q in Q], chunksize=2))
    for n in V:
        z = [o for m, o in r if m == n and o]; print(f'{p} {n}: {len(z)} of {len(G)*len(Q)} without a fall'); print('   ', ' '.join(f'{k} {np.nanmean([o[k] for o in z]):.3f}' for k in ('net', 'brake', 'push', 'swinging', 'first50ms', 'later', 'load')), 'lands at %.0f deg' % np.nanmean([o['land'] for o in z])); print('    force by angle', ' '.join(f"{k[1:]}: {np.mean([o[k] for o in z]):+.3f} (load {np.mean([o['z'+k[1:]] for o in z]):.3f})" for k in z[0] if k[0] == 'x'), flush=True)
