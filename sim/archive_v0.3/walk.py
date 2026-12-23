"""Planar passive-dynamics test of the leg (MuJoCo). The trunk follows a prescribed walk; the leg has no motors.
Question answered: does the leg hold, clear the ground and fold, for a given geometry? SI units.
x forward, z up. Hinge +angle = foot moves backwards; elbow flexion is negative."""
import math, sys, json, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np, mujoco

BW = 14*9.81
V01 = dict(zs=.268, ze=.200, off=.008, short=0., F0=80., k=3000., lever=.022, ax=-.004, az=.036,
           ks=1.0, s0=0., m_up=.095, m_fore=.102, m_foot=.125, locked=False)

def xml(p):
    zs, ze, off, sh = p['zs'], p['ze'], p['off'], p['short']
    L0 = math.hypot(p['ax']+p['lever'], p['az']); spr = L0-p['F0']/p['k']
    rng = '-0.1 0.1' if p['locked'] else f"-26 {p.get('stop_back', 26)}"
    lo = ze-sh                                     # elbow-to-sole length
    pts = [(-.024, .010), (-.012, .003), (0, 0), (.013, .001), (.026, .005), (.035, .013)]
    r = .006
    sph = ''.join(f'<geom type="cylinder" size="{r} .015" euler="90 0 0" pos="{x-off:.4f} 0 {-(lo-.045)+z+r-.045:.4f}" mass="0" friction="{p.get("mu",.7)}"/>' for x, z in pts)
    return f'''<mujoco><option timestep="0.0005" integrator="implicitfast"/><compiler angle="degree"/>
<default><geom contype="1" conaffinity="0"/></default>
<worldbody><geom name="floor" type="plane" size="50 1 .1" contype="0" conaffinity="1" friction="1"/>
<body name="trunk" pos="0 0 {zs-sh}" gravcomp="1"><joint name="x" type="slide" axis="1 0 0"/><joint name="z" type="slide" axis="0 0 1"/>
 <geom type="sphere" size=".01" mass="1000" contype="0"/>
 <body name="mount"><joint name="vest" type="slide" axis="0 0 1" stiffness="8000" damping="60"/>
  <geom type="sphere" size=".01" mass=".1" contype="0"/>
  <body name="upper"><joint name="sh" axis="0 1 0" range="{rng}" limited="true" stiffness="{p['ks']}" springref="{p['s0']}" damping=".02" armature="1e-5" solreflimit="0.002 1"/>
   <geom type="capsule" size=".008" fromto="0 0 0 {off} 0 {ze-zs}" mass="{p['m_up']}" contype="0"/>
   <site name="a" pos="{off+p['ax']} 0 {ze-zs+p['az']}"/>
   <body name="fore" pos="{off} 0 {ze-zs}"><joint name="el" axis="0 1 0" range="-110 0" limited="true" damping=".01" armature="1e-5" solreflimit="0.004 1"/>
    <geom type="capsule" size=".008" fromto="0 0 0 {-off} 0 {-(lo-.06)}" mass="{p['m_fore']}" contype="0"/><site name="b" pos="{-p['lever']} 0 0"/>
    <geom name="elbow" type="sphere" size=".015" mass="0" friction=".5"/>
    <body name="foot"><joint name="tpu" type="slide" axis="0 0 1" stiffness="40000" damping="80"/>
     <geom type="sphere" size=".015" pos="{-off} 0 {-(lo-.03)}" mass="{p['m_foot']}" contype="0"/>{sph}</body></body></body></body></body></worldbody>
<tendon><spatial name="band" stiffness="{p['k']}" springlength="0 {spr:.5f}" damping="1"><site site="a"/><site site="b"/></spatial></tendon></mujoco>'''

def run(p, traj, T, rec=False):
    m = mujoco.MjModel.from_xml_string(xml(p)); d = mujoco.MjData(m); n = int(T/m.opt.timestep); out = np.zeros((n, 6)); f6 = np.zeros(6)
    for i in range(n):
        x, vx, axx, z, vz, azz = traj(d.time)
        d.qpos[0], d.qvel[0], d.qpos[1], d.qvel[1] = x, vx, z, vz
        M = 1000.; d.qfrc_applied[0], d.qfrc_applied[1] = M*axx, M*azz
        mujoco.mj_step(m, d)
        fz = fx = 0
        for c in range(d.ncon):
            mujoco.mj_contactForce(m, d, c, f6); R = d.contact[c].frame.reshape(3, 3); w = R.T@f6[:3]; fz += abs(w[2]); fx += w[0]*np.sign(w[2])
        out[i] = d.time, math.degrees(d.qpos[3]), -math.degrees(d.qpos[4]), fz, fx, d.qvel[3]
    return out

def walk(p, v=.6, P=.6, bob=.010, sink=.004, cycles=8):
    def tr(t):
        w = 2*math.pi/P; ramp = 1.
        return v*t, v, 0, -sink-bob*math.cos(w*t), bob*w*math.sin(w*t), bob*w*w*math.cos(w*t)
    o = run(p, tr, P*cycles); s = o[o[:, 0] > P*(cycles-4)]
    load = s[:, 3]; on = load > .1*BW; fwd = s[:, 5] < -.5      # leg swinging forward relative to body
    return dict(peak=load.max()/BW, duty=on.mean(), buckle=s[on, 2].max() if on.any() else 99, scuff=load[fwd].mean()/BW if fwd.any() else 9,
                back=s[:, 1].max(), front=-s[:, 1].min(), flex=s[:, 2].max(), impulse=load.mean()/BW), s

CHEST = .182      # chest height above the floor when standing, placeholder dog
def lie(p, back=.06, drop=CHEST, T=1.2):
    """Down until the chest touches the floor. rest = load still pushing into the vest while lying."""
    def tr(t):
        q = min(max((t-.2)/T, 0), 1); e = q*q*(3-2*q); de = 6*q*(1-q)/T if 0 < q < 1 else 0
        return -back*e, -back*de, 0, -drop*e, -drop*de, 0
    o = run(p, tr, T+.5); return dict(peak=o[:, 3].max()/BW, flex=o[-1, 2], rest=o[-200:, 3].mean()/BW)

if __name__ == '__main__':
    r = lambda d: {k: round(float(v), 2) for k, v in d.items()}
    for name, p in dict(v01=V01, v01_locked=dict(V01, locked=True), v01_soft_swing=dict(V01, ks=3.)).items():
        print(name, 'walk', r(walk(p)[0])); print('   lie', {b: r(lie(p, b)) for b in (0, .03, .06, .1)})
