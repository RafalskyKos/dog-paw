"""Does the simulation tell the truth? Every past mistake has a test here. usage: selftest.py v0.4   (needs fresh out/stl from cad/leg.py)"""
import sys
import numpy as np, trimesh
import legsim as ls
from legsim import *
bad = []
def check(n, ok, info): print('ok  ' if ok else 'FAIL', n, info); bad.extend([] if ok else [n])
def mesh(n): return np.asarray(trimesh.convex.convex_hull(trimesh.load(R/f'out/stl/{n}.stl')).vertices)
def rotv(V, o, deg): t = np.radians(deg); x, z = V[:, 0]-o[0], V[:, 2]-o[1]; return np.c_[o[0]+x*np.cos(t)+z*np.sin(t), V[:, 1], o[1]-x*np.sin(t)+z*np.cos(t)]
def floor_gap(D, o, trunk, vest=8.):
    """lowest point of the real CAD parts over the whole motion, mm"""
    up, lo, fo, mo = mesh('upper'), np.vstack([mesh('forearm'), mesh('hw_lever_pin')]), mesh('foot'), mesh('mount'); r = dict(upper=9e9, forearm=9e9, foot=9e9, mount=9e9)
    for x in o[::40]:
        dz = 1000*trunk(x[0])+x[5]/vest
        for n, V, k in (('upper', up, 0), ('forearm', lo, 1), ('foot', fo, 1), ('mount', mo, -1)):
            W = V if k < 0 else rotv(rotv(V, D['E'], -x[2]) if k else V, D['S'], x[1]); r[n] = min(r[n], W[:, 2].min()+dz)
    return {k: round(float(v), 1) for k, v in r.items()}
if __name__ == '__main__':
    D = design(sys.argv[1]); b = D['band']; tip = (D['E'][0]-D['lever'], D['E'][1]); A, E = D['anchor'], D['E']; d = math.dist(A, tip)
    arm = abs((tip[0]-E[0])*(A[1]-E[1])-(tip[1]-E[1])*(A[0]-E[0]))/d
    o = run(D, dict(lock=True, mu=.0001), lambda t: (0, 0, 0, -.005*t, -.005, 0), 4.); i = np.argmax(o[:, 2] > .5); hand = b['F0']*arm/(D.get('foot_x', 0)-E[0])
    check('fold threshold = hand calculation', abs(o[i, 3]/hand-1) < .15, f'{o[i,3]:.0f} N vs {hand:.0f} N')
    check('locked shoulder stays locked', np.abs(o[:i, 1]).max() < 1, f'{np.abs(o[:i,1]).max():.2f} deg')
    j = o[int(.2/.0005):i]; e = np.abs(j[:, 3]-j[:, 5]-sum(D['mass'].values())*9.81)[len(j)//2:]; e = np.percentile(e, 99); check('floor force = vest force + leg weight', e < .05*hand+2, f'max error {e:.1f} N')
    drop = CHEST(D)
    for back in (0., .06):
        r, o = liedown(D, {}, back=back)
        check(f'joint stops hold (back {back})', o[:, 1].max() < D['stop'][1]+3 and o[:, 1].min() > D['stop'][0]-3 and o[:, 2].max() < D['flex_max']+3, f'shoulder {o[:,1].min():.0f}..{o[:,1].max():.0f}, elbow max {o[:,2].max():.0f}')
        tr = lambda t: -drop*(seg(t, .2, 1.2)[0]-seg(t, 1.8, 1.)[0]); g = floor_gap(D, o, tr); check(f'no real part goes through the floor (back {back})', min(g['upper'], g['forearm'], g['mount']) > -1 and g['foot'] > -3-r["lie"]*BW/D.get("foot_k", 40), g)      # 40 N/mm: the soft foot really compresses
        h = liedown(D, dict(dt=.00025), back=back)[0]; s = liedown(D, dict(stopref=.004), back=back)[0]
        check('half time step / softer stops give the same answer', (max(abs(h['lie']-r['lie']), abs(s['lie']-r['lie'])) < .15 or min(h['lie'], r['lie'], s['lie']) > 1) and abs(h['rest']-r['rest']) < .05, f"{r['lie']:.2f} {h['lie']:.2f} {s['lie']:.2f}")
    from robust import sample                                # v0.8 passed every average test and still jammed at 8x body weight in rare ones
    w = [(i, liedown(D, sample(i)[0], **sample(i)[2])[0]['lie']) for i in (50172, 50496, 50237, 50005, 50144, 50542, 50090, 50220)]; w = max(w, key=lambda x: x[1]); check('no jam between the two stops in the known worst cases (limit 2.2, goal 1)', w[1] < 2.2, f'{w[1]:.2f} body weights (case {w[0]})')      # KNOWN LIMIT, not a target: v0.8 gave 8.5, v0.9 gives 2.1 in one case (elbow 3 mm off + very grippy floor). Never raise this number
    src = ls.xml; ls.xml = lambda D, q=None: src(D, q).replace('conaffinity="1"', 'conaffinity="0"'); o = run(D, {}, lambda t: (0, 0, 0, -drop*seg(t, .2, 1.2)[0], 0, 0), 1.6); ls.xml = src
    g = floor_gap(D, o, lambda t: -drop*seg(t, .2, 1.2)[0]); check('control: test notices a missing floor', min(g.values()) < -20, g)
    print('SELFTEST', 'FAIL' if bad else 'OK', bad); sys.exit(bool(bad))
