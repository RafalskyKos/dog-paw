"""Is a result of a leg that never touches the floor honest? Total paw load must equal the whole weight, and no other part may lean on the floor.
Also: the same walk with the leg's or the vest's weight taken away. usage: tuck_check.py gaits.json variants.json"""
from paces import *
import run as RR
def look(a):
    n, p, x, D, tag = a; legs = ('FL', 'HL', 'HR'); k = args(np.array(x)); v = PACE[p]; ro = rollout(D, {}, legs=legs, T=5., v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), film=100, **k); L = ro['log']; m = ro['m']; L = L[int(len(L)*.4):]
    d = mujoco.MjData(m); S = [i for i in range(m.ngeom) if 'sole' in (m.geom(i).name or '')]; fl = [i for i in range(m.ngeom) if m.geom_type[i] == 0][0]; low = []; other = {}
    for q in ro['frames'][200:]:
        d.qpos[:] = q; mujoco.mj_forward(m, d)
        if S: low.append(min(d.geom_xpos[i][2]-m.geom_size[i][0] for i in S)*1000)
        for c in range(d.ncon):
            g = {d.contact[c].geom1, d.contact[c].geom2}
            if fl in g: o = (g-{fl}).pop(); nm = m.body(m.geom_bodyid[o]).name+'/'+(m.geom(o).name or '?'); other[nm] = other.get(nm, 0)+1
    e = one((D, legs, x, (None, v, 1.), 5.)); t = e[1] or {}
    return f"{n:12} {p:5} {tag:14} effort {e[0]:5.2f} weight {ro['bw']/9.81:.2f} kg | paws {L[:, 1:5].sum(1).mean():.3f} leg {L[:, 7].mean():.3f} chest {L[:, 8].mean():.3f} (sum must be 1) | lowest foot {np.min(low) if low else 0:.0f} mm, below floor {np.mean(np.array(low) < 0) if low else 0:.2f} | "+' '.join(f'{k} {t[k]:.2f}' for k in ('front', 'hind', 'front_mean', 'rock', 'bob', 'energy') if k in t)+f' | touching floor {other}'
if __name__ == '__main__':
    a = sys.argv; G = json.loads(Path(a[1]).read_text()); B = design('v0.17'); V = {n: {**B, **c} for n, c in json.loads(Path(a[2]).read_text()).items()}; V.update({'none': None, 'v0.17': B}); J = []
    for n, p, x, _ in G:
        if p != 'trot' or n not in ('none', 'tucked'): continue
        J.append((n, p, x, V[n], 'as is'))
        if n == 'tucked':
            for tag, I in (('leg weightless', dict(mass=.02)), ('all weightless', dict(mass=.02, vest_mass=.02))): J.append((n, p, x, {**V[n], 'ideal': {**V[n]['ideal'], **I}}, tag))
            J.append((n, p, x, None, 'nothing on'))
        else: J.append((n, p, x, V['tucked'], 'tucked put on'))
    for D in {id(j[3]): j[3] for j in J}.values(): D and vest_stiffness(D)
    with ProcessPoolExecutor(9) as ex:
        for s in ex.map(look, J): print(s, flush=True)
