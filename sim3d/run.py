"""Run one scene, record forces and motion. Everything in body weights (BW), mm and degrees."""
import sys, math, numpy as np, mujoco
from dog import *
def rollout(D=None, q=None, legs=('FL', 'HL', 'HR'), T=6., v=.6, ref=None, script=None, film=None, stl=None, dz=0., **kw):
    """script(t, brain, data): changes commands or pushes the dog. Returns metrics and time series"""
    q = {**Q0, **(q or {})}; m = build(D, q, legs, stl, show=bool(film)); d = mujoco.MjData(m); stand_pose(m, d, legs, kw.get('home')); d.qpos[2] += .001; b = Brain(m, d, legs, **kw); b.grip = min(q['mu'], .8)/.7*.9
    b.ref.update(v=v, **(ref or {})); z0 = b.com()[2]; b.ref['z'] = b.ref.get('z', z0) if ref and 'z' in ref else z0-.002+dz
    paws = {b.paw[n]: i for i, n in enumerate(legs)}; tr = m.body('trunk').id; pros = {i for i in range(m.ngeom) if 'sole' in (m.geom(i).name or '')}; chest = m.geom('chest').id; mech = {i for i in range(m.ngeom) if m.geom_contype[i] == 4}
    PB = ((0, m.body('fore').id), (6, m.body('upper').id)) if D else (); AQ = [m.joint(x).qposadr[0] for x in ('sh', 'el')] if D else []
    ghost = D and D.get('ideal', {}).get('clear'); air = False; G_ = sorted(pros)      # ideal: a foot that never touches the floor on its way forward. clear: true lets go once the foot is unloaded, 'lift' also as soon as the leg starts forward, loaded or not. Only for asking what limits the dog
    if D and D.get('ideal', {}).get('tuck'):      # ideal: the leg is folded away and held (give a narrow 'stop'), so that it does not touch the floor. If it does touch, the load is counted. What the leg costs just by being carried
        d.qpos[AQ[0]] = math.radians(sum(D['stop'])/2)
    n = int(T/m.opt.timestep); log = np.zeros((n, 43)); floor = {i for i in range(m.ngeom) if m.geom_type[i] == mujoco.mjtGeom.mjGEOM_PLANE or m.geom_bodyid[i] == 0}; f6 = np.zeros(6); bw = b.BW; frames = []; fell = None
    for i in range(n):
        t = d.time
        if script: script(t, b, d)
        if i % 2 == 0: b.step(t, 2)
        mujoco.mj_step(m, d)
        if i % 2: log[i] = log[i-1]; continue
        if ghost:
            a_, w_ = math.degrees(d.qpos[AQ[0]]), d.qvel[m.joint('sh').dofadr[0]]; was = air
            air = (w_ < .2 and a_ > D['stop'][0]+4) if air else (a_ > 8 and (log[i-1, 7] < .04 or ghost == 'lift' and w_ < -1) and t > .3)
            if air != was: m.geom_contype[G_] = 0 if air else 4; m.geom_conaffinity[G_] = 0 if air else 2
        fz = np.zeros(4); fp = np.zeros(3); wr = np.zeros(12); fc = fm = fo = 0.
        for c in range(d.ncon):
            k = d.contact[c]; mujoco.mj_contactForce(m, d, c, f6); F = k.frame.reshape(3, 3).T@f6[:3]; g = {k.geom1, k.geom2}; F = F*(1 if m.geom_bodyid[k.geom1] == 0 else -1)
            w = g & paws.keys()
            if w: fz[paws[w.pop()]] += F[2]
            elif chest in g and g & mech: fm += np.linalg.norm(f6[:3])
            elif g & pros:
                fp += F
                for a_, nm in PB:                      # load on the forearm (about the elbow) and on the tongue (about the axle), in the part's own axes
                    Rb = d.xmat[nm].reshape(3, 3); xp = d.xpos[nm]; wr[a_:a_+3] += Rb.T@F; wr[a_+3:a_+6] += Rb.T@cross(k.pos-xp, F)
            elif chest in g: fc += F[2]
            elif g & floor: fo += abs(F[2])      # an elbow, a hock or a stiff part of the prosthesis on the floor: it carries weight, so it must be seen
        e = np.degrees(rpy(d.xmat[tr].reshape(3, 3))); c, cv = b.com(), b.comv()
        if b.pr: vest = b.vk*d.qpos[b.vq]+m.dof_damping[b.vd]*d.qvel[b.vd]; ang = np.degrees(d.qpos[AQ])
        else: vest, ang = [0]*6, [0, 0]
        log[i] = np.concatenate([[t], fz/bw, fp/bw, [fc/bw, fm/bw], e, c, cv, vest, ang, d.qvel[3:6], wr, [fo/bw]])
        if film and i % int(1/film/m.opt.timestep) == 0: frames.append(d.qpos.copy())
        if abs(e[0]) > 50 or abs(e[1]) > 50 or not np.isfinite(c).all() or (c[2] < .13 and not (ref or {}).get('low')): fell = t; log = log[:i+1]; break
    return dict(fell=fell, bw=bw, legs=legs, P=b.P, log=log, frames=frames, m=m, failed=b.failed, brain=b)
COL = dict(t=0, F=slice(1, 5), P=slice(5, 8), chest=8, rub=9, rpy=slice(10, 13), c=slice(13, 16), v=slice(16, 19), vest=slice(19, 25), ang=slice(25, 27), w=slice(27, 30), fore=slice(30, 36), ton=slice(36, 42), other=42)
def smooth(x, w=10): return np.apply_along_axis(lambda a: np.convolve(a, np.ones(w)/w, 'same'), 0, x)
def metrics(r, t0=3.):
    L = r['log']
    if r['fell'] is not None and L[-1, 0] < t0+1: return dict(fell=r['fell'])
    s = L[L[:, 0] >= t0]; F = smooth(s[:, COL['F']]); P = smooth(s[:, COL['P']]); out = dict(fell=r['fell'], v=float(s[:, 16].mean()))
    for i, n in enumerate(r['legs']): on = F[:, i] > .03; out[n] = dict(peak=float(F[:, i].max()), mean=float(F[:, i].mean()), duty=float(on.mean()))
    out['pros'] = dict(peak=float(P[:, 2].max()), mean=float(P[:, 2].mean()), duty=float((P[:, 2] > .03).mean()), side=float(abs(P[:, 1]).max()), drag=float(P[:, 0].mean()))
    out.update(roll=float(np.ptp(np.percentile(s[:, 10], (2, 98)))), pitch=float(np.ptp(np.percentile(s[:, 11], (2, 98)))), bob=float(np.ptp(np.percentile(s[:, 15], (2, 98)))*1000), rub=float(s[:, COL['rub']].max()), chest=float(s[:, 8].max()), other=float(s[:, 42].mean()), drift=float(np.ptp(s[:, 14])*1000), yaw=float(np.ptp(s[:, 12])))
    on = s[:, 7] > .15; out['fold'] = float(np.percentile(-s[on, 26], 95)) if on.any() else 0.      # elbow bend while the prosthesis carries
    return out
if __name__ == '__main__':
    import json, time
    for name, D, legs in (('4 legs', None, ('FL', 'FR', 'HL', 'HR')), ('3 legs', None, ('FL', 'HL', 'HR')), ('3 legs + v0.10', design('v0.10'), ('FL', 'HL', 'HR'))):
        t = time.time(); r = rollout(D, legs=legs, T=6.); print(name, f'{time.time()-t:.1f}s', json.dumps(metrics(r), default=lambda x: round(x, 3)))
