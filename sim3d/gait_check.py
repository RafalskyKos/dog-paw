"""Does the simulated dog choose a believable walk? Control: a sound dog on four legs, learning by the same rules, must move its hind legs in turn (half a stride apart).
Then the same dog on three legs and with a prosthesis: free to choose, or held to stepping in turn. Prints what the choice costs, term by term.
usage: gait_check.py v0.17 [-g 20] [-seeds 2] [-w 9] [-v variants.json] [-o found.json]   -v: only these variants of the design, no control dogs"""
from adapt import *
import cma, time, warnings
L4 = ('FL', 'FR', 'HL', 'HR'); WAYS = HARD[:3]
lo = np.r_[LO, 0.]; hi = np.r_[HI, 1.]                     # last: when the right front paw steps (four legs only)
def terms(m, P, legs):
    F = [m[n] for n in legs if n[0] == 'F']; H = [m['HL'], m['HR']]; e = sum(m[n]['mean']/max(m[n]['duty']*P, .05) for n in legs)*.46
    return dict(front=max(f['peak'] for f in F), hind=.7*max(h['peak'] for h in H), front_mean=2*max(f['mean'] for f in F), rock=.04*(m['roll']+m['pitch']), bob=.006*m['bob'], drift=.002*max(m['drift']-30, 0), slow=3*max(.9-m['v']/m['v_ref'], 0),
                chest=2. if m['chest'] > .02 else 0., pros=1.2*max(m['pros']['peak']-.6, 0)+2*max(m['pros']['duty']-.8, 0), energy=.6*(e-1), brake=braking(m) if 'pros' in m else 0., other=15*max(m['other']-.005, 0))
def one(a):
    D, legs, x, (q, v, sp), T = a; k = args(x); k['period'] *= sp
    if len(legs) == 4: k['phase']['FR'] = x[13] % 1; k['home']['FR'] = (x[5], -x[6])
    h = (q or {}).get('bump', 0); t0 = max(1.15/v-.1, .3) if h else T*.5                   # a plank at 1.6 m: judge from just before the front paws reach it
    def lift(t, b, d): b.bump = h/1000; u = b.com()[0]; b.ref['lift'] = b.cmd['lift'] = .055 if 1. < u < 2.15 else .035      # the dog sees the plank and lifts its own paws; the prosthesis knows nothing
    ro = rollout(D, q, legs=legs, T=T, v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), script=lift if h else None, **k); m = metrics(ro, t0)
    if m.get('fell') is not None or 'FL' not in m: return 20.-m.get('fell', 0), None
    m['v_ref'] = v; t = terms(m, k['period'], legs); o = {**t, 'bob_mm': m['bob'], 'fl': m['FL']['peak'], 'E': 1+t['energy']/.6}
    if D:      # what the prosthesis does: shoulder angle (minus: foot forward), time at its two stops, load, elbow bend, touching the floor while still swinging forward
        L = ro['log'][int(T*500):]; a = L[:, 25]; w = np.gradient(a)*1000; o.update(sh_front=float(np.percentile(a, 2)), sh_back=float(np.percentile(a, 98)), at_front=float((a < D['stop'][0]+1).mean()), at_back=float((a > D['stop'][1]-1).mean()), p_mean=m['pros']['mean'], p_peak=m['pros']['peak'], p_floor=m['pros']['duty'], fold=m['fold'], scuff=float((L[w < -60, 7] > .03).mean()) if (w < -60).any() else 0.)
    return sum(t.values()), o
apart = lambda x: abs((x[4]+.5) % 1-.5)                    # 0: hind paws together, .5: strictly in turn
def held(x, mode): x = np.clip(x, lo, hi); x[4] = np.clip(x[4], .4, .6) if mode == 'turn' else x[4]; return x
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; D = design(a[1]); vest_stiffness(D); T0 = time.time(); lib = [np.r_[x, .5] for x in json.loads((R/'bench/gaits.json').read_text())]; g = np.random.default_rng(5)
    walk = [np.array([P, .64, .64, h, .5, 0, -.02, .02, 0, .02, 0, 0, 0, .5]) for P in (.5, .62, .75) for h in (.0, .25, .5, .75)]      # ordinary walks, slow and quick, any order of front and hind
    bound = [np.array([P, .64, .64, h, 0, 0, -.02, .04, 0, .04, 0, 0, 0, f]) for P in (.45, .55) for h in (.25, .5) for f in (.05, .5)]
    VAR = [(n, {**D, **c}, ('FL', 'HL', 'HR')) for n, c in json.loads(Path(opt('-v', '')).read_text()).items()] if '-v' in a else None; found = [np.array(q[1]) for q in json.loads((R/'sim3d/found_gaits.json').read_text())] if (R/'sim3d/found_gaits.json').exists() else []; lib += found
    C = [(n, d, l, mode) for n, d, l in (VAR or (('sound', None, L4), ('three legs', None, ('FL', 'HL', 'HR')), (a[1], D, ('FL', 'HL', 'HR')))) for mode in ('free', 'turn')]
    with ProcessPoolExecutor(opt('-w', 9)) as ex:
        def many(J, W=WAYS, T=4.): r = list(ex.map(one, [(c[1], c[2], x, w, T) for c, x in J for w in W], chunksize=2)); n = len(W); return [r[n*i:n*i+n] for i in range(len(J))]
        f = lambda r: float(np.mean([q[0] for q in r])); st = [(c, held(x, c[3])) for c in C for x in walk+bound+lib]; r0 = many(st); runs = []
        for c in C:
            s = sorted([(f(r), i) for i, (r, (k, _)) in enumerate(zip(r0, st)) if k is c]); turn = [q for q in s if apart(st[q[1]][1]) > .35][:1]
            for sd in range(opt('-seeds', 2)): x0 = st[(turn if sd == 0 and turn else s[:1])[0][1]][1]; runs.append([c, sd, cma.CMAEvolutionStrategy((x0-lo)/(hi-lo), .08, dict(bounds=[0, 1], popsize=12, seed=sd+1, verbose=-9)), (9e9, None)])      # one start walks in turn, the other is whatever was best
        for k in range(opt('-g', 20)):
            U = [q[2].ask() for q in runs]; X = [[held(lo+np.array(u)*(hi-lo), q[0][3]) for u in us] for q, us in zip(runs, U)]; r = many([(q[0], x) for q, xs in zip(runs, X) for x in xs])
            for i, q in enumerate(runs): e = [f(z) for z in r[12*i:12*i+12]]; q[2].tell(U[i], e); j = int(np.argmin(e)); q[3] = min(q[3], (e[j], X[i][j]), key=lambda z: z[0])
            if k % 5 == 4: print(k+1, f'{time.time()-T0:.0f}s', [round(q[3][0], 2) for q in runs], flush=True)
        r = many([(q[0], q[3][1]) for q in runs], HARD, 5.)
        if '-o' in a: Path(opt('-o', '')).write_text(json.dumps([[f'{q[0][0]} {q[0][3]}', q[3][1].tolist()] for q in runs]))
        for q, z in zip(runs, r):
            x = q[3][1]; ok = [t for _, t in z if t]; print(f'{q[0][0]:11} {q[0][3]:5} start {q[1]}: effort {f(z):.2f}, hind paws {apart(x):.2f} stride apart, period {x[0]:.2f}, falls {len(z)-len(ok)} |', ' '.join(f'{k} {np.mean([t[k] for t in ok]):.2f}' for k in ok[0]) if ok else '', '| gait', [round(float(v), 3) for v in x], flush=True)
