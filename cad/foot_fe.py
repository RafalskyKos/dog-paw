"""How springy is the printed TPU foot? 2D plane-stress finite elements, 1 mm squares, small strain. E: 67 MPa for TPU 95A (Ultimaker data sheet), 20 for 85A; prints vary, so the bench press test decides.
usage: foot_fe.py design [E]"""
import json, sys, math
from pathlib import Path
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
R = Path(__file__).resolve().parent.parent
def inside(P, x, z):
    c = np.zeros_like(x, bool)
    for (x0, z0), (x1, z1) in zip(P, P[1:]+P[:1]):
        if z0 != z1: c ^= ((z0 > z) != (z1 > z)) & (x < (x1-x0)*(z-z0)/(z1-z0)+x0)
    return c
def stiffness(D, E=67., nu=.45, w=None, h=1.0, press=1.0, tilt=0., shear=False):
    w = w or D.get('foot_w', 34.); P = [(p[0]-D.get('foot_x', 0), p[1]) for p in D['sole']]; xs = np.arange(-30, 40, h)+h/2; zs = np.arange(0, 66, h)+h/2; X, Z = np.meshgrid(xs, zs, indexing='ij'); m = inside(P, X, Z)
    for x, z, r in D.get('holes', []): m &= (X-x)**2+(Z-z)**2 > r*r
    for x0, x1, z0, z1 in D.get('slots', []):            # rounded slots
        r = (z1-z0)/2; zc = (z0+z1)/2; m &= np.hypot(X-np.clip(X, x0+r, x1-r), Z-zc) > r
    m &= ~((abs(X) < 11.2) & (Z > 42)); nx, nz = m.shape; nid = lambda i, j: i*(nz+1)+j
    k = np.array([.5-nu/6, .125+nu/8, -.25-nu/12, -.125+3*nu/8, -.25+nu/12, -.125-nu/8, nu/6, .125-3*nu/8])
    I = [[0,1,2,3,4,5,6,7],[1,0,7,6,5,4,3,2],[2,7,0,5,6,3,4,1],[3,6,5,0,7,2,1,4],[4,5,6,7,0,1,2,3],[5,4,3,2,1,0,7,6],[6,3,4,1,2,7,0,5],[7,2,1,4,3,6,5,0]]; KE = E*w/(1-nu**2)*k[np.array(I)]
    i, j = np.nonzero(m); n = np.stack([nid(i, j), nid(i+1, j), nid(i+1, j+1), nid(i, j+1)], 1); ed = np.stack([2*n, 2*n+1], 2).reshape(len(n), 8)
    N = 2*(nx+1)*(nz+1); K = sp.csr_matrix((np.tile(KE.ravel(), len(n)), (np.repeat(ed, 8, 1).ravel(), np.tile(ed, 8).ravel())), (N, N))
    used = np.unique(ed); U = np.zeros(N); node = np.unique(n); nxp = -30+(node//(nz+1))*h; nzp = (node % (nz+1))*h
    hold = node[(nzp >= 42) & (abs(nxp) <= 12.2)]; t = math.radians(tilt); q = nxp*math.sin(t)+nzp*math.cos(t); lo = q.min(); sole = node[q < lo+press+1.5]
    fix = np.concatenate([2*hold, 2*hold+1, 2*sole+1]+([2*sole] if shear else [])); U[2*sole+(0 if shear else 1)] = press; free = np.setdiff1d(used, fix); U[free] = sl.spsolve(K[free][:, free].tocsc(), -(K[free]@U)); f = K@U
    u = U[ed]; ex = ((u[:, 2]+u[:, 4])-(u[:, 0]+u[:, 6]))/2/h; ez = ((u[:, 5]+u[:, 7])-(u[:, 1]+u[:, 3]))/2/h; g = ((u[:, 4]+u[:, 6]-u[:, 0]-u[:, 2])+(u[:, 3]+u[:, 5]-u[:, 1]-u[:, 7]))/2/h
    e = np.percentile(np.sqrt(ex**2+ez**2+g**2/2), 99.5); return f[2*sole+(0 if shear else 1)].sum()/press, e/press, int(m.sum()*w*1.21e-3*h*h)
if __name__ == '__main__':
    D = json.loads((R/f'designs/{sys.argv[1]}.json').read_text()); E = float(sys.argv[2]) if len(sys.argv) > 2 else 67.
    for h in (1., .5):
        k, e, g = stiffness(D, E, h=h, press=1.); print(f'mesh {h}: {k:.1f} N/mm, strain at 100 N {100*e*100/k:.0f}%, {g} g')
    print('TPU 85A (20 MPa) / 95A soft (45) / 95A (67):', *[f'{stiffness(D, x)[0]:.1f}' for x in (20, 45, 67)])
