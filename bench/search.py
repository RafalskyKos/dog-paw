"""Automatic search of the design space on the shortened benchmark. Survivors are re-tested with new seeds, so luck is filtered out.
The winner is only a proposal: it becomes a version after CAD, strength and the full benchmark on two seeds.
usage: search.py v0.X out.json -min 20 [-seed 0] [-from out.json]"""
import sys, time, json
from explore import *
P = {'E.0': (-32, -17), 'band.F0': (12, 110), 'band.k': (2.5, 12), 'lever': (17, 26), 'swing.F0': (20, 80), 'swing.k': (3, 10), 'stop.0': (-35, -8), 'cant': (20, 68), 'foot_x': (-4, 44), 'foot_k': (6, 22), 'foot_w': (24, 42), 'longer': (-6, 8)}
lo, hi = np.array(list(P.values()), float).T
def make(D, u):
    D = copy.deepcopy(D); x0 = D.get('foot_x', 0); x = lo+np.clip(u, 0, 1)*(hi-lo)
    for (k, _), v in zip(P.items(), x):
        a, *b = k.split('.'); v = round(float(v), 2)
        if not b: D[a] = v
        elif b[0].isdigit(): D[a][int(b[0])] = v
        else: D[a][b[0]] = v
    D['sole'] = [[p[0]+D.get('foot_x', 0)-x0, p[1]] for p in D['sole']]      # the sole travels with the foot
    return D
def vec(D): return (np.array([D.get(a, 0) if not b else D[a][int(b[0]) if b[0].isdigit() else b[0]] for a, *b in (k.split('.') for k in P)], float)-lo)/(hi-lo)
def buildable(D):
    """rubber stretches at most 2.7 times and never hangs slack"""
    A, E, L, F = (np.array(D[k]) for k in ('anchor', 'E', 'link_pin', 'front')); a = np.linalg.norm(A-E+[D['lever'], 0]); b = D['band']; f = a-b['F0']/b['k']; far = np.linalg.norm(A-E)+D['lever']; s = D['swing']; l = np.linalg.norm(L-F); fs = l-s['F0']/s['k']; farS = np.linalg.norm(L)*0+np.hypot(*(L-D['S']))+np.hypot(*(F-np.array(D['S'])))
    return f > 8 and far/f < 2.7 and fs > 8 and farS/fs < 6
def ev(a): n, D, s, *_ = a; r = quick(a); return n, s, r[2], r[3], r[4]
if __name__ == '__main__':
    a = sys.argv; D = design(a[1]); out = Path(a[2]); mins = float(a[a.index('-min')+1]); sd = int(a[a.index('-seed')+1]) if '-seed' in a else 0; g = np.random.default_rng(sd); base = json.loads((R/f'bench/results_v{VERSION}/none.json').read_text()); vest_stiffness(D); t0 = time.time()
    from concurrent.futures import wait, FIRST_COMPLETED
    pop = [dict(u=vec(D).tolist(), s=[], r=[])]+[dict(u=q['u'], s=[], r=[]) for q in [dict(q, u=q['u']+[.43]*(len(P)-len(q['u']))) for q in sorted(json.loads(Path(a[a.index('-from')+1]).read_text()), key=lambda q: -q['est'])[:10]]] if '-from' in a else [dict(u=vec(D).tolist(), s=[], r=[])]
    est = lambda p: (sum(p['s'])+2*60)/(len(p['s'])+2)                       # few tests: pulled toward an ordinary score
    def fresh():
        for _ in range(999):
            ok = [p for p in pop if p['s']]; 
            if len(ok) < 14 or g.random() < .12: u = np.clip(vec(D)+g.normal(0, .28, len(P)), 0, 1)
            else:
                top = sorted(ok, key=lambda p: -est(p))[:6]; p, q = (np.array(top[i]['u']) for i in g.choice(6, 2, False)); w = g.random(len(P)); u = np.clip(p+(q-p)*w*(g.random() < .5)+g.normal(0, .10, len(P)), 0, 1)
            if buildable(make(D, u)): return dict(u=u.tolist(), s=[], r=[])
    lib = list(LIB[-6:])
    if 0: lib += [q['r'][0][1]['gait'] for q in sorted(json.loads(Path(a[a.index('-from')+1]).read_text()), key=lambda q: -q['est'])[:6]]
    with ProcessPoolExecutor(8) as ex:
        run = {}
        def launch():
            if any(not p['s'] and not p.get('b') for p in pop): p = next(p for p in pop if not p['s'] and not p.get('b'))
            else:
                best = [p for p in sorted(pop, key=lambda p: -est(p))[:5] if p['s'] and len(p['s'])+p.get('b', 0) < 9 and p.get('b', 0) < 2]
                if best and g.random() < .6: p = min(best, key=lambda p: len(p['s'])+p.get('b', 0))
                else: p = fresh(); pop.append(p)
            i = len(p['s'])+p.get('b', 0); p['b'] = p.get('b', 0)+1; run[ex.submit(ev, (str(id(p)), make(D, np.array(p['u'])), 10+i, base, list(lib)))] = p
        for _ in range(8): launch()
        while run:
            for f in wait(run, return_when=FIRST_COMPLETED)[0]:
                p = run.pop(f); r = f.result(); p['b'] -= 1; p['s'].append(r[2]); p['r'].append([r[3], r[4]])
                if len(p['s']) == 1 and r[2] >= np.median([q['s'][0] for q in pop if q['s']]): lib = (lib[-6:]+[r[4]['gait']])
                if time.time()-t0 < mins*60: launch()
            out.write_text(json.dumps([dict(u=p['u'], s=p['s'], est=est(p), r=p['r']) for p in pop if p['s']], default=float))
    for p in sorted(pop, key=lambda p: -est(p))[:6]: q = make(D, np.array(p['u'])); print(round(est(p), 1), p['s'], {k: round(float(lo[i]+np.clip(p['u'][i], 0, 1)*(hi[i]-lo[i])), 1) for i, k in enumerate(P)}, {k: round(float(np.mean([r[0][k] for r in p['r']]))) for k in p['r'][0][0]})
    print('base', pop[0]['s'], 'designs', len(pop), 'tests', sum(len(p['s']) for p in pop))
