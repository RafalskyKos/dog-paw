"""Pressure of the chest shell on the body. Rigid shell on an elastic layer (pad+skin), contact only pushes, friction 0.4, two straps over the back.
Chest is the placeholder ellipsoid: use for comparing shapes, not as a medical number. kPa; 4.3 kPa = 32 mmHg is the usual skin blood-flow guideline for LASTING pressure."""
import json, math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent
def shell(D, reg, h=5.):
    """points, normals (into the body), areas. angle: 180 = right side, 270 = breastbone, 360 = left side"""
    c, r = np.array(D['body']['c']), np.array(D['body']['r']); P, N, A = [], [], []
    for x in np.arange(reg['x'][0]+h/2, reg['x'][1], h):
        s = math.sqrt(1-((x-c[0])/r[0])**2)
        for a in np.radians(np.arange(reg['ang'][0], reg['ang'][1], 3.)):
            p = np.array([x, c[1]+r[1]*s*math.cos(a), c[2]+r[2]*s*math.sin(a)]); n = -(p-c)/r**2; n /= np.linalg.norm(n)
            if x > reg.get('front_x', 999) and math.degrees(a) > reg['front_ang']: continue            # healthy left leg stays free
            f = reg.get('relief')
            if f and f['x'][0] < x < f['x'][1] and f['z'][0] < p[2] < f['z'][1] and p[1] < c[1]: continue
            P.append(p); N.append(n); A.append(h*math.radians(3)*s*math.hypot(r[1]*math.sin(a), r[2]*math.cos(a)))
    return np.array(P), np.array(N), np.array(A)
def gap(D, reg, P):
    """bevelled pad edge: distance the shell must sink before the edge touches, mm. bevel = [width, depth]"""
    if not reg.get('bevel'): return np.zeros(len(P))
    w, d = reg['bevel']; e = np.minimum(P[:, 0]-reg['x'][0], reg['x'][1]-P[:, 0]); a = np.degrees(np.arctan2((P[:, 2]-D['body']['c'][2])/D['body']['r'][2], (P[:, 1]-D['body']['c'][1])/D['body']['r'][1])) % 360
    f = (P[:, 0] > reg.get('front_x', 999)); e = np.where(f, np.minimum(e, (reg.get('front_ang', 999)-a)*1.45), e); g = reg.get('relief')
    if g: e = np.where((P[:, 2] < g['z'][1]) & (P[:, 1] < D['body']['c'][1]), np.minimum(e, np.hypot(np.maximum(np.maximum(g['x'][0]-P[:, 0], P[:, 0]-g['x'][1]), 0), np.maximum(g['z'][0]-P[:, 2], 0))), e)
    return d*np.clip(1-e/w, 0, 1)**2
def soft(reg, P):
    """softer foam at the front: soft = [x where it begins, x where it is softest, stiffness there as a share of the rest]"""
    if reg.get('strips'):                                                     # real foam: strips across the chest, [[x where it begins, share], ...] from back to front
        f = np.ones(len(P))
        for x0, q in reg['strips']: f = np.where(P[:, 0] >= x0, q, f)
        return f
    if not reg.get('soft'): return np.ones(len(P))
    a, b, f = reg['soft']; return 1-(1-f)*np.clip((P[:, 0]-a)/max(b-a, 1e-6), 0, 1)
def solve(D, reg, F, at, k=None, strap=None, moment=None, full=False):
    """k: MPa/mm of pad and skin. returns peak kPa, mean kPa, share of area used, largest shell movement mm"""
    k = k or reg.get('k', .006); strap = strap or reg.get('strap_N', 12.); P, N, A = shell(D, reg); G = gap(D, reg, P); k = k*soft(reg, P); at = np.array(at, float); o = np.array(D['body']['c'], float); f0 = np.array(F, float)
    J = np.array([np.c_[np.eye(3), -np.array([[0, -q[2], q[1]], [q[2], 0, -q[0]], [-q[1], q[0], 0]])] for q in P-o])      # point motion = J @ dof
    W = np.r_[f0, np.cross(at-o, f0)+(0 if moment is None else np.array(moment, float))]; K0 = np.eye(6)*1e-3; K0[3:, 3:] *= 1e4
    for xs in reg['straps']:                                                                      # strap: tension pulls both shell edges up over the back
        s = math.sqrt(1-((xs-o[0])/D['body']['r'][0])**2)
        for a, sg in ((reg['ang'][0], -1), (reg['front_ang'] if xs > reg.get('front_x', 999) else reg['ang'][1], 1)):
            t = math.radians(a); p = np.array([xs, o[1]+D['body']['r'][1]*s*math.cos(t), o[2]+D['body']['r'][2]*s*math.sin(t)]); d = np.array([0, -math.sin(t)*D['body']['r'][1], math.cos(t)*D['body']['r'][2]])*sg; d /= np.linalg.norm(d); q = p-o
            j = np.r_[d, np.cross(q, d)]; W += strap*j; K0 += 6.*np.outer(j, j)                      # strap webbing 6 N/mm
    n6 = np.einsum('ij,ijk->ik', N, J); on = np.ones(len(P), bool); w = k*A
    for _ in range(80):
        T = J-N[:, :, None]*n6[:, None, :]; K = K0+np.einsum('i,ij,ik->jk', w*on, n6, n6)+.3*np.einsum('i,iaj,iak->jk', w*on, T, T); u = np.linalg.solve(K, W+(w*on*G)@n6); g = n6@u-G; new = g > 0
        if (new == on).all(): break
        on = new
    if full: return K                                                                           # 6x6 stiffness about the chest centre, N/mm and N*mm/rad
    p = 1000*k*np.maximum(g, 0); return p.max(), (p*A).sum()/A[on].sum(), A[on].sum()/A.sum(), np.abs(np.einsum('ijk,k->ij', J, u)).max(), P, p
CASES = dict(standing=(41, 0, 0), step=(75, -13, 10), brake=(75, -23, -15), lie_bad=(165, 0, 0))
def table(D, reg, **kw):
    r = {n: solve(D, reg, (fx, fy, N), (D.get('foot_x', 0), D['cant'], 0), **kw) for n, (N, fx, fy) in CASES.items()}; return r
REG = {'v0.7 cradle': dict(x=(-70, 34), ang=(165, 270), straps=(-54, 20))}
if __name__ == '__main__':
    D = json.loads((R/f'designs/{sys.argv[1]}.json').read_text()); rel = dict(x=(-45, 45), z=(225, 320))
    V = dict(REG, **{'same + scar window': dict(REG['v0.7 cradle'], relief=rel), 'to left side': dict(x=(-70, 34), ang=(165, 320), straps=(-54, 20), relief=rel), 'longer': dict(x=(-150, 34), ang=(165, 300), straps=(-130, 10), relief=rel),
        'long + left': dict(x=(-150, 34), ang=(165, 330), straps=(-130, 10), relief=rel), 'longest': dict(x=(-180, 34), ang=(165, 330), straps=(-160, 10), relief=rel), 'long+left, forward': dict(x=(-150, 50), ang=(165, 330), straps=(-130, 10), relief=rel)})
    if D.get('vest'): V = {'design': D['vest']}
    for n, reg in V.items():
        A = shell(D, reg)[2].sum()/100; t = table(D, reg); print(f'{n:22} {A:4.0f} cm2 ', '  '.join(f'{c}: peak {r[0]:.1f} mean {r[1]:.1f} kPa, moves {r[3]:.0f} mm' for c, r in t.items()))
