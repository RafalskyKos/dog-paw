"""Wide random look at a new mechanism before any fine tuning: each leg walks with several known gaits and lies down quickly several times.
Shows both numbers apart, because walking and lying pull the leg in opposite directions. usage: scatter.py v0.14 out.json [-n 240] [-seed 0]   then: scatter.py v0.14 tuned.json -tune out.json [-start 0]"""
from codesign import *
RANGE = {'bx': (-30., 25.), 'bz': (236., 288.), 'band.F0': (30., 150.), 'ratio': (6., 20.), 'mid': (-36., 5.), 'swing.F0': (15., 110.), 'swing.k': (2.5, 10.), 'E0': (-30., -18.), 'stop0': (-32., -14.), 'foot_k': (8., 13.), 'longer': (-1., 3.)}
def make(D, p):
    """bx, bz: elbow band is held by the fixed shoulder axle (short crank outside the plates), not by the swinging fork.
    mid: shoulder angle where the swing band points straight at the axle and pulls neither way; set by where its pin sits on the fork"""
    q = {k: p[k] for k in ('E0', 'stop0', 'foot_k', 'longer', 'band.F0', 'swing.F0', 'swing.k')}; q['band.k'] = p['band.F0']/p['ratio']; D = put(D, q); D['biceps'] = [p['bx'], p['bz']]
    S, F = D['S'], D['front']; a = math.atan2(F[1]-S[1], F[0]-S[0])-math.radians(-p['mid']); D['link_pin'] = [round(S[0]+30*math.cos(a), 2), round(S[1]+30*math.sin(a), 2)]; return D
def job(a):
    D, kind, x, i = a
    if kind == 'walk': s, m = ad.hard((D, x, ad.HARD[i], 4.4)); return s, m.get('pros', {}).get('mean', 0)
    if kind == 'stand': m = scene((D, x, x, [q for q in scenes(9000) if q[0] == 'stand0'][0])); return m.get('fell') is not None, m.get('pros', {}).get('mean', 0)
    s = [q for q in scenes(9000+i//10*100) if q[0] == f'lie{i%10}'][0]; m = scene((D, x, x, s)); return (m.get('fell') is not None or not m.get('up_ok')), m.get('lie_peak', 2)+.5*min(max(m.get('rest', 1)-.06, 0), 1)      # rest: how hard the folded leg keeps pushing on the chest
def total(r):
    """four walks, six lyings, standing -> one number"""
    w = np.mean([z[0] for z in r[:4]]); l = r[4:10]; return float(w+.35*sum(bool(z[0]) for z in l)+.8*max(np.mean([z[1] for z in l])-.4, 0)+3*max(.25-r[10][1], 0)+(2 if r[10][0] else 0))
def tune(a, opt, D):
    import cma, warnings; warnings.filterwarnings('ignore'); K = list(RANGE); lo = np.r_[ad.LO, [RANGE[k][0] for k in K]]; hi = np.r_[ad.HI, [RANGE[k][1] for k in K]]; T = time.time()
    best = sorted(json.loads(Path(a[a.index('-tune')+1]).read_text())[1:], key=lambda q: q['walk']+.6*q['falls']+.8*max(q['lie']-.45, 0)); ns = opt('-start', 0); J = [('walk', h) for h in range(4)]+[('lie', i) for i in (0, 4, 8, 10, 14, 18)]+[('stand', 0)]
    with ProcessPoolExecutor(opt('-w', 4)) as ex:
        def many(Z): r = list(ex.map(job, [(make(D, dict(zip(K, z[13:]))), k, z[:13], i) for z in Z for k, i in J], chunksize=3)); return [r[len(J)*i:len(J)*i+len(J)] for i in range(len(Z))]
        X = [np.clip(np.r_[LIB[i], [q['p'][k] for k in K]], lo, hi) for q in best[ns:ns+12:2] for i in (15, 13, 7)]; c = [total(r) for r in many(X)]; j = int(np.argmin(c)); b = (c[j], X[j]); print('start %.3f' % c[j], flush=True)
        es = cma.CMAEvolutionStrategy((X[j]-lo)/(hi-lo), .09, dict(bounds=[0, 1], popsize=opt('-pop', 16), seed=ns+1, verbose=-9))
        for g in range(opt('-g', 26)):
            U = es.ask(); Z = [lo+np.array(u)*(hi-lo) for u in U]; c = [total(r) for r in many(Z)]; es.tell(U, c); j = int(np.argmin(c)); b = min(b, (c[j], Z[j]), key=lambda q: q[0])
            if g % 5 == 4: print(g+1, f'{time.time()-T:.0f}s best {b[0]:.3f} median {np.median(c):.3f}', flush=True)
        m = lo+np.clip(es.result.xfavorite, 0, 1)*(hi-lo); out = []
        for tag, z in (('mean', m), ('best', b[1])): r = many([z])[0]; p = {k: round(float(v), 2) for k, v in zip(K, z[13:])}; print(tag, '%.3f' % total(r), 'walks', [round(q[0], 2) for q in r[:4]], 'lying', [(int(q[0]), round(q[1], 2)) for q in r[4:10]], 'stands %.2f' % r[10][1], p, 'HR %.2f P %.2f' % ((z[3]+z[4]) % 1, z[0]), flush=True); out.append(dict(p=p, gait=list(map(float, z[:13]))))
    Path(a[2]).write_text(json.dumps(out))
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; D = design(a[1]); vest_stiffness(D); g = np.random.default_rng(opt('-seed', 0)); LG = [np.array(LIB[i]) for i in (15, 13, 7)]; T = time.time()
    if '-tune' in a: tune(a, opt, D); sys.exit()
    P = [None]+[{k: round(float(g.uniform(*r)), 2) for k, r in RANGE.items()} for _ in range(opt('-n', 240))]
    WK = [('walk', x, h) for x in LG for h in (0, 1)]; LY = [('lie', LG[0], i) for i in (0, 4, 8, 10, 14)]; N = len(WK)+len(LY)
    with ProcessPoolExecutor(opt('-w', 8)) as ex: r = list(ex.map(job, [((D if p is None else make(D, p)), *j) for p in P for j in WK+LY], chunksize=N))
    out = []
    for i, p in enumerate(P):
        q = r[N*i:N*i+N]; w = np.array([z[0] for z in q[:6]]).reshape(3, 2).mean(1); j = int(np.argmin(w)); out.append(dict(p=p, walk=float(w[j]), carries=float(q[2*j][1]), falls=int(sum(z[0] for z in q[6:])), lie=float(np.mean([z[1] for z in q[6:]]))))
    Path(a[2]).write_text(json.dumps(out)); print(f'{time.time()-T:.0f}s  now:', {k: round(v, 2) for k, v in out[0].items() if k != 'p'})
    for q in sorted(out[1:], key=lambda q: q['walk']+.6*q['falls']+.8*max(q['lie']-.45, 0))[:14]: print('walk %.2f carries %.2f lying falls %d load %.2f' % (q['walk'], q['carries'], q['falls'], q['lie']), q['p'])
    W = [q for q in out[1:] if q['falls'] == 0]; print('no lying falls:', len(W), 'best walk among them %.2f' % min(q['walk'] for q in W) if W else '', '| best walk of all %.2f' % min(q['walk'] for q in out[1:]))
