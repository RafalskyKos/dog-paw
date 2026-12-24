"""Leg and walk searched together. Tuning a leg for a walk learned with the previous leg keeps both where they are; here every candidate is a pair.
Goal: least effort for the dog in four mixed conditions, plus soft lying down and support when standing. Only proposes; bench.py decides, with dogs that learn on their own.
usage: codesign.py v0.13 out.json [-g 40] [-pop 24] [-seed 1] [-start alt|sync|calm] [-mode spring] [-fix E0,stop0]"""
import sys, time; from explore import *
PAR = {'foot_k': (6., 15.), 'longer': (-2., 4.), 'swing.F0': (45., 105.), 'swing.k': (4., 10.), 'band.F0': (34., 62.), 'band.k': (3., 5.), 'lever': (15., 20.), 'E0': (-26., -20.), 'stop0': (-30., -12.), 'buf.deg': (0., 30.), 'buf.k': (0., 2.5), 'buf.c': (0., .08)}
SPR = {'spr.mid': (-28., 10.), 'spr.k': (.2, 7.), 'spr.c': (0., .08), 'stop0': (-40., -12.)}      # -mode spring: a bushing with a middle instead of the band that always pulls forward
CALM = [[P, .62, .61, hl, .5, 0, -.02, .02, 0, .02, 0, 0, 0] for P in (.75, .65, .56) for hl in (.73, .62)]      # how the sound simulated dog walks
def get(D, k):
    if k.startswith('spr.'): return D.get('spring', dict(mid=-12., k=2., c=.02))[k[4:]]
    if k == 'E0': return D['E'][0]
    if k == 'stop0': return D['stop'][0]
    if k.startswith('buf.'): return D.get('buffer', dict(deg=10., k=0., c=0.))[k[4:]]
    o = D
    for q in k.split('.'): o = o[q]
    return o
def put(D, p):
    D = copy.deepcopy(D); B = {}; Z = {}
    for k, v in p.items():
        v = float(v)
        if k == 'E0': D['E'] = [v, D['E'][1]]
        elif k == 'stop0': D['stop'] = [v, D['stop'][1]]
        elif k.startswith('buf.'): B[k[4:]] = v
        elif k.startswith('spr.'): Z[k[4:]] = v
        else:
            o = D; *q, l = k.split('.')
            for z in q: o = o[z]
            o[l] = v
    if Z: D['spring'] = Z
    if B and B['k'] > .05: D['buffer'] = B
    return D
def one(a):
    D, x, i = a; bad = 0.
    if i < 4: return ad.hard((D, x, ad.HARD[i], 4.4))
    s = [q for q in scenes(9000) if q[0] == ('lie0', 'lie3', 'stand0')[i-4]][0]; m = scene((D, x, x, s))
    if s[1] == 'stand': return (4. if m.get('fell') is not None or 'pros' not in m else 3*max(.28-m['pros']['mean'], 0)), m
    return (4. if m.get('fell') is not None or not m.get('up_ok') else 1.*max(m['lie_peak']-.45, 0)+4*max(m['rest']-.06, 0)), m
WT = [.25]*4+[.5, .5, 1.]
def cost(R): return sum(w*r[0] for w, r in zip(WT, R))
if __name__ == '__main__':
    import cma, warnings; warnings.filterwarnings('ignore'); a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; name = a[1]; D = design(name); fix = opt('-fix', '').split(','); 
    if opt('-mode', '') == 'spring': [PAR.pop(k) for k in ('swing.F0', 'swing.k', 'buf.deg', 'buf.k', 'buf.c')]; PAR.update(SPR)
    K = [k for k in PAR if k not in fix]
    lo = np.r_[ad.LO, [PAR[k][0] for k in K]]; hi = np.r_[ad.HI, [PAR[k][1] for k in K]]; G = [g for f in ('', '_s1') for g in json.loads((R/f'bench/results_v{VERSION}{f}/{name}.json').read_text())['gaits']]; T = time.time()
    alt = lambda g: .15 < (g[3]+g[4]) % 1 < .5        # right hind lands while the sound front leg is on the ground: the prosthesis then takes its turn after the sound leg
    G = [g for g in G if alt(g) == (opt('-start', 'alt') == 'alt')] or G; G = CALM if opt('-start', 'alt') == 'calm' else G; P0 = [np.clip(get(D, k), *PAR[k]) for k in K]
    with ProcessPoolExecutor(opt('-w', 8)) as ex:
        def many(Z):
            J = [(put(D, dict(zip(K, z[13:]))), z[:13], i) for z in Z for i in range(7)]; r = list(ex.map(one, J)); return [r[7*i:7*i+7] for i in range(len(Z))]
        S = many([np.r_[g, P0] for g in G]); c = [cost(r) for r in S]; j = int(np.argmin(c)); best = (c[j], np.r_[G[j], P0], S[j]); print('start', round(c[j], 3), flush=True); hist = []
        es = cma.CMAEvolutionStrategy((np.clip(best[1], lo, hi)-lo)/(hi-lo), .08, dict(bounds=[0, 1], popsize=opt('-pop', 24), seed=opt('-seed', 1), verbose=-9))
        for g in range(opt('-g', 40)):
            U = es.ask(); Z = [lo+np.array(u)*(hi-lo) for u in U]; S = many(Z); c = [cost(r) for r in S]; es.tell(U, c); j = int(np.argmin(c))
            if c[j] < best[0]: best = (c[j], Z[j], S[j])
            if g % 4 == 3: print(g+1, f'{time.time()-T:.0f}s best {best[0]:.3f} median {np.median(c):.3f}', flush=True)
        z = lo+np.clip(es.result.xfavorite, 0, 1)*(hi-lo); r = many([z])[0]; out = []
        for tag, z, r in (('mean', z, r), ('best', best[1], best[2])):
            W = [m for _, m in r[:4] if 'FL' in m]; p = {k: round(float(v), 2) for k, v in zip(K, z[13:])}; print(tag, round(cost(r), 3), p, 'terms', [round(q[0], 2) for q in r], 'FL %.2f/%.2f pros %.2f/%.2f' % tuple(np.mean([[m['FL']['peak'], m['FL']['mean'], m['pros']['peak'], m['pros']['mean']] for m in W], 0)), flush=True); out.append(dict(params=p, gait=list(map(float, z[:13])), cost=cost(r)))
    Path(a[2]).write_text(json.dumps(out))
