"""Whole-dog 3D physics. The trunk is FREE (6 degrees of freedom): it can fall, tip, twist and trip.
Real legs are driven by a balance controller (predictive, one stride ahead); the prosthesis is fully passive and gets
no commands. Geometry and mass of the prosthesis come from the same STL files that would be printed.
Frame: x forward, y left, z up. Design file frame: x forward, y toward the dog's midline from the right, z up, mm."""
import json, math, os
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'): os.environ.setdefault(_k, '1')
from pathlib import Path
import numpy as np, mujoco, osqp, scipy.sparse as sp
R = Path(__file__).resolve().parent.parent
G = 9.81
MAT = json.loads((R/'materials.json').read_text())
# --- the dog (beagle, 14 kg with four legs). Leg masses: German Shepherd data scaled by body mass, see docs/research.md
M0, M_FORE, M_HIND = 14.0, .045, .068
HIP = dict(FL=(0., .055, .263), FR=(0., -.055, .263), HL=(-.40, .055, .285), HR=(-.40, -.055, .285))
LINK = dict(F=(.145, .150), H=(.165, .165))
C0 = np.array([-.13, 0., .275])                       # trunk frame origin while standing

def design(v): D = json.loads((R/f'designs/{v}.json').read_text()); D['parts'] = f'out/parts/{v}'; D.setdefault('full_weight', 1); return D      # full weight for every design since benchmark v8

_ic = {}
def _inertial(D, stl, n, o, scale=1.):
    key = (str(stl), n, tuple(np.round(o, 6)), scale, json.dumps(D.get('material')), (stl/f'{n}.stl').stat().st_mtime)
    if key not in _ic: _ic[key] = _inertial0(D, stl, n, o, scale)
    return _ic[key]
def _inertial0(D, stl, n, o, scale=1.):
    """mass, centre and inertia of a printed part, from its solid"""
    import trimesh
    mt = D.get('material', {}).get(n); rho = (MAT[mt]['rho'] if mt else dict(foot=1.21, vest_pad=.06).get(n, 1.27*.85))*1000*scale        # default: PETG 1.27 at ~85% effective fill
    m = trimesh.load(stl/f'{n}.stl'); m.apply_scale(.001)
    if abs(m.volume) < 1e-9: return ''
    I = m.moment_inertia*rho; c = m.center_mass-np.array(o)
    return f'<inertial pos="{c[0]:.5f} {c[1]:.5f} {c[2]:.5f}" mass="{abs(m.volume)*rho:.5f}" fullinertia="{I[0,0]:.3e} {I[1,1]:.3e} {I[2,2]:.3e} {I[0,1]:.3e} {I[0,2]:.3e} {I[1,2]:.3e}"/>'

STEEL, ALU = 7850., 2700.; _fw = {}
METAL = dict(fixed=(('shoulder_axle', STEEL), ('crank_in', ALU), ('crank_out', ALU), ('band_pin_in', STEEL), ('band_pin_out', STEEL), ('front_pin', STEEL)), upper=(('link_in', STEEL), ('link_out', STEEL), ('link_pin', STEEL), ('elbow_axle', STEEL), ('stop_pin', STEEL)), forearm=(('lever_pin', STEEL), ('foot_bolt', STEEL)))
BEARING = dict(upper=('S', .005), forearm=('E', .004))      # 6800 and 688, two of each, kg a piece by catalogue
SMALL = (('screws', .016), ('straps', .060))                # 8 screws M4 and nuts; two straps 25 mm with buckles: a guess, weigh them
def full_weight(D, stl):
    """every body with everything that is on it: name -> list of (kg, centre in m, inertia about it) in the frame of the drawings"""
    k = (str(stl), json.dumps(D.get('material')), json.dumps(D['S']+D['E']))
    if k not in _fw:
        import trimesh
        def one(f, rho): m = trimesh.load(stl/f'{f}.stl'); m.apply_scale(.001); return f, abs(m.volume)*rho, np.array(m.center_mass), m.moment_inertia*rho*(1 if m.volume > 0 else -1), m.extents
        rho = lambda n: MAT[D['material'][n]]['rho']*1000 if n in D.get('material', {}) else dict(foot=1210., vest_pad=60.).get(n, 1270.*.85)
        o = {b: [one('hw_'+n, q) for n, q in L if (stl/f'hw_{n}.stl').exists()] for b, L in METAL.items()}
        o['fixed'] += [one(n, rho(n)) for n in ('mount', 'vest_shell', 'vest_pad') if (stl/f'{n}.stl').exists()]; o['forearm'].append(one('spacer', rho('spacer')))
        for b, (c, w) in BEARING.items(): o[b].append(('bearings', 2*w, np.array([D[c][0], 0, D[c][1]])/1000, np.eye(3)*2*w*.012**2, np.ones(3)*.02))
        c = np.average([q[2] for q in o['fixed']], axis=0, weights=[q[1] for q in o['fixed']]); o['fixed'] += [(n, w, c, np.eye(3)*w*.06**2, np.ones(3)*.1) for n, w in SMALL]; _fw[k] = o
    return _fw[k]
def _with_metal(xml, L, o, k):
    """adds the metal to the printed part"""
    import re
    g = lambda n: np.array([float(q) for q in re.search(n+'="([^"]*)"', xml)[1].split()]); a = g('fullinertia'); P = [(g('mass')[0], g('pos'), np.array([[a[0], a[3], a[4]], [a[3], a[1], a[5]], [a[4], a[5], a[2]]]))]+[(w*k, c-np.array(o), I*k) for _, w, c, I, _ in L]
    M = sum(p[0] for p in P); c = sum(p[0]*p[1] for p in P)/M; I = sum(i+w*((q-c)@(q-c)*np.eye(3)-np.outer(q-c, q-c)) for w, q, i in P)
    return f'<inertial pos="{c[0]:.5f} {c[1]:.5f} {c[2]:.5f}" mass="{M:.5f}" fullinertia="{I[0,0]:.3e} {I[1,1]:.3e} {I[2,2]:.3e} {I[0,1]:.3e} {I[0,2]:.3e} {I[1,2]:.3e}"/>'

_vs = {}
def vest_stiffness(D):
    """how firmly the vest holds the leg: from the pad and strap model, in series with loose skin over the ribs"""
    key = json.dumps([D['vest'], D['body'], D.get('foot_x', 0), D['cant']])
    if key not in _vs:
        import sys; sys.path.insert(0, str(R/'cad')); from pressure import solve
        K = solve(D, D['vest'], (0, 0, 60), (D.get('foot_x', 0), D['cant'], 0), full=True); C = np.linalg.inv(K); c = 1/np.diag(C)      # free, not blocked, stiffness of each direction
        _vs[key] = dict(k=(c[:3]*1000).tolist(), kr=(c[3:]/1000).tolist())
    return _vs[key]
def leg_xml(n, mu):
    x, y, z = np.array(HIP[n])-C0; a, b = LINK[n[0]]; m = M0*(M_FORE if n[0] == 'F' else M_HIND); s = 1 if n[0] == 'F' else -1
    return f'''<body name="{n}" pos="{x} {y} {z}"><joint name="{n}_ab" axis="1 0 0" damping=".05" armature="2e-3"/><joint name="{n}_hip" axis="0 1 0" damping=".05" armature="2e-3"/>
     <geom type="capsule" size=".022" fromto="0 0 0 0 0 {-a}" mass="{.65*m}" contype="0" conaffinity="0" rgba=".75 .55 .35 1"/>
     <geom name="{n}_elbow" type="sphere" size=".02" pos="0 0 {-a}" mass="0" contype="1" conaffinity="2" friction=".5" solref="0.02 1" rgba=".75 .55 .35 1"/>
     <body name="{n}_low" pos="0 0 {-a}"><joint name="{n}_kn" axis="0 1 0" damping=".03" armature="1e-3"/>
      <geom type="capsule" size=".012" fromto="0 0 0 0 0 {-b+.012}" mass="{.27*m}" contype="0" conaffinity="0" rgba=".9 .85 .8 1"/>
      <geom name="{n}_paw" type="sphere" size=".014" pos="0 0 {-b+.014}" mass="{.08*m}" contype="1" conaffinity="2" friction="{mu} .005 .0001" solref="0.02 1" condim="4" rgba=".95 .95 .95 1"/>
      <site name="{n}_foot" pos="0 0 {-b+.014}" size=".004"/></body></body>'''

def prosthesis_xml(D, q, stl, show=False):
    m = lambda p, y=0.: np.array([p[0]/1000, y/1000-.094, p[1]/1000]); S, E = m(D['S']), m(D['E']); E = E+np.array([q['dE']/1000, 0, 0])
    A, L, F = m(D['anchor']), m(D['link_pin']), m(D['front']); lev = D['lever']/1000; tip = E-np.array([lev, 0, 0]); d = lambda a, b: float(np.linalg.norm(a-b)); v = lambda a: ' '.join(f'{x:.5f}' for x in a)
    b, s = D['band'], D['swing']; free = lambda l, F0, k: max(l-F0/(k*1000), .002)
    bi = D.get('biceps'); A = m(bi) if bi else A; eb = free(d(A, tip), b['F0']*q['band'], b['k']*q['band']); es = free(d(L, F), s['F0']*q['sw'], s['k']*q['sw'])
    lo, hi = D['stop']; y = D['cant']; fx = D.get('foot_x', 0); w = D.get('foot_w', 28)/2-3; K = D.get('foot3d', dict(kz=D['foot_k']*1000, kx=D['foot_k']*700., ky=D['foot_k']*2500.)); fk = q['foot']
    V = vest_stiffness(D); I = D.get('ideal', {}); kv = q['vest']*I.get('vest', 1.)      # ideal: only for asking what limits the dog (bench/fresh.py), never in a real design
    O = m((fx, 30-D.get('longer', 0)), y)                                                                    # foot frame
    pts = [p for a, c in zip(D['sole'], D['sole'][1:]+D['sole'][:1]) for p in (a, ((a[0]+c[0])/2, (a[1]+c[1])/2)) if p[1] < 40]
    sole = ''.join(f'<geom name="sole{i}_{j}" type="sphere" size=".004" pos="{v(m((p[0]*(1-.004*1000/45), max(p[1], 0)+4-(0 if p[1] < 20 else 3)-D.get('longer', 0)), y+j*w)-O+np.array([0, 0, q["short"]/1000]))}" mass="0" contype="4" conaffinity="2" priority="1" friction="{q["mu"]*D.get("grip", 1.)} .003 .0001" solref="0.013 1" condim="3" rgba=".2 .2 .25 1"/>' for i, p in enumerate(pts) for j in (-1, 1))
    ms = lambda n: f'<geom type="mesh" mesh="{n}" contype="0" conaffinity="0" group="2" mass="0" rgba="{dict(foot=".15 .15 .2 1", vest_shell=".25 .45 .55 1").get(n, "1 .55 .1 1")}"/>'
    mesh = lambda n, o: '' if not show else ms(n).replace('type=', f'pos="{v(-o)}" type=', 1)
    sc = q['m']*I.get('mass', 1.); sj = 'solreflimit="0.004 1"'; off = np.array([0, .094, 0])               # stl frame has y=0 at the mechanism plane
    MO = C0*[1, 1, 1]                                                                      # vest springs act about the chest centre
    ax = lambda n, a, k, kd, r: f'<joint name="v{n}" type="{"slide" if n in "xyz" else "hinge"}" axis="{a}" stiffness="{k*kv:.4g}" damping="{kd:.3g}" limited="true" range="-{r} {r}" solreflimit="0.01 1"/>'
    mv = .45; cr = lambda k, mm: 2*.35*math.sqrt(k*kv*mm)
    vest = ''.join(ax(n, a, k, cr(k, mv), .025) for n, a, k in zip('xyz', ('1 0 0', '0 1 0', '0 0 1'), V['k']))+''.join(ax(n, a, k, cr(k, .004), 25) for n, a, k in zip('rpw', ('1 0 0', '0 1 0', '0 0 1'), V['kr']))
    parts = f'<geom type="box" size=".05 .03 .02" pos="{v(np.array([-.05, .05, .24])+np.array([0,-.094,0])-MO)}" mass="{(.235 if "vest_mass" not in D else D["vest_mass"])*q["m"]*I.get("vest_mass", 1.)}" contype="0" conaffinity="0" group="3"/>'
    ine = _inertial
    if D.get('full_weight'):      # metal, bearings, screws, straps and the drawn weight of cradle and vest; without it only the printed leg and a rough .235 kg on the chest
        fw = full_weight(D, stl); w_ = D['full_weight']; k_ = q['m']*I.get('vest_mass', 1.); parts = parts if w_ == 'leg' else ''.join(f'<geom type="box" size="{v(np.maximum(e*.29*3**.5, .002))}" pos="{v(c-off-MO)}" mass="{w*k_:.5f}" contype="0" conaffinity="0" group="3"/>' for n, w, c, _, e in fw['fixed'])
        ine = lambda D, stl, n, o, sc: _with_metal(_inertial(D, stl, n, o, sc), fw[n], o, sc) if n in fw and w_ != 'chest' else _inertial(D, stl, n, o, sc)      # 'leg' and 'chest': only there, to ask which grams cost more
    asset = ''.join(f'<mesh name="{n}" file="{stl}/{n}.stl" scale=".001 .001 .001"/>' for n in ('mount', 'upper', 'forearm', 'foot', 'vest_shell')) if show else ''
    fz = f'<joint name="fz" type="slide" axis="0 0 1" stiffness="{K["kz"]*fk}" damping="{2*.2*I.get("foot_loss", 1.)*math.sqrt(K["kz"]*fk*.35):.3g}" limited="true" range="-.001 {D.get("foot_travel", 13)/1000}" solreflimit="0.004 1"/>'
    fx_ = f'<joint name="fx" type="slide" axis="1 0 0" stiffness="{K["kx"]*fk}" damping="{2*.2*math.sqrt(K["kx"]*fk*.35):.3g}" limited="true" range="-.015 .015" solreflimit="0.004 1"/>'
    bump = lambda a, c, r, o: f'<geom type="capsule" size="{r}" fromto="{v(a-o)} {v(c-o)}" mass="0" contype="4" conaffinity="3" group="3" friction=".3" solref="0.005 1"/>'
    ya, ro = np.radians(D.get('arc', [0, 0])); axs = np.array([-math.sin(ya)*math.cos(ro), math.cos(ya)*math.cos(ro), math.sin(ro)])      # tilted shoulder axle: the foot swings along an arc
    arcj = ''.join(f'<joint name="{n}" type="hinge" axis="{a}" stiffness="{k}" damping="{.03*k}" limited="true" range="-20 20" armature="1e-5"/>' for n, a, k in zip(('bside', 'btwist'), ('1 0 0', '0 0 1'), D.get('ball', [0, 0])) if k)      # rubber ball joint: sideways and twist, N m/rad
    body = f'''<body name="mount" pos="{v(MO-C0)}">{vest}{parts}{mesh('mount', MO+off)}{mesh('vest_shell', MO+off)}<site name="sF" pos="{v(F-MO)}"/>{f'<site name="sA" pos="{v(A-MO)}"/>' if bi else ''}
     <body name="upper" pos="{v(S-MO)}">{arcj}<joint name="sh" frictionloss="{D.get('joint_friction', 0)}" solreffriction="0.002 1" solimpfriction="0.999 0.9999 0.001" axis="{v(axs)}" limited="true" range="{lo} {hi}" damping=".02" armature="1e-5" {sj}/>{ine(D, stl, 'upper', (S+off), sc)}{mesh('upper', S+off)}
      {'' if bi else f'<site name="sA" pos="{v(A-S)}"/>'}<site name="sL" pos="{v(L-S)}"/>
      <body name="fore" pos="{v(E-S)}"><joint name="el" frictionloss="{D.get('joint_friction', 0)}" solreffriction="0.002 1" solimpfriction="0.999 0.9999 0.001" axis="0 1 0" limited="true" range="-{D['flex_max']} 0" damping=".01" armature="1e-5" {sj}/>{ine(D, stl, 'forearm', (E+off), sc)}{mesh('forearm', E+off)}
       <site name="sB" pos="{v(tip-E)}"/>{bump(m((fx*.5+D['E'][0]*.5, 130), y*.5), m((fx, 66), y), .011, E)}
       <body name="foot" pos="{v(O-E)}">{fx_}{fz}{_inertial(D, stl, 'foot', (O+off+[0, 0, D.get('longer', 0)/1000]), sc*I.get('foot_mass', 1.))}{mesh('foot', O+off+[0, 0, D.get('longer', 0)/1000])}{sole}</body></body></body></body>'''
    B = D.get('buffer'); buf = f'<fixed name="buffer" stiffness="{B["k"]}" springlength="{math.radians(lo+B["deg"]):.4f} 9" damping="{B.get("c", .02)}"><joint joint="sh" coef="1"/></fixed>' if B else ''      # rubber block that catches the swinging leg before the hard stop, N m/rad
    Z = D.get('spring'); buf += f'<fixed name="spring" stiffness="{Z["k"]*q["sw"]}" springlength="{math.radians(Z["mid"]):.4f}" damping="{Z.get("c", .02)}"><joint joint="sh" coef="1"/></fixed>' if Z else ''      # rubber bushing with a middle: throws the leg forward from behind, almost no pull when the leg stands under the body. N m/rad
    sw_ = '' if Z else f'''<spatial name="swing" stiffness="{s['k']*1000*q['sw']}" springlength="0 {es:.5f}" damping="1" width=".002"><site site="sL"/><site site="sF"/></spatial>'''
    tend = f'''<tendon><spatial name="band" stiffness="{b['k']*1000*q['band']}" springlength="0 {eb:.5f}" damping="1" width=".002"><site site="sA"/><site site="sB"/></spatial>
     {sw_}{buf}</tendon>'''
    return asset, body, tend

Q0 = dict(mu=.7, vest=1., dE=0., band=1., sw=1., m=1., foot=1., short=0., slope=0., bump=0., bump_x=1.6, mass=1.)
def build(D=None, q=None, legs=('FL', 'HL', 'HR'), stl=None, dt=.001, show=False):
    q = {**Q0, **(q or {})}; stl = Path(stl or R/(D or {}).get('parts', 'out')/'stl'); asset, body, tend = prosthesis_xml(D, q, stl, show) if D else ('', '', '')
    trunk = M0*(1-2*M_FORE-2*M_HIND)*q['mass']; sl = math.radians(q['slope'])
    bump = f'<geom type="box" size=".012 1 {q["bump"]/2000}" pos="{q["bump_x"]} 0 {q["bump"]/2000}" contype="2" conaffinity="5" friction="{q["mu"]}"/>' if q['bump'] else ''
    x = f'''<mujoco><compiler angle="degree"/><option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="5" gravity="{-G*math.sin(sl):.5f} 0 {-G*math.cos(sl):.5f}"/>
    <visual><global offwidth="1280" offheight="720"/><headlight ambient=".45 .45 .45"/></visual>
    <asset>{asset}<texture type="skybox" builtin="gradient" rgb1=".93 .95 .97" rgb2=".80 .85 .90" width="64" height="64"/><texture name="t" type="2d" builtin="checker" rgb1=".82 .84 .86" rgb2=".72 .74 .77" width="200" height="200"/><material name="fl" texture="t" texrepeat="60 60"/></asset>
    <worldbody><light pos="0 0 3" dir="0 .2 -1"/><geom name="floor" type="plane" size="30 30 .1" contype="2" conaffinity="5" friction="{q['mu']}" material="fl"/>{bump}
    <body name="trunk" pos="{C0[0]} 0 {C0[2]}"><freejoint/>
     <geom name="chest" type="ellipsoid" size=".205 .077 .087" mass="{trunk*.655}" contype="1" conaffinity="6" friction=".5" solref="0.02 1" rgba=".6 .4 .25 .55"/>
     <geom type="ellipsoid" size=".13 .062 .07" pos="-.19 0 .02" mass="{trunk*.19}" contype="1" conaffinity="2" friction=".5" solref="0.02 1" rgba=".6 .4 .25 .7"/>
     <geom type="capsule" size=".035" fromto=".15 0 .05 .21 0 .12" mass="{trunk*.055}" contype="0" conaffinity="0" rgba=".7 .5 .3 .8"/>
     <geom type="ellipsoid" size=".08 .045 .045" pos=".26 0 .14" mass="{trunk*.10}" contype="0" conaffinity="0" rgba=".7 .5 .3 1"/>
     {''.join(leg_xml(n, q['mu']) for n in legs)}{body}</body></worldbody>{tend}</mujoco>'''
    return mujoco.MjModel.from_xml_string(x)

def rpy(M): return np.array([math.atan2(M[2, 1], M[2, 2]), math.asin(-np.clip(M[2, 0], -1, 1)), math.atan2(M[1, 0], M[0, 0])])
def cross(a, b): return np.array([a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]])
skew = lambda r: np.array([[0, -r[2], r[1]], [r[2], 0, -r[0]], [-r[1], r[0], 0]])

def fast_qp(H, g, on, fmax, mu, L, N, it=120, sig=1e-6):
    """min 1/2 zHz + gz with |fx|,|fy| <= mu fz, 0 <= fz <= fmax for paws on the ground, 0 for the others. Operator splitting, dense, tiny."""
    k = np.flatnonzero(on.ravel()); z = np.zeros(3*L*N)
    if not len(k): return z
    v = (3*k[:, None]+np.arange(3)).ravel(); H = H[np.ix_(v, v)]; g = g[v]; n = len(k); rho = .1*np.sqrt(np.mean(np.diag(H))*1e-4); ix = 3*np.arange(n)
    C = np.array([[1, 0, -mu], [-1, 0, -mu], [0, 1, -mu], [0, -1, -mu], [0, 0, 1.]]); K = H.copy(); CC = rho*C.T@C
    for i in ix: K[i:i+3, i:i+3] += CC
    K[np.diag_indices_from(K)] += sig; Ki = np.linalg.inv(K); s = np.zeros((n, 5)); y = np.zeros((n, 5)); lo = np.array([-1e9]*4+[0.]); up = np.array([0., 0, 0, 0, fmax])
    for j in range(it):
        x = Ki@(((rho*s-y)@C).ravel()-g); X = x.reshape(-1, 3)@C.T; Xr = 1.6*X+(-.6)*s; s0 = s; s = np.minimum(np.maximum(Xr+y/rho, lo), up); y = y+rho*(Xr-s)
        if j % 20 == 19 and np.abs(X-s).max() < .15 and rho*np.abs(s-s0).max() < 1e-3*max(1e-6, np.abs(g).max()): break
    if not np.isfinite(x).all(): return None
    f = x.reshape(-1, 3).copy(); f[:, 2] = np.clip(f[:, 2], 0, fmax); f[:, :2] = np.clip(f[:, :2], -mu*f[:, 2:], mu*f[:, 2:]); z[v] = f.ravel(); return z

class Brain:
    """Balance: plans paw forces for the next stride (convex predictive control), steps where needed. `learn`: it remembers the push
    the prosthesis gave at each phase of earlier strides, so a dog that got used to it can be compared with the very first steps."""
    GAIT = {4: dict(FL=.0, HR=.25, FR=.5, HL=.75), 3: dict(FL=.0, HL=.30, HR=.80)}
    def __init__(s, m, d, legs, period=.5, duty=None, phase=None, home=None, learn=.35, N=12, h=.04, fmax=2.4):
        s.m, s.d, s.legs, s.P, s.N, s.h = m, d, legs, period, N, h; s.duty = duty or dict(F=.62, H=.66); s.ph = phase or s.GAIT[len(legs)]
        s.tr = m.body('trunk').id; s.pr = 'mount' in [m.body(i).name for i in range(m.nbody)]; s.learn = learn
        s.mt = m.body('mount').id if s.pr else 0; s.vk = np.array([m.jnt_stiffness[m.joint(f'v{c}').id] for c in 'xyzrpw']) if s.pr else 0; s.dof = {n: [m.joint(f'{n}_{j}').dofadr[0] for j in ('ab', 'hip', 'kn')] for n in legs}; s.site = {n: m.site(f'{n}_foot').id for n in legs}; s.paw = {n: m.geom(f'{n}_paw').id for n in legs}
        s.vd = [m.joint(f'v{c}').dofadr[0] for c in 'xyzrpw'] if s.pr else []; s.vq = [m.joint(f'v{c}').qposadr[0] for c in 'xyzrpw'] if s.pr else []
        s.nb = 25; s.mem = np.zeros((s.nb, 6)); s.acc = np.zeros((s.nb, 6)); s.cnt = np.zeros(s.nb); s.cyc = 0
        # the dog itself, without prosthesis: mass, centre, inertia
        skip = set()
        for i in range(1, m.nbody):
            if m.body(i).name == 'mount' or m.body_parentid[i] in skip: skip.add(i)
        s.own = [i for i in range(1, m.nbody) if i not in skip]; s.own = np.array(s.own); s.mass = m.body_mass[s.own].sum(); s.w = m.body_mass[s.own]/s.mass; s.BW = s.mass*G; s.fmax = fmax*s.BW
        mujoco.mj_forward(m, d); s.com_off = d.xmat[s.tr].reshape(3, 3).T@(s.com()-d.xpos[s.tr]); I = np.zeros((3, 3)); c = s.com()
        for i in s.own:
            Rm = d.ximat[i].reshape(3, 3); r = d.xipos[i]-c; I += Rm@np.diag(m.body_inertia[i])@Rm.T+m.body_mass[i]*(r@r*np.eye(3)-np.outer(r, r))
        s.I = I; s.f = {n: np.zeros(3) for n in legs}; s.lift = {n: None for n in legs}; s.stance = {n: True for n in legs}; s.next = 0.; s.solver = None; s.stand = False
        s.ref = dict(v=0., yawrate=0., z=float(c[2]), roll=0., pitch=0., y=0., yaw=0.); s.home = {n: d.site_xpos[s.site[n]].copy()-c for n in legs}; s.t0 = 0.
        for n in legs: s.home[n] = np.array(HIP[n])-c0 if (c0 := C0+d.xmat[s.tr].reshape(3, 3)@s.com_off) is not None else 0
        for n, p in (home or {}).items(): s.home[n] = s.home[n]+np.array([p[0], p[1], 0])
        s.cmd = dict(s.ref); s.failed = 0; s.every = .02; s.sw = {}; s.lean = 0.; s.P0 = s.P; s.vy = 0.; s.hurry = -9.; s.reflex = True; s.z_up = float(c[2]); s.wr = .15
    def com(s): return s.w@s.d.xipos[s.own]
    def comv(s):
        c = s.d.cvel[s.own]; r = s.d.xipos[s.own]-s.d.subtree_com[s.m.body_rootid[s.own]]; w = c[:, :3]; a, b, e = w.T; x, y, z = r.T
        return s.w@(c[:, 3:]+np.stack([b*z-e*y, e*x-a*z, a*y-b*x], 1))
    def phase(s, n, t): return ((t-s.t0)/s.P+s.ph[n]) % 1.
    def planned(s, n, t): return not (0 <= t-s.sw.get(n, -9) < .2) if s.stand else s.phase(n, t) < s.duty[n[0]]
    def push(s):
        """force and moment (about the dog's centre) that the vest passes to the dog now, world axes"""
        d, m = s.d, s.m; w = s.vk*d.qpos[s.vq]+m.dof_damping[s.vd]*d.qvel[s.vd]
        M = d.xmat[s.tr].reshape(3, 3); F = M@w[:3]; p = d.xpos[s.mt]; return np.concatenate([F, M@w[3:]+cross(p-s.com(), F)])
    def plan(s, t):
        m, d = s.m, s.d; N, h = s.N, s.h; c, v = s.com(), s.comv(); M = d.xmat[s.tr].reshape(3, 3); e = rpy(M); w = M@d.qvel[3:6]; r = s.cmd
        cy, sy = math.cos(e[2]), math.sin(e[2]); Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.]]); Ii = np.linalg.inv(Rz@s.I@Rz.T)
        A = np.eye(12); A[:3, 6:9] = h*Rz.T; A[3:6, 9:12] = h*np.eye(3); x0 = np.r_[e, c, w, v]; L = len(s.legs); nu = 3*L
        foot = {n: d.site_xpos[s.site[n]].copy() for n in s.legs}; vd = np.array([r['v']*cy, r['v']*sy, 0])
        ref = np.zeros((N, 12)); B = np.zeros((N, 12, nu)); dd = np.zeros((N, 12)); on = np.zeros((N, L), bool)
        mid = np.mean([foot[n]-Rz@s.home[n] for n in s.legs], 0)+Rz@[0, r['y']+s.lean, 0]      # where the body belongs above the paws
        for k in range(N):
            tk = t+(k+.5)*h; yaw = r['yaw']+r['yawrate']*k*h; ref[k] = np.r_[r['roll'], r['pitch'], yaw, c[0]+vd[0]*(k+1)*h, (r['y'] if abs(r['yawrate']) < 1e-6 else c[1]+vd[1]*(k+1)*h), r['z'], 0, 0, r['yawrate'], vd]
            if s.stand: ref[k, 3:5] = mid[:2]
            ck = c+vd*(k+.5)*h
            for i, n in enumerate(s.legs):
                on[k, i] = s.planned(n, tk); fut = s.phase(n, tk) < s.phase(n, t)-1e-9 or tk-t > s.P or not s.planned(n, t)
                p = ck+Rz@(s.home[n]*[1, 1, 0])+vd*(.5*s.duty[n[0]]-s.phase(n, tk))*s.P*1. if fut and not s.stand else foot[n]
                rr = p-ck; rr[2] = -c[2]+.01; B[k, 6:9, 3*i:3*i+3] = h*Ii@skew(rr); B[k, 9:12, 3*i:3*i+3] = h*np.eye(3)/s.mass
            D = s.mem[int(((tk-s.t0)/s.P % 1)*s.nb)] if s.learn else np.zeros(6)
            g = m.opt.gravity; dd[k, 9:12] = h*(g+D[:3]/s.mass); dd[k, 6:9] = h*Ii@D[3:]
        Phi = np.zeros((12*N, nu*N)); x = x0; free = np.zeros((N, 12)); prev = np.zeros((12, nu*N))
        for k in range(N):
            prev = A@prev; prev[:, k*nu:(k+1)*nu] += B[k]; x = A@x+dd[k]; Phi[12*k:12*k+12] = prev; free[k] = x
        sk = 12 if s.stand else 1; W = np.tile([25, 25, 12, .5*sk, 6*sk, 90, s.wr, s.wr, .2, 1.5, .6, .6], N); H = Phi.T@(W[:, None]*Phi); H += np.diag(np.tile([3e-5, 3e-5, 1e-5]*L, N)*(9.81*13/s.BW)**2); gq = Phi.T@(W*(free-ref).ravel())
        mu = .55*s.grip if hasattr(s, 'grip') else .35
        z = fast_qp(H, gq, on, s.fmax, mu, L, N)
        if z is None: s.failed += 1; return
        for i, n in enumerate(s.legs): s.f[n] = z[3*i:3*i+3]
    def step(s, t, every=1):
        m, d = s.m, s.d; DT = m.opt.timestep*every
        if s.pr and s.stand and s.learn: w = s.push(); s.mem += min(1, DT/.15)*(w*min(1, .28*s.BW/max(abs(w[2]), 1e-6))-s.mem)      # standing: a steady push is felt at once; it counts on the prosthesis for no more than a real front leg carries
        elif s.pr and s.learn:                                           # habit: average push of the prosthesis over the stride
            cyc = int((t-s.t0)/s.P); b = int(((t-s.t0)/s.P % 1)*s.nb); w = s.push(); s.acc[b] += w*min(1, .65*s.BW/max(abs(w[2]), 1e-6)); s.cnt[b] += 1
            if cyc != s.cyc: g = s.cnt > 0; s.mem[g] += s.learn*(s.acc[g]/s.cnt[g][:, None]-s.mem[g]); s.acc[:] = 0; s.cnt[:] = 0; s.cyc = cyc
        if not s.stand and t > .8 and s.reflex:                          # pushed aside: quick short steps until the sideways slide stops, then back to its own rhythm
            e = rpy(d.xmat[s.tr].reshape(3, 3))[2]; v = s.comv(); s.vy += (float(-math.sin(e)*v[0]+math.cos(e)*v[1])-s.vy)*DT/.03
            if abs(s.vy) > .26 and abs(s.cmd['yawrate']) < .1: s.hurry = t
            P = min(s.P0, .34) if t-s.hurry < .7 else s.P0
            if P != s.P: x = (t-s.t0)/s.P; s.P += float(np.clip(P-s.P, -DT*1.5, DT*.3)); s.t0 = t-x*s.P      # the stride goes on from the same point, only faster or slower
        for k in ('v', 'yawrate', 'z', 'roll', 'pitch'): lim = dict(v=1.2, yawrate=2., z=.25, roll=.5, pitch=.5)[k]*.02; s.cmd[k] += np.clip(s.ref[k]-s.cmd[k], -lim*DT/.02, lim*DT/.02)
        s.cmd['yaw'] += s.cmd['yawrate']*DT; s.cmd['y'] = s.ref['y']
        if s.stand and s.com()[2] > .8*s.z_up and all(t-x > .4 for x in s.sw.values()):             # standing or lying: a paw left far from its place is moved back under the body, one at a time
            c = s.com(); e = rpy(d.xmat[s.tr].reshape(3, 3))[2]; Rz = np.array([[math.cos(e), -math.sin(e)], [math.sin(e), math.cos(e)]]); far = {n: float(np.linalg.norm(d.site_xpos[s.site[n]][:2]-c[:2]-Rz@s.home[n][:2])) for n in s.legs}; n = max(far, key=far.get)
            if far[n] > .09: s.sw[n] = t; s.lift[n] = None; s.next = t
        if s.stand and s.pr and t > .3:             # standing dog shifts until both hind legs press equally, whatever the prosthesis carries; lying down it comes back to its middle
            a, b = float(s.f['HL'][2]), float(s.f['HR'][2]); up = s.com()[2] > .92*s.z_up and s.cmd['z'] > .92*s.z_up; s.lean = float(np.clip(s.lean-.1*DT*(a-b)/(a+b+.02*s.BW), -.05, .05)) if up else s.lean*(1-DT/.4)
        if t >= s.next: s.plan(t); s.next = t+s.every
        touch = {n: False for n in s.legs}
        for i in range(d.ncon):
            for n in s.legs:
                if s.paw[n] in (d.contact[i].geom1, d.contact[i].geom2): touch[n] = True
        c, v = s.com(), s.comv(); e = rpy(d.xmat[s.tr].reshape(3, 3)); cy, sy = math.cos(e[2]), math.sin(e[2]); Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.]]); vd = np.array([s.cmd['v']*cy, s.cmd['v']*sy, 0]); J = np.zeros((3, m.nv)); d.qfrc_applied[:] = 0
        for n in s.legs:
            mujoco.mj_jacSite(m, d, J, None, s.site[n]); dof = s.dof[n]; Jl = J[:, dof]; p = d.site_xpos[s.site[n]]; pv = J@d.qvel; tau = d.qfrc_bias[dof].copy()
            if s.planned(n, t):
                s.lift[n] = None
                if touch[n]: tau -= Jl.T@s.f[n]
                elif s.stand: q = c+Rz@(s.home[n]*[1, 1, 0]); q[2] = max(.010, c[2]-s.ref['z']-.02); tau += Jl.T@(500*(q-p)+18*(v-pv))      # paw in the air: hold it ready under the body
                else: tau += Jl.T@np.array([8*(v[0]-pv[0]), 8*(v[1]-pv[1]), -.12*s.BW-10*pv[2]])
            else:
                D = s.duty[n[0]]; u, T = ((t-s.sw[n])/.2, .2) if s.stand else ((s.phase(n, t)-D)/(1-D), (1-D)*s.P)
                if s.lift[n] is None: s.lift[n] = p.copy()
                a = s.lift[n]; tl = (1-u)*T; hip = c+v*tl*[1, 1, 0]+Rz@(s.home[n]*[1, 1, 0]); b = hip+(vd*D*s.P/2 if not s.stand else 0)+.14*(v-vd)*[1, 1, 0]; b[2] = .010+s.ground(b[0])
                q = min(u/.92, 1); f = q*q*q*(10-15*q+6*q*q); df = 30*q*q*(1-q)**2/(.92*T); hgt = s.cmd.get('lift', .035); pd = a+(b-a)*f; pd[2] += hgt*16*q*q*(1-q)**2; vv = (b-a)*df; vv[2] += hgt*32*q*(1-q)*(1-2*q)/(.92*T)
                g = 1-.75*max(0, (u-.75)/.25); tau += Jl.T@(g*np.array([700, 700, 900])*(pd-p)+np.array([22, 22, 24])*(vv-pv))     # paw goes soft before it lands
            hip, kn = d.qpos[m.jnt_qposadr[m.dof_jntid[dof[1]]]], d.qpos[m.jnt_qposadr[m.dof_jntid[dof[2]]]]
            sg = 1 if n[0] == 'F' else -1; lim = .12; tau[2] += 40*max(lim-kn*sg*-1, 0)*(-sg)                       # never locks straight or bends the wrong way
            d.qfrc_applied[dof] = np.clip(tau, -28, 28)
    def ground(s, x): return s.bump if getattr(s, 'bump', 0) and abs(x-getattr(s, 'bump_x', 1.6)) < .035 else 0.

def stand_pose(m, d, legs, home=None):
    """bend the real legs so that the paws are on the floor under the hips, or where this dog likes to put them (home: x, y shift per leg)"""
    for n in legs:
        dx, dy = (home or {}).get(n, (0, 0)); a, b = LINK[n[0]]; h = HIP[n][2]-.014; b = b-.014; hy = math.hypot(h, dy); r = math.hypot(hy, dx); k = math.acos(np.clip((r*r-a*a-b*b)/(2*a*b), -1, 1)); sg = -1 if n[0] == 'F' else 1; th = math.atan2(b*math.sin(k), a+b*math.cos(k))
        d.qpos[m.joint(f'{n}_ab').qposadr[0]] = math.atan2(dy, h); d.qpos[m.joint(f'{n}_kn').qposadr[0]] = sg*k; d.qpos[m.joint(f'{n}_hip').qposadr[0]] = -sg*th-math.atan2(dx, hy)
    mujoco.mj_forward(m, d)
