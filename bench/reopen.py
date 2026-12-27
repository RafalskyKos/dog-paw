"""Does a folded leg hanging in the air straighten by itself? The dog is held standing, foot off the floor, the elbow is let go fully folded from several shoulder angles, with gravity and joint friction. Straight means less than 20 degrees after 1 s.
With variants also the lying test, falls and "stays folded" counted apart. usage: reopen.py GAITS_OF variants.json   variants as in lie_sweep.py (full designs). -new 30000,31000: lying on scenes nobody was chosen on, 72 per number. reopen.py variants.json -side: only the opening, standing and lying on its side"""
from lie_test import *; import mujoco; from dog import build, Q0
def reopen(D, frs=(0., .1, .2, .3, .5, 1., 2.), side=False):
    """largest friction, N m, at which the leg still opens from every shoulder angle; -1: not even without friction"""
    best = -1.      # side: the dog lies on its side, the weight of the leg does not help
    for fr in frs:
        m = build({**D, 'joint_friction': fr}, {**Q0}, ('FL', 'HL', 'HR')); e, s = m.joint('el'), m.joint('sh'); own = [e.dofadr[0], s.dofadr[0]]; k = m.dof_armature[own].copy(); m.dof_armature[:] = 1e6; m.dof_armature[own] = k; g = [i for i in range(m.nbody) if m.body(i).name not in ('upper', 'fore') and m.body_parentid[i] not in (m.body('fore').id,)]; m.body_gravcomp[g] = 1
        if side: m.opt.gravity[:] = 0, 9.81, 0
        for a in (-15, 0, 20, 36):
            d = mujoco.MjData(m); d.qpos[2] += .3; d.qpos[e.qposadr[0]] = np.radians(-D['flex_max']+.5); d.qpos[s.qposadr[0]] = np.radians(a)
            for _ in range(1000): mujoco.mj_step(m, d)
            if np.degrees(d.qpos[e.qposadr[0]]) < -20: return best
        best = fr
    return best
def fresh(n, c, seeds):
    vest_stiffness(c); o = []
    for q in seeds:
        for f in ('', '_s1'):
            g = json.loads((R/f'bench/results_v{VERSION}{f}/{n}.json').read_text())['gaits']
            for k in range(3): o += [(c, g[k], g[k], s, (q, f, k, s[0]), False) for s in scenes(q+(500 if f else 0)+k*150) if s[1] == 'lie']
    return o
def work(j): return one(j[1]) if j[0] == 'lie' else reopen(j[1])
if __name__ == '__main__':
    if '-side' in sys.argv:
        for k, c in json.loads(Path(sys.argv[1]).read_text()).items(): print(f'{k:20} on its side opens up to {reopen(c, (0., .02, .05, .1, .15, .2, .3), True):.2f} N m, hanging {reopen(c):.2f}', flush=True)
        sys.exit()
    n = sys.argv[1]; V = json.loads(Path(sys.argv[2]).read_text()); J = []
    for k, c in V.items(): J += [(k, ('lie', j)) for j in (fresh(n, c, [int(q) for q in sys.argv[sys.argv.index('-new')+1].split(',')]) if '-new' in sys.argv else jobs(n, c))]+[(k, ('open', c))]
    with ProcessPoolExecutor(10) as ex: r = list(ex.map(work, [j for _, j in J], chunksize=4))
    for k in V:
        q = [x for (a, j), x in zip(J, r) if a == k and j[0] == 'lie']; o = [x for (a, j), x in zip(J, r) if a == k and j[0] == 'open'][0]
        print(f'{k:34} fell {sum(bool(x[1]) for x in q):2} stays folded or low {sum(not x[1] and not x[2] for x in q):2} of {len(q)} | press {np.mean([x[5] for x in q]):.2f} rest {np.median([x[6] for x in q]):.3f} | opens in the air up to {o:.2f} N m', flush=True)
