"""Lighter foot and forearm: build each variant, weigh it, check collisions, hand calculation, 3D strength of the forearm under the loads recorded for the base, 3D spring of the foot.
usage: light_try.py v0.17 variants.json"""
import json, os, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
R = Path(__file__).resolve().parent.parent
def spring(D, h=3.5):
    """3D foot: socket held, floor pressed up 1 mm. N/mm and share of plastic strained most, at 100 N"""
    import fe3d, skfem, pyamg; from skfem.models.elasticity import linear_elasticity, lame_parameters
    m = fe3d.voxels('foot', h/.6*.5, D); B = skfem.Basis(m, skfem.ElementVector(skfem.ElementHex1()), intorder=2); K = linear_elasticity(*lame_parameters(67., .45)).assemble(B).tocsc(); X = B.doflocs; c = np.zeros(X.shape[1], int); [c.__setitem__(B.nodal_dofs[i], i) for i in range(3)]
    s = (abs(X[0]-D['foot_x']) < 12.5) & (X[2]+D.get('longer', 0) > 41) & (abs(X[1]-D['cant']) < 9.5); lo = X[2].min(); g = (X[2] < lo+2.) & (c == 2); fix = s | g; u = np.zeros(X.shape[1]); u[g] = 1.; I = np.flatnonzero(~fix); A = K[I][:, I].tocsr(); rb = np.zeros((len(I), 6)); ci, xi = c[I], X[:, I]
    for i in range(3): rb[ci == i, i] = 1
    for i, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))): rb[ci == a, 3+i] = -xi[b, ci == a]; rb[ci == b, 3+i] = xi[a, ci == b]
    u[I] = pyamg.smoothed_aggregation_solver(A, B=rb, max_coarse=400).solve(-(K[I]@u), tol=1e-6, accel='cg', maxiter=400); f = K@u; k = f[g].sum()
    G = B.interpolate(u).grad.mean(-1); e = (G+G.transpose(1, 0, 2))/2; q = np.sqrt((e**2).sum((0, 1))*2/3); return k, float(np.percentile(q, 99))*100/k, m.nelements
if __name__ == '__main__' and sys.argv[1] == 'one':
    n = sys.argv[2]; sys.path.insert(0, str(R/'cad')); D = json.loads((R/f'designs/{n}.json').read_text()); D['parts'] = f'out/parts/{n}'; import fe3d; M = json.loads((R/'materials.json').read_text())
    L = json.loads((R/'bench/results_v5/v0.17.json').read_text())['loads']['w_fore']; k, e, _ = spring(D); mat = M[D['material']['forearm']]
    o, _ = fe3d.solve('forearm', D, [(w[:3], np.array(w[3:])*1000) for w in (L['once'], L['million'])], mat, 4.); print(f"foot spring {k:.1f} N/mm, strain at 100 N {e:.3f} | forearm safety once {fe3d.safety(o[0], mat):.2f}, million steps {fe3d.safety(o[1], mat, True):.2f}, bends {max(o[0]['moves_mm'])} mm"); sys.exit()
if __name__ == '__main__':
    B = json.loads((R/f'designs/{sys.argv[1]}.json').read_text()); V = json.loads(Path(sys.argv[2]).read_text())
    def run(it):
        i, (n, c) = it; t = f'v0.0.{i+1}'; p = R/f'designs/{t}.json'; p.write_text(json.dumps({**B, **c})); env = {**os.environ, 'DESIGN': t, 'TRIAL': '1', 'OPENBLAS_NUM_THREADS': '1'}; sh = lambda *a: subprocess.run([sys.executable, *a], env=env, capture_output=True, text=True, cwd=R)
        try:
            b = sh('cad/leg.py'); c_ = sh('cad/checks.py'); s = sh('cad/light_try.py', 'one', t); r = json.loads((R/f'out/parts/{t}/geometry_report.json').read_text())['parts']; w = [l.strip() for l in c_.stdout.splitlines() if 'safety' in l]; low = min(w, key=lambda l: float(l.split('safety ')[1].split()[0]))
            return f"{n:16} foot {r['foot']['solid_g']} g, forearm {r['forearm']['solid_g']} g | {(b.stdout.splitlines() or [b.stderr[-300:]])[-1][:160]} | hand calc: {low} | {s.stdout.strip() or s.stderr[-300:]}"
        finally: p.unlink()
    with ThreadPoolExecutor(5) as ex:
        for l in ex.map(run, enumerate(V.items())): print(l, flush=True)
