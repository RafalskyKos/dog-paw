"""3D finite elements of the printed parts (quadratic tetrahedra) under loads recorded in the whole-dog simulation.
Checks stress along layers and across layers separately: printed parts split between layers first.
usage: fe3d.py forearm|upper|mount loads.json [mesh_mm]"""
import json, math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent
LAYER = dict(forearm=1, upper=1, mount=1)          # printed lying on its side: layers are stacked along y
def mesh(part, h, D):
    import gmsh, skfem
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.occ.importShapes(str(R/D.get('parts', 'out')/f'step/{part}.step')); gmsh.model.occ.synchronize()
    o = gmsh.option.setNumber; o('Mesh.MeshSizeMax', h); o('Mesh.MeshSizeMin', h*.35); o('Mesh.MeshSizeFromCurvature', 10); o('Mesh.MinimumCurveNodes', 4); gmsh.model.mesh.generate(2)
    for alg in (10, 1, 4):                      # some parts trip one mesher but not another
        try: o('Mesh.Algorithm3D', alg); gmsh.model.mesh.generate(3); break
        except Exception:
            if alg == 4: raise
    n, x, _ = gmsh.model.mesh.getNodes(); idx = np.zeros(int(n.max())+1, int); idx[n.astype(int)] = np.arange(len(n)); t = idx[gmsh.model.mesh.getElementsByType(4)[1].astype(int)].reshape(-1, 4); p = x.reshape(-1, 3); gmsh.finalize()
    u, inv = np.unique(t, return_inverse=True); return skfem.MeshTet(p[u].T.copy(), inv.reshape(-1, 4).T.copy())
def voxels(part, h, D):
    """cube mesh from the STL: for parts whose CAD edges upset the tetrahedra mesher"""
    import trimesh, skfem
    s = trimesh.load(R/D.get('parts', 'out')/f'stl/{part}.stl'); lo, hi = s.bounds; g = [np.arange(a+h/2, b, h) for a, b in zip(lo, hi)]; C = np.stack(np.meshgrid(*g, indexing='ij'), -1); k = np.zeros(C.shape[:3], bool)
    for j in range(len(g[1])): k[:, j] = s.contains(C[:, j].reshape(-1, 3)).reshape(k[:, j].shape)
    from scipy import ndimage; lab, n = ndimage.label(k); k = lab == np.argmax(np.bincount(lab.ravel())[1:])+1
    m = skfem.MeshHex.init_tensor(*[np.r_[x-h/2, x[-1]+h/2] for x in g]); c = m.p[:, m.t].mean(1); i = np.round((c.T-[x[0] for x in g])/h).astype(int); return m.restrict(np.flatnonzero(k[i[:, 0], i[:, 1], i[:, 2]]))
def bore(X, c, r, y=None): d = np.hypot(X[0]-c[0], X[2]-c[1]); m = (d < r+.35) & (d > r-.8); return m & (abs(X[1]) > y[0]) & (abs(X[1]) < y[1]) if y else m
def solve(part, D, loads, mat, h=3.5, m=None):
    """loads: list of (force N, moment N*mm) about the elbow (forearm, upper: load at the elbow) or the axle (mount), in the frame of the part"""
    import skfem; from skfem.models.elasticity import linear_elasticity, lame_parameters; import scipy.sparse.linalg as sl, pyamg
    vx = part == 'mount'; m = m or (voxels(part, h*.6, D) if vx else mesh(part, h, D)); e = skfem.ElementVector(skfem.ElementHexS2() if vx else skfem.ElementTetP2()); B = skfem.Basis(m, e, intorder=3 if vx else 2); E, nu = mat['E'], .35; K = linear_elasticity(*lame_parameters(E, nu)).assemble(B).tocsr()
    X = B.doflocs; P = np.stack([X[:, i::1] for i in range(1)])[0] if False else X; S, Eb, A = D['S'], D['E'], D['anchor']; TIP = (Eb[0]-D['lever'], Eb[1]); comp = np.zeros(X.shape[1], int)
    for i, name in enumerate(('u^1', 'u^2', 'u^3')):
        for dofs in (B.nodal_dofs[i::3], B.edge_dofs[i::3]) if B.edge_dofs is not None else (B.nodal_dofs[i::3],): comp[dofs.ravel()] = i
    if part == 'forearm':
        fix = bore(X, Eb, 4.6) | bore(X, Eb, 8.05); fix |= (abs(X[0]-TIP[0]) < 5) & (X[2] > Eb[1]+5.6) & (comp == 2); fx = D.get('foot_x', 0); on = (X[2] < 66) & (abs(X[0]-fx) < 11.5); o = np.array([Eb[0], 0, Eb[1]])
    elif part == 'upper': fix = (bore(X, S, 6) | bore(X, S, 9.55) if D.get('biceps') else bore(X, S, 4.1)) | bore(X, (0, S[1]-16), 4.1); on = bore(X, Eb, 4.1); o = np.array([Eb[0], 0, Eb[1]])
    else:
        c, r = np.array(D['body']['c']), np.array(D['body']['r'])+4; q = (((X.T-c)/r)**2).sum(1); fix = (q < 1.02) & (X[1] > 12); on = bore(X, S, 5.05) if D.get('biceps') else bore(X, S, 4.6) | bore(X, S, 8.05); o = np.array([S[0], 0, S[1]])
    I = np.flatnonzero(~fix); N = [np.flatnonzero(on & (comp == i)) for i in range(3)]; c = X[:, N[0]].mean(1); r = (X[:, N[0]].T-c); J = (r**2).sum()*np.eye(3)-r.T@r; out = []; fs = []
    for F, M in loads:
        F, M = np.array(F, float), np.array(M, float)-np.cross(c-o, F); w = np.linalg.solve(J, M); f = np.zeros(X.shape[1])
        for i in range(3): f[N[i]] += F[i]/len(N[i])
        t = np.cross(w, r)
        for i in range(3): f[N[i]] += t[:, i]
        fs.append(f)
    Kii = K[I][:, I]; order = np.lexsort((comp[I], X[2, I], X[1, I], X[0, I])); Kp = Kii[order][:, order]; rb = np.zeros((len(I), 6)); xo = X[:, I[order]]; co = comp[I[order]]
    for i in range(3): rb[co == i, i] = 1
    for i, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))): rb[co == a, 3+i] = -xo[b, co == a]; rb[co == b, 3+i] = xo[a, co == b]
    Kb = Kp.tobsr((3, 3)) if len(I) % 3 == 0 and (co.reshape(-1, 3) == [0, 1, 2]).all() else Kp; ml = pyamg.smoothed_aggregation_solver(Kb, B=rb, max_coarse=400); skin = None
    far = np.ones(m.nelements, bool); cen = m.p[:, m.t].mean(1)
    fixp = X[:, fix]; from scipy.spatial import cKDTree; far = (cKDTree(fixp.T).query(cen.T)[0] > 3) & (cKDTree(X[:, N[0]].T).query(cen.T)[0] > 2.5); ly = LAYER[part]; vol = np.full(m.nelements, (h*.6)**3) if vx else np.abs(np.linalg.det((m.p[:, m.t[1:]]-m.p[:, m.t[:1]]).transpose(2, 0, 1)))/6
    for f in fs:
        u = np.zeros(X.shape[1]); s, it = [], []; u[I[order]] = ml.solve(f[I[order]], tol=1e-6, accel='cg', maxiter=400, residuals=it); g = B.interpolate(u).grad.mean(-1); e_ = (g+g.transpose(1, 0, 2))/2; lam, mu = lame_parameters(E, nu); s = lam*np.trace(e_)*np.eye(3)[:, :, None]+2*mu*e_
        vm = np.sqrt(1.5*((s-np.trace(s)/3*np.eye(3)[:, :, None])**2).sum((0, 1))); nn = np.maximum(s[ly, ly], 0); sh = np.sqrt((s[ly]**2).sum(0)-s[ly, ly]**2); z = np.sqrt(nn**2+3*(sh)**2*.6)
        def top(a): i = np.argsort(a*far)[::-1]; c = np.cumsum(vol[i]); j = i[np.searchsorted(c, 4.)]; return float(a[j]), cen[:, j].round(0).tolist()      # ignores the hottest 4 mm3: mesh corners
        a, z_ = top(vm), top(z); tip = np.abs(np.stack([u[N[i]].mean() for i in range(3)])).round(2); out.append(dict(along=a[0], at=a[1], across=z_[0], at_z=z_[1], moves_mm=tip.tolist(), res=float(it[-1]/it[0])))
    return out, m
def safety(o, mat, fatigue=False): k = mat['wet']*(mat['fat'] if fatigue else 1); return min(mat['xy']*k/max(o['along'], .01), mat['z']*k/max(o['across'], .01))
if __name__ == '__main__':
    D = json.loads((R/f'designs/{sys.argv[1]}.json').read_text()); M = json.loads((R/'materials.json').read_text())
    # control: a plain cantilever must give the textbook stress
    import cadquery as cq, time; cq.exporters.export(cq.Workplane().box(10, 20, 100).translate((0, 0, 50)), '/tmp/beam.step')
    for part, (F, Mo) in dict(forearm=((-30, 25, 130), (0, 0, 0)), upper=((-30, 25, 130), (-4000, 0, 0)), mount=((-30, 25, 130), (-6000, -4000, 0))).items():
        if part == 'forearm': r = np.array([D['foot_x']-D['E'][0], D['cant'], -D['E'][1]-D.get('longer', 0)]); Mo = np.cross(r, F)
        for h in (4.5, 3.):
            t = time.time(); o, m = solve(part, D, [(F, Mo)], M['PETG-HF'], h); print(part, h, m.nelements, f'{time.time()-t:.0f}s', {k: (round(v, 6) if isinstance(v, float) else v) for k, v in o[0].items()}, 'PETG', round(safety(o[0], M['PETG-HF']), 2), 'PAHT', round(safety(o[0], M['PAHT-CF']), 2))
