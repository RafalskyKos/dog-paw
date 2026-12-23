"""Standing still: the leg hangs at its front stop, the chest sags onto it slowly. Load (share of body weight) against sag.
The old lie-down run cannot answer this: there the trunk height is prescribed, so the load is zero by construction. usage: stand.py v0.9"""
import copy, sys
from robust import *
SAG = (5, 10, 15, 20, 25, 30)
def curve(a):
    D, q = a; r = []; T = 6.
    o = run(D, q, lambda t: (0, 0, 0, (.03-.06*seg(t, .4, T)[0]), -.06*seg(t, .4, T)[1], 0), .4+T); z = np.array([-1000*(.03-.06*seg(t, .4, T)[0]) for t in o[:, 0]])
    return [(o[k := np.argmax(z >= s), 3]/BW, o[k, 1], o[k, 2]) for s in SAG[:-1]]+[(o[-1, 3]/BW, o[-1, 1], o[-1, 2])]
def heel(D, dx, dz=0.):
    """heel: move the three rear sole points back (and down)"""
    D = copy.deepcopy(D)
    for i in (8, 9, 10): D['sole'][i] = [D['sole'][i][0]-dx, max(0, D['sole'][i][1]-dz)]
    return D
def show(n, c): print(f'{n:34}', '  '.join(f'{s}mm: {100*x[0]:3.0f}% sh{x[1]:4.0f} fl{x[2]:3.0f}' for s, x in zip(SAG, c)), flush=True)
if __name__ == '__main__':
    D0 = design(sys.argv[1]); V = {'as is': (D0, {})}
    for m in (.4, .9): V[f'grip {m}'] = (D0, dict(mu=m))
    for h in (8, 16, 24): V[f'heel +{h}'] = (heel(D0, h), {})
    for h in (8, 16): V[f'heel +{h} low'] = (heel(D0, h, 4), {})
    for f in (.5, .75): D = copy.deepcopy(D0); D['swing']['F0'] *= f; V[f'swing band x{f}'] = (D, {})
    for b in (1.3, 1.6): D = copy.deepcopy(D0); D['band']['F0'] *= b; V[f'elbow band x{b}'] = (D, {})
    with ProcessPoolExecutor(8) as ex:
        for n, c in zip(V, ex.map(curve, V.values())): show(n, c)
