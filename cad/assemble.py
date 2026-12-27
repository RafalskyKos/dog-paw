"""Can the leg be put together at all? Every part is pulled out of its place in a straight line, against everything that is already there when it goes in.
usage: DESIGN=v0.23 assemble.py [-w 10]     a part passes if at least one direction is free. Positive control: a round bar in a slot must be reported as stuck."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, manifold3d
from leg import *
DIRS = {'outwards': (0, -1, 0), 'to the chest': (0, 1, 0), 'down': (0, 0, -1), 'up': (0, 0, 1), 'forward': (1, 0, 0), 'back': (-1, 0, 0), 'down-forward': (.707, 0, -.707), 'down-back': (-.707, 0, -.707)}
_c = {}
def part(n):
    if not _c:
        _c.update(hardware()); _c.update(mount=mount(), upper=upper(), forearm=forearm(), foot=foot(), spacer=spacer(), shell=vest_shell(), body=torso(-P['vest']['shell']-P['vest']['pad']))
        for g, s in (('in', 1), ('out', -1)):
            _c['bearing_sh_'+g] = cyl(S, 9.5, *sorted((s*11.5, s*16.5))).cut(cyl(S, 5, -30, 30)); _c['bearing_el_'+g] = cyl(E, 8, *sorted((s*4.5, s*9.5))).cut(cyl(E, 4, -30, 30))
        _c['control bar'] = cyl(S, 5, 9.6, 21.5).union(key(5, 3, -9.6, 9.6)).union(cyl(S, 5, -21.5, -9.6)); _c['control plate'] = box(S[0]-20, S[0]+20, -9.5, 9.5, S[1]-20, S[1]+20).cut(key(5.05, 3.05, -9.6, 9.6))
        _c['shoulder_bearings'] = _c['bearing_sh_in'].union(_c['bearing_sh_out'])
        for i, (x, a) in enumerate(SCREWS): _c[f'driver_{i}'] = radial(x, a, 4.5, 260).cut(torso(4.2))      # M4 head and the screwdriver behind it
    return _c[n]
NEW = P.get('axle_screws')
LEG = ['upper', 'forearm', 'elbow_axle', 'lever_pin', 'bearing_sh_in', 'bearing_sh_out', 'bearing_el_in', 'bearing_el_out', 'link_in', 'link_out']+(['sleeve_a_in', 'sleeve_a_out', 'sleeve_b_in', 'sleeve_b_out', 'elbow_screw_in', 'elbow_screw_out'] if NEW else [])
# what moves (a group moves as one), what is already in place
STEPS = [(['control bar'], ['control plate']), (['bearing_el_in'], ['forearm']), (['bearing_el_out'], ['forearm']), (['bearing_sh_in'], ['upper']), (['bearing_sh_out'], ['upper']), (['lever_pin'], ['forearm']), (['link_in'], ['upper']), (['link_out'], ['upper']),
 (['forearm', 'lever_pin', 'bearing_el_in', 'bearing_el_out'], ['upper']), (['elbow_axle'], ['forearm', 'upper', 'bearing_el_in', 'bearing_el_out', 'lever_pin']), (['band_pin_in'], ['crank_in']), (['band_pin_out'], ['crank_out']), (['front_pin'], ['mount']),
 (LEG, ['mount', 'front_pin']), (['stop_pin'], ['mount', *LEG]), (['crank_in', 'band_pin_in'], ['mount', 'stop_pin', *LEG]), (['shoulder_axle'], ['mount', 'crank_in', 'stop_pin', *LEG]), (['crank_out', 'band_pin_out'], ['mount', 'shoulder_axle', 'stop_pin', *LEG]),
 *([(['sleeve_a_in'], ['upper']), (['sleeve_a_out'], ['upper']), (['axle_screw_in'], ['mount', 'crank_in', 'shoulder_axle', *LEG]), (['axle_screw_out'], ['mount', 'crank_out', 'shoulder_axle', *LEG])] if NEW else []),
 (['foot'], ['forearm', 'spacer']), (['foot_bolt'], ['foot', 'forearm', 'spacer']), (['mount', 'front_pin', 'crank_in', 'crank_out', 'shoulder_axle', *LEG, *(['axle_screw_in', 'axle_screw_out'] if NEW else [])], ['shell'])]
def try_(a):
    """volume of the worst overlap on the way out, and how far it got"""
    k, d = a; mv, there = STEPS[k]; v = DIRS[d]
    far = 60 if len(mv) < 9 else 80; ks = [.5, 1, 2, 3, 4.5]+list(np_range(6, far, 3))
    base = sum(over(m, t, (0, 0, 0)) for m in mv for t in there)
    for s in ks:
        o = sum(over(m, t, [s*q for q in v]) for m in mv for t in there)
        if o > max(1., base+.5): return k, d, s, round(o, 1), round(base, 1)
    return k, d, None, 0, round(base, 1)
def np_range(a, b, s):
    while a <= b: yield a; a += s
_m = {}
def solid_mesh(n, so):
    """tiny edges sometimes leave a hole in the triangles: then points closer than a few hundredths are joined, or the net is made anew a bit finer or coarser. The volume must stay the same to 1 %"""
    why = []
    for a, b in ((.02, .1), (.03, .15), (.012, .07), (.05, .2)):
        c = so.copy(); V, T = c.tessellate(a, b); V = np.array([p.toTuple() for p in V]); T = np.array(T)
        for w in (1e-4, 1e-3, 5e-3, 2e-2):
            _, first, inv = np.unique(np.round(V/w).astype(np.int64), axis=0, return_index=True, return_inverse=True); t = inv.reshape(-1)[T]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
            try: q = manifold3d.Manifold(manifold3d.Mesh(V[first].astype(np.float32), t.astype(np.uint32)))
            except Exception as e: why.append(str(e)); continue
            if q.status() == manifold3d.Error.NoError and abs(q.volume()/so.Volume()-1) < .01: return q
            why.append(f'{q.status()} {q.volume():.0f} of {so.Volume():.0f}')
    sys.exit(f'no closed net for {n}: {sorted(set(why))}')
def mesh(n):
    """triangles instead of exact solids: hundreds of times faster, .02 mm coarse"""
    if n not in _m:
        M = None
        for so in part(n).solids().vals():
            q = solid_mesh(n, so)
            M = q if M is None else M+q
        _m[n] = M
    return _m[n]
def over(m, t, v): return (mesh(m).translate([float(q) for q in v])^mesh(t)).volume()
if __name__ == '__main__':
    [mesh(n) for a, b in STEPS for n in a+b]; w = int(sys.argv[sys.argv.index('-w')+1]) if '-w' in sys.argv else 10; J = [(k, d) for k in range(len(STEPS)) for d in DIRS]; res = {}; print('parts ready', flush=True)
    with ProcessPoolExecutor(w, mp_context=__import__('multiprocessing').get_context('fork')) as ex:
        for k, d, s, o, b in ex.map(try_, J): res.setdefault(k, []).append((d, s, o, b))
    bad = []
    for k, r in res.items():
        n = ' + '.join(STEPS[k][0][:3])+(f' and {len(STEPS[k][0])-3} more' if len(STEPS[k][0]) > 3 else ''); free = [d for d, s, *_ in r if s is None]; print(f'{n:48}', 'free: '+', '.join(free) if free else 'STUCK '+str({d: f'{s} mm, {o} mm3' for d, s, o, _ in r}), f'| overlap in place {r[0][3]}', flush=True)
        if bool(free) == n.startswith('control') or (r[0][3] > 1 and 'shell' not in STEPS[k][1]): bad.append(n)
    ext = lambda n, t: mesh(n).translate([-S[0], 0., -S[1]]).rotate([0., float(t), 0.]).translate([S[0], 0., S[1]])
    for i in range(len(SCREWS)):                                              # vest screws are turned from outside with the leg already on
        o = {t: round(sum((ext(n, t)^mesh(f'driver_{i}')).volume() for n in LEG)+sum((mesh(n)^mesh(f'driver_{i}')).volume() for n in ('mount', 'crank_in', 'crank_out', 'shoulder_axle')), 1) for t in (P['stop'][0], 0, P['stop'][1])}
        print(f'screwdriver to vest screw {i} {SCREWS[i]}', o); min(o.values()) > 1 and bad.append(f'screw {i}')
    print('FAIL' if bad else 'OK', bad); sys.exit(bool(bad))
