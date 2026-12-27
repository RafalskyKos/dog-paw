"""BENCHMARK v8. Fixed on 2026-12-27.
v8 against v7: same scenes, limits, weights and learning, but the prosthesis weighs what it really weighs (767 g for v0.21 instead of 517: metal, bearings, screws, straps, cradle and vest as drawn). Dogs learn anew; only the dog without a prosthesis may be taken from v7 (-walks 7).
v7 against v6: same limits, weights and learning (walks learned for v6 may be used again: -walks 6). (1) Planks and shoves come at moments spread evenly over the stride, 10 planks and 12 shoves per dog; in v6 every walk met them always in the same way, which was luck. Each kind of trouble keeps its old weight in the group "stable". (2) "Rest" is the 90th percentile of the runs in which the dog did lie down; in v6 one early fall set it to 9, though the fall is already counted.
v6 against v5: same scenes, limits and weights. (1) A prosthesis that brakes costs the sound legs energy (adapt.braking), in learning and in the group "energy"; v5 let a dragged foot go free. (2) Dogs learn by adapt.learn_wide: v5 dogs had too little practice and luck chose the walk. (3) Five dogs instead of three. Scores of v5 and v6 must not be compared.
v5 against v4: same scenes, limits and weights; the learning dog always practises both families of walks (front leg and prosthesis taking turns, or landing together), because v4 left that to luck and it moved the score by up to 4 points. Larger library of starting walks.
v4 against v3: muscle energy, realistic stride, longer learning.
v3 against v2: (1) the simulated dog now steps to stay balanced when standing and keeps its body over its paws; (2) new group "natural": the prosthesis must not carry more than a real front leg does. v2 did not notice that a leg took 1.15 body weights at every step while the sound leg hung idle; the learning dog now also avoids that.
v2: The same tests and the same scoring for every design, three dogs that learned to walk on their own.
v1 judged one dog: its score moved by 4 points either way depending on the walk that dog happened to learn. Scenes, limits and weights are those of v1.
Never edit scenes, limits or weights to make a design look better: a change means a new version (bench v3) and all designs run again.
usage: bench.py none|v0.X ... [-w workers] [-seed N] [-walks 6] [-smoke]   -smoke: hardly any practice, only to see that it runs; writes to out/"""
import json, math, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R/'sim3d'), str(R/'cad')]
from run import *; import adapt as ad
VERSION = 8; DOGS = 5
def turn(w):
    def f(t, b, d): b.ref['yawrate'] = w if t > 2 else 0
    return f
def shove(F, t0=2.6):
    def f(t, b, d): d.xfrc_applied[b.tr][1] = F if t0 < t < t0+.12 else 0
    return f
def bump(h, at=1.6):
    def f(t, b, d):
        b.bump = h; b.bump_x = at; x = b.com()[0]-at+1.6; b.ref['lift'] = b.cmd['lift'] = .055 if 1. < x < 2.15 else .035
    return f
def stand(sink):
    def f(t, b, d): b.stand = True; b.ref['v'] = 0; b.ref['y'] = .009; b.ref['z'] = b.z0-sink      # weight over the middle of the three paws
    return f
def lie(rate=1.3):
    def f(t, b, d):
        b.stand = True; b.ref['v'] = 0; b.ref['y'] = .009; low = b.z0-.188
        a = min(max((t-.8)/rate, 0), 1); u = min(max((t-.8-rate-.9)/1., 0), 1); k = a*a*(3-2*a)-u*u*(3-2*u); b.ref['z'] = b.cmd['z'] = b.z0-(b.z0-low)*k; b.fmax = b.BW*(2.4 if k < .97 else max(.33, 2.4-70*(k-.97)))      # once down, the dog relaxes and rests on its chest, folded legs only keep it from rolling
    return f
def hop(h):
    def f(t, b, d):
        b.stand = True; b.ref['v'] = 0
        if t == 0: d.qpos[2] += h
    return f
def scenes(n0=0):
    """name, kind, disturbances, run options"""
    B = lambda i: (lambda g: dict(mu=float(g.uniform(.45, .9)), vest=float(np.exp(g.uniform(-.5, .5))), band=float(g.uniform(.85, 1.15)), sw=float(g.uniform(.85, 1.15)), foot=float(np.exp(g.uniform(-.35, .35))), dE=float(g.uniform(-1.5, 1.5)), short=float(g.uniform(-3, 3)), mass=float(g.uniform(.92, 1.08))))(np.random.default_rng(7000+n0+i))
    S = [(f'walk{i}', 'walk', B(i), dict(v=.45+.05*(i % 7))) for i in range(14)]+[(f'fast{i}', 'fast', B(20+i), dict(v=.9, speed=.85)) for i in range(4)]
    S += [(f'first{i}', 'first', B(30+i), dict(v=.5, novice=True)) for i in range(6)]
    S += [(f'turn{s}{i}', 'turn', B(40+i), dict(v=.45, script=('turn', s*.6))) for i in range(3) for s in (-1, 1)]
    S += [(f'slope{s}{i}', 'slope', {**B(50+i), 'slope': s*7., 'mu': .7}, dict(v=.5)) for i in range(2) for s in (-1, 1)]
    S += [(f'bump{i}', 'bump', {**B(130+i), 'bump': 20., 'mu': .7}, dict(v=.55, script=('bump', .02), T=6.5, phase=(i+.5)/10)) for i in range(10)]
    S += [(f'slip{i}', 'slip', {**B(70+i), 'mu': .35}, dict(v=.45)) for i in range(4)]
    S += [(f'shove{s}{i}', 'shove', {**B(80+i), 'mu': .7}, dict(v=.5, script=('shove', s*45.), phase=(i+.5)/6)) for i in range(6) for s in (-1, 1)]
    S += [(f'stand{i}', 'stand', B(90+i), dict(script=('stand', .012), T=3.)) for i in range(4)]
    S += [(f'lie{i}', 'lie', B(100+i), dict(script=('lie', 1.0+.2*(i % 4)), T=5.2, low=True)) for i in range(12)]
    S += [(f'hop{i}', 'hop', B(120+i), dict(script=('hop', .06), T=1.5)) for i in range(4)]
    return S
def scene(a):
    D, x, xn, (name, kind, q, o) = a; o = dict(o); sc = o.pop('script', None); sp = o.pop('speed', 1.); T = o.pop('T', 5.5); low = o.pop('low', False); nov = o.pop('novice', False); u = o.pop('phase', None); v = o.get('v', 0.)
    x = np.array(xn if nov else x)
    if u is not None and len(sc) == 2:      # the moment of the stride; plank.py and shove.py give their own
        if kind == 'bump': at = 1.6+(u-.5)*x[0]*v; q = {**q, 'bump_x': at}; sc = (*sc, at)
        else: sc = (*sc, 2.6+u*x[0])
    if kind in ('stand', 'lie', 'hop'): x[11:] = 0      # stands level, no walking habits
    g = ad.args(x); g['period'] *= sp; g['home'] = dict(FL=(0, -.04), HL=(.02, 0), HR=(.02, 0)) if kind in ('stand', 'lie', 'hop') else g['home'];      # any three-legged dog stands with the front paw under its middle
    f = globals()[sc[0]](*sc[1:]) if sc else None; box = {}
    def s(t, b, d):
        if t == 0: b.z0 = b.com()[2]+x[11]; b.mu0 = 1
        if f: f(t, b, d)
    r = rollout(D, q, T=T, v=v, script=s, ref=dict(roll=float(x[12]), **({'low': 1} if low else {})), dz=float(x[11]), learn=0. if nov else .35, **g); t0 = dict(stand=1.5, lie=.3, hop=.0).get(kind, 2.4); m = metrics(r, t0); m.update(kind=kind, name=name, v_ref=v); 'FL' in m and m.update(energy=float(ad.energy(m, g['period'])+ad.braking(m)/.6)); L = r['log']; F = smooth(L[:, 1:42])
    if kind in ('turn', 'shove', 'bump'): m['drift'] = 0.
    if D and len(L) > 50:
        s = L[:, 0] >= t0; f_ = F[s]; ton = f_[:, 35:41]; pk = int(np.argmax(np.abs(f_[:, 29:32]).sum(1))) if len(f_) else 0
        if len(f_): m['w_fore'] = f_[pk, 29:35].tolist(); m['w_ton'] = f_[pk, 35:41].tolist(); m['w_vest'] = f_[pk, 18:24].tolist(); on = f_[:, 6] > .05; m['w_vest_mean'] = f_[on, 18:24].mean(0).tolist() if on.any() else [0.]*6
        m['fold_walk'] = float(np.percentile(-L[s][:, 26][f_[:, 6] > .15], 95)) if (f_[:, 6] > .15).any() else 0.
    if kind == 'lie': t = L[:, 0]; z = o.get('rate', 1.); rest = (t > .8+sc[1]+.5) & (t < .8+sc[1]+.88); down = t < .8+sc[1]+.88; m.update(lie_peak=float(F[down, 6].max()), rest=float(F[rest, 6].mean()) if rest.any() else 9., chest=float(F[rest, 7].mean()) if rest.any() else 0., up_ok=bool(r['fell'] is None and L[-1, 15] > r['brain'].z0-.03 and (D is None or L[-1, 26] > -20)))
    return {k: v for k, v in m.items() if k != 'log'}
def clip(x, bad, good): return float(np.clip((x-bad)/(good-bad), 0, 1)*100)
def score(M, D, base, strength=None, mass=None):
    """0-100 in each group: 0 = no better than walking on three legs (or unacceptable), 100 = as good as a sound dog (or fully safe)"""
    K = lambda *k: [m for m in M if m['kind'] in k]; ok = lambda m: m.get('fell') is None and 'FL' in m; mean = lambda f, L, bad: float(np.mean([f(m) if ok(m) else bad for m in L])); s = {}; raw = {}
    W = K('walk', 'fast', 'slope'); b = base; raw['front_peak'] = mean(lambda m: m['FL']['peak'], W, 2.); raw['front_mean'] = mean(lambda m: m['FL']['mean'], W, 1.); raw['hind_peak'] = mean(lambda m: max(m['HL']['peak'], m['HR']['peak']), W, 2.); raw['share'] = mean(lambda m: m['pros']['mean'], W, 0.)
    s['relief'] = .5*clip(raw['front_peak'], b['front_peak'], .55)+.35*clip(raw['front_mean'], b['front_mean'], .30)+.15*clip(raw['hind_peak'], b['hind_peak']*1.3, .45)
    raw['energy'] = mean(lambda m: m['energy'], K('walk'), 3.); s['energy'] = clip(raw['energy'], b['energy'], 1.)      # 0: as tiring as three legs, 100: as a sound dog
    raw.update(roll=mean(lambda m: m['roll'], W, 30), pitch=mean(lambda m: m['pitch'], W, 30), bob=mean(lambda m: m['bob'], W, 100), drift=mean(lambda m: m['drift'], K('walk', 'fast'), 300)); s['smooth'] = .3*clip(raw['roll'], 14, 2)+.25*clip(raw['pitch'], 14, 2)+.25*clip(raw['bob'], 70, 10)+.2*clip(raw['drift'], 200, 20)
    A = [m for m in M if m['kind'] not in ('hop',)]; falls = [m['name'] for m in A if not ok(m)]; raw['falls'] = len(falls); raw['falls_list'] = falls; H = K('turn', 'bump', 'slip', 'shove', 'first'); raw['stays_up'] = {k: round(float(np.mean([ok(m) for m in K(k)])), 3) for k in ('turn', 'bump', 'slip', 'shove', 'first')}; s['stable'] = 100*float(np.average(list(raw['stays_up'].values()), weights=(6, 5, 4, 6, 6)))*(.7+.3*clip(mean(lambda m: m['roll'], H, 40), 30, 5)/100)
    if D or any(m['pros']['peak'] > .02 for m in W if ok(m)): raw['pros_peak'] = mean(lambda m: m['pros']['peak'], W, 1.4); raw['pros_mean'] = mean(lambda m: m['pros']['mean'], W, .5); s['natural'] = .7*clip(raw['pros_peak'], 1.2, .6)+.3*clip(raw['pros_mean'], .45, .30)      # a real front leg walks with a peak of about .6 and a mean of .30
    s['first_steps'] = float(np.mean([clip(ad.effort(m), 6., 2.2) if ok(m) else 0. for m in K('first')]))
    raw['stand_share'] = mean(lambda m: m['pros']['mean'], K('stand'), 0.); s['stand'] = clip(raw['stand_share'], 0, .28)
    if D:
        l = K('lie'); raw['lie_peak'] = [round(float(x), 2) for x in np.percentile([m['lie_peak'] for m in l], (50, 100))]; z = [m['rest'] for m in l if m['rest'] < 9]; raw['rest'] = float(np.percentile(z, 90)) if z else 9.; s['lie_down'] = .5*clip(np.mean([m['lie_peak'] for m in l]), 1.5, .5)+.2*clip(raw['lie_peak'][1], 2., .8)+.3*clip(raw['rest'], .25, .06); s['lie_down'] *= float(np.mean([m['up_ok'] for m in l]))
        from pressure import solve as press; o = np.array(D['body']['c']); P = []
        for m in K('walk', 'fast', 'turn'):
            if 'w_vest' not in m: continue
            wm, wp = np.array(m['w_vest_mean']), np.array(m['w_vest']); P.append([press(D, D['vest'], w[:3], o, moment=w[3:]*1000)[i] for w, i in ((wm, 0), (wm, 1), (wp, 0))])
        p = np.mean(P, 0); raw['skin_kPa'] = dict(stance_max=round(float(p[0]), 1), stance_mean=round(float(p[1]), 1), peak=round(float(p[2]), 1)); s['skin'] = .5*clip(p[0], 25, 5)+.3*clip(p[1], 8, 2)+.2*clip(p[2], 60, 12)
        raw['fold_walk'] = mean(lambda m: m['fold_walk'], K('walk', 'fast'), 60.); s['firm_leg'] = clip(raw['fold_walk'], 45, 5)
        if strength: raw['strength'] = strength; s['strong'] = .5*clip(min(v['once'] for v in strength.values()), 1, 3)+.5*clip(min(v['million'] for v in strength.values()), .5, 1.5)
        if mass: raw['mass_g'] = mass; s['light'] = clip(mass, 700, 250)
    W_ = dict(relief=16, energy=8, natural=8, smooth=8, stable=16, first_steps=6, stand=6, lie_down=10, skin=10, firm_leg=4, strong=6, light=2); s = {k: round(v, 1) for k, v in s.items()}; return dict(total=round(sum(W_[k]*s.get(k, 0) for k in W_)/100, 1), groups=s, raw={k: (round(v, 3) if isinstance(v, float) else v) for k, v in raw.items()})
def base_raw(M):
    W = [m for m in M if m['kind'] in ('walk', 'fast', 'slope') and 'FL' in m]; return dict(front_peak=float(np.mean([m['FL']['peak'] for m in W])), front_mean=float(np.mean([m['FL']['mean'] for m in W])), hind_peak=float(np.mean([max(m['HL']['peak'], m['HR']['peak']) for m in W])), energy=float(np.mean([m['energy'] for m in W if m['kind'] == 'walk'])))
def worst_loads(M, bw):
    """largest single load (any scene) and the load of an ordinary step, for the finite-element check"""
    pick = lambda L, k: max((m[k] for m in L if k in m), key=lambda w: abs(np.array(w[3:])).sum()+50*0, default=None); every = [m for m in M if m['kind'] != 'x']; day = [m for m in M if m['kind'] == 'walk']; return {k: dict(once=pick(every, k), million=np.median([m[k] for m in day if k in m], 0).tolist()) for k in ('w_fore', 'w_ton', 'w_vest')}
def strength(D, L):
    import fe3d; from concurrent.futures import ThreadPoolExecutor; mats = json.loads((R/'materials.json').read_text()); mt = D.get('material', {}); out = {}
    jobs = [('forearm', 'w_fore'), ('upper', 'w_fore'), ('mount', 'w_ton')]
    for part, key in jobs:
        mat = mats[mt.get(part, 'PETG-HF')]; ld = [(w[:3], np.array(w[3:])*1000) for w in (L[key]['once'], L[key]['million'])]; o, _ = fe3d.solve(part, D, ld, mat, 4.); out[part] = dict(once=round(fe3d.safety(o[0], mat), 2), million=round(fe3d.safety(o[1], mat, True), 2), MPa=round(o[0]['along'], 1), at=o[0]['at'], bends_mm=round(max(o[0]['moves_mm']), 1))
    return out
if __name__ == '__main__':
    a = sys.argv[1:]; w = int(a[a.index('-w')+1]) if '-w' in a else 8; G1, G2, DOGS = (1, 1, 1) if '-smoke' in a else (8, 16, DOGS); names = [x for x in a if x == 'none' or x.startswith('v')]; seed = int(a[a.index('-seed')+1]) if '-seed' in a else 0; A = R/f'bench/results_v{VERSION}'; F = R/f'bench/results_v{VERSION}{"_s%d" % seed if seed else ""}'; F = R/'out/bench_smoke' if '-smoke' in a else F; A = F if '-smoke' in a else A; F.mkdir(exist_ok=True); names or sys.exit(__doc__)
    with ProcessPoolExecutor(w) as ex:
        for n in names:
            t = time.time(); D = None if n == 'none' else design(n); bs = json.loads((A/'none.json').read_text()) if n != 'none' else None; D and vest_stiffness(D)
            old = json.loads((R/f'bench/results_v{a[a.index("-walks")+1]}{"_s%d" % seed if seed else ""}/{n}.json').read_text()) if '-walks' in a else None      # the same dogs, no new learning
            G = list(zip(old['gaits'], old['effort'])) if old else ad.learn_wide([(D, seed*10+k) for k in range(DOGS)], ex, g1=G1, g2=G2)
            xs = [g[0] for g in G]; J = [(D, xs[k], bs['gaits'][k] if bs else xs[k], s) for k in range(DOGS) for s in scenes(seed*1000+k*200)]; M = list(ex.map(scene, J)); each = [M[i*len(M)//DOGS:(i+1)*len(M)//DOGS] for i in range(DOGS)]
            if D is None: r = dict(gaits=[list(map(float, x)) for x in xs], base=base_raw(M)); r['score'] = score(M, None, r['base']); b = r['base']; extra = ()
            else: L = worst_loads(M, 0); r = dict(gaits=[list(map(float, x)) for x in xs], loads=L); b = bs['base']; extra = (strength(D, L), json.loads((R/D['parts']/'geometry_report.json').read_text())['total_est_print_g']); r['score'] = score(M, D, b, *extra)
            r['dogs'] = [score(m, D, b, *extra)['total'] for m in each]; r['effort'] = [g[1] for g in G]; r['runs'] = [{k: v for k, v in m.items() if not k.startswith('w_')} for m in M]
            (F/f'{n}.json').write_text(json.dumps(r, indent=None, default=float)); s = r['score']; print(f'{n}: TOTAL {s["total"]} dogs {r["dogs"]}  ({time.time()-t:.0f}s)', s['groups']); print('   ', s['raw'], flush=True)
