"""Passive leg simulation built directly from designs/*.json, the same file the CAD uses, so model and parts cannot drift apart.
Trunk motion is prescribed. x forward, z up, SI inside, mm in the design file. Positive shoulder angle = leg back; flex >= 0."""
import copy, json, math, os
from pathlib import Path
import numpy as np, mujoco
os.environ.setdefault('OMP_NUM_THREADS', '1')
R = Path(__file__).resolve().parent.parent; BW = 14*9.81
def flex_limit(D):
    """how far the elbow can fold before the forearm meets the tongue (r 24) or the swing-band pin; deg"""
    E = D['E']; a = lambda p: 180-math.degrees(math.atan2(p[0]-E[0], p[1]-E[1])); g = lambda p, r: a(p)-math.degrees(math.asin(min(1, (r+D.get('fore_half', 11.))/math.dist(p, E))))
    return round(min(g(D['S'], 24.5), g(D['link_pin'], 3.) if not D.get('outer_links') else 999)-math.degrees(math.atan2(D.get('foot_x', 0)-E[0], E[1]-66))-2)
def design(v): return json.loads((R/f'designs/{v}.json').read_text())
CHEST = lambda D: (D['body']['c'][2]-D['body']['r'][2]-4)/1000          # lowest chest point incl. cradle, standing

def xml(D, q=None):
    q = dict(dict(mu=.7, vest=8., dE=0., band=1., bandk=1., sw=1., swk=1., m=1., short=0., foot=1., dt=.0005, lock=False, stopref=.002), **(q or {}))
    q['short'] += D.get('clear', 0.); m = lambda p: (p[0]/1000, p[1]/1000)
    S, A, L, F = map(m, (D['S'], D['anchor'], D['link_pin'], D['front'])); E = ((D['E'][0]+q['dE'])/1000, D['E'][1]/1000); lev = D['lever']/1000
    tip = (E[0]-lev, E[1]); d = math.dist
    def free(a, b, F0, k): return max(d(a, b)-F0/(k*1000), .002)
    b, s = D['band'], D['swing']; eb = free(A, tip, b['F0']*q['band'], b['k']*q['bandk']); es = free(L, F, s['F0']*q['sw'], s['k']*q['swk'])
    kv = q['vest']*1000; lo, hi = ('-.1', '.1') if q['lock'] else D['stop']; sr = f'solreflimit="{q["stopref"]} 1"'
    g = lambda x, z, r, o, n='': f'<geom {n} type="cylinder" size="{r} .015" euler="90 0 0" pos="{x-o[0]:.5f} 0 {z-o[1]:.5f}" mass="0" friction="{q["mu"]}"/>'
    fx = D.get('foot_x', 0)/1000; r = .002; cx = sum(p[0] for p in D['sole'])/len(D['sole']); cz = 25
    def inset(p):
        v = (cx-p[0], cz-p[1]); n = math.hypot(*v); return (p[0]+v[0]/n*2)/1000, (p[1]+v[1]/n*2)/1000+q['short']/1000
    pts = [p for a, c in zip(D['sole'], D['sole'][1:]+D['sole'][:1]) for p in (a, ((a[0]+c[0])/2, (a[1]+c[1])/2))]
    foot = ''.join(g(*inset(p), r, E, 'group="1"') for p in pts); er = D['elbow_r']/1000
    dead = ''.join(g(p[0]/1000, p[1]/1000+.003, .003, S) for p in D['block'])
    M = {k: v*q['m'] for k, v in D['mass'].items()}
    return f'''<mujoco><option timestep="{q['dt']}" integrator="implicitfast"/><compiler angle="degree"/><default><geom contype="1" conaffinity="0" solref="0.003 1" solimp="0.95 0.99 0.0005"/></default>
<worldbody><geom type="plane" size="50 1 .1" contype="0" conaffinity="1" friction="0.0001" solref="0.003 1" solimp="0.95 0.99 0.0005"/>
<body name="trunk" pos="{S[0]} 0 {S[1]-q['short']/1000*0}" gravcomp="1"><joint name="x" type="slide" axis="1 0 0"/><joint name="z" type="slide" axis="0 0 1"/><geom type="sphere" size=".01" mass="1000" contype="0"/>
 <body name="mount"><joint name="vest" type="slide" axis="0 0 1" stiffness="{kv}" damping="{60*(kv/8000)**.5}"/><geom type="sphere" size=".01" mass=".1" contype="0"/><site name="f" pos="{F[0]-S[0]} 0 {F[1]-S[1]}"/>
  <body name="upper"><joint name="sh" axis="0 1 0" range="{lo} {hi}" limited="true" damping=".02" armature="1e-5" {sr}/>
   <geom type="capsule" size=".008" fromto="0 0 0 {E[0]-S[0]} 0 {E[1]-S[1]}" mass="{M['upper']}" contype="0"/>{dead}
   <site name="a" pos="{A[0]-S[0]} 0 {A[1]-S[1]}"/><site name="l" pos="{L[0]-S[0]} 0 {L[1]-S[1]}"/>
   <body name="fore" pos="{E[0]-S[0]} 0 {E[1]-S[1]}"><joint name="el" axis="0 1 0" range="-{D['flex_max']} 0" limited="true" damping=".01" armature="1e-5" {sr}/>
    <geom type="capsule" size=".008" fromto="0 0 0 {fx-E[0]} 0 {.066-E[1]}" mass="{M['fore']}" contype="0"/><site name="b" pos="{-lev} 0 0"/>{g(E[0], E[1], er, E)}{g(tip[0], tip[1], .0065, E)}
    <body name="foot"><joint name="tpu" type="slide" axis="0 0 1" stiffness="{D.get("foot_k", 40)*1000*q["foot"]}" range="-1 {D.get("foot_travel", 15)/1000}" limited="true" solreflimit="0.004 1" damping="{80*(D.get("foot_k", 40)/40)**.5:.1f}"/><geom type="sphere" size=".015" pos="{fx-E[0]} 0 {.03-E[1]}" mass="{M['foot']}" contype="0"/>{foot}</body></body></body></body></body></worldbody>
<tendon><spatial name="band" stiffness="{b['k']*1000*q['bandk']}" springlength="0 {eb:.5f}" damping="1"><site site="a"/><site site="b"/></spatial>
<spatial name="swing" stiffness="{s['k']*1000*q['swk']}" springlength="0 {es:.5f}" damping="1"><site site="l"/><site site="f"/></spatial></tendon></mujoco>'''

def run(D, q, traj, T):
    """columns: t, shoulder, flex, ground force N, shoulder speed, vest spring force N"""
    m = mujoco.MjModel.from_xml_string(xml(D, q)); d = mujoco.MjData(m); n = int(T/m.opt.timestep); out = np.zeros((n, 6)); f6 = np.zeros(6); kv = m.jnt_stiffness[2]
    for i in range(n):
        x, vx, ax, z, vz, az = traj(d.time); d.qpos[0], d.qvel[0], d.qpos[1], d.qvel[1] = x, vx, z, vz
        d.qfrc_applied[0], d.qfrc_applied[1] = 1000*ax, 1000*az; mujoco.mj_step(m, d); fz = 0
        for c in range(d.ncon):
            mujoco.mj_contactForce(m, d, c, f6); fz += abs(d.contact[c].frame[2]*f6[0]+d.contact[c].frame[5]*f6[1]+d.contact[c].frame[8]*f6[2])
        out[i] = d.time, math.degrees(d.qpos[3]), -math.degrees(d.qpos[4]), fz, d.qvel[3], kv*d.qpos[2]
    w = max(1, round(.010/m.opt.timestep)); c = np.cumsum(np.r_[np.zeros(w), out[:, 3]]); out[:, 3] = (c[w:]-c[:-w])/w      # 10 ms average: single-step contact chatter is not pressure
    return out
def seg(t, t0, T):
    q = min(max((t-t0)/T, 0), 1); return q*q*(3-2*q), (6*q*(1-q)/T if 0 < q < 1 else 0)

def walk(D, q=None, v=.6, P=.6, bob=.010, sink=.004, cycles=6):
    w = 2*math.pi/P; o = run(D, q, lambda t: (v*t, v, 0, -sink-bob*math.cos(w*t), bob*w*math.sin(w*t), bob*w*w*math.cos(w*t)), P*cycles)
    s = o[o[:, 0] > P*(cycles-3)]; N = s[:, 3]/BW; on = N > .1; fwd = s[:, 4] < -.5
    return dict(peak=N.max(), support=N.mean(), duty=on.mean(), buckle=s[on, 2].max() if on.any() else 99., scuff=N[fwd].mean() if fwd.any() else 0.), s
def liedown(D, q=None, back=0., T=1.2, up=True):
    """stand, lie until the chest is on the floor, rest, get up"""
    drop = CHEST(D); t2 = .2+T+.4
    def tr(t):
        a, da = seg(t, .2, T); b, db = seg(t, t2, 1.) if up else (0, 0); e, de = a-b, da-db; return -back*e, -back*de, 0, -drop*e, -drop*de, 0
    o = run(D, q, tr, t2+(1.6 if up else 0)); t = o[:, 0]; N = o[:, 3]/BW; r = (t > t2-.15) & (t < t2)
    return dict(lie=N[t < t2].max(), rest=N[r].mean(), fold=o[r, 2].mean(), over_ms=float((N[t < t2] > 1).sum()*(q or {}).get('dt', .0005)*1000), up=o[-1, 2] if up else 0.), o
