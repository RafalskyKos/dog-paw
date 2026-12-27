"""Does joint friction hold the joint, or only slow it down? The leg hangs without gravity, the elbow is let go folded: it must stay when friction is above the torque of the band and open when it is below.
usage: friction_check.py v0.21"""
import sys; from run import *; from dog import *
D0 = design(sys.argv[1]); vest_stiffness(D0); bad = []
for fr in (0, .05, .1, .2, .5, 1.):
    m = build({**D0, 'joint_friction': fr}, {**Q0}, ('FL', 'HL', 'HR')); d = mujoco.MjData(m); m.opt.gravity[:] = 0; f = m.joint('el'); keep = m.dof_armature[f.dofadr[0]]; m.dof_armature[:] = 1e6; m.dof_armature[f.dofadr[0]] = keep; o = []      # everything but the elbow is frozen
    for a in (-66, -60, -50, -30):
        mujoco.mj_resetData(m, d); d.qpos[2] += 1.; d.qpos[f.qposadr[0]] = np.radians(a); mujoco.mj_forward(m, d); tq = float(d.qfrc_passive[f.dofadr[0]])
        for _ in range(1000): mujoco.mj_step(m, d)
        e = float(np.degrees(d.qpos[f.qposadr[0]])); o.append(f'{a}: band {tq:.2f} N m, after 1 s {e:.0f}')
        if (tq > fr*1.15+.02 and e < a+3) or (tq < fr*.85 and abs(e-a) > 3): bad.append((fr, a, round(tq, 2), round(e)))
    print(f'friction {fr:4} |', ' | '.join(o))
print('OK' if not bad else f'WRONG {bad}'); sys.exit(bool(bad))
