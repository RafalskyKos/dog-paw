"""Tunes a design on random real-world conditions, not on the ideal case. usage: optimize.py FROM TO GENERATIONS [seed] [fixed=a,b]"""
import sys, time
from concurrent.futures import ProcessPoolExecutor
from robust import *
# name: (low, high, get, set)
B = dict(zS=(258, 267), up=(44, 58), ex=(-26, -8), lever=(17, 24), adx=(-26, 8), adz=(24, 52), F0=(40, 200), k=(1, 14), lx=(18, 32), lz=(-24, 6), fx=(34, 62), fz=(4, 22), sF0=(10, 90), sk=(1.5, 9), back=(40, 72), fwd=(-36, -16), foot_k=(8, 14), clear=(-1, 4))
def pack(D):
    S, E, A, L, F = D['S'], D['E'], D['anchor'], D['link_pin'], D['front']
    return dict(zS=S[1], up=S[1]-E[1], ex=E[0], lever=D['lever'], adx=A[0]-E[0], adz=A[1]-E[1], F0=D['band']['F0'], k=D['band']['k'], lx=L[0], lz=L[1]-S[1], fx=F[0], fz=F[1]-S[1], sF0=D['swing']['F0'], sk=D['swing']['k'], back=D['stop'][1], fwd=D['stop'][0], foot_k=D.get('foot_k', 40.), clear=D.get('clear', 0.))
def unpack(D, x):
    D = copy.deepcopy(D); r = lambda v: round(float(v), 1); z = r(x['zS']); D['S'] = [0., z]; D['E'] = E = [r(x['ex']), r(z-x['up'])]; D['lever'] = r(x['lever']); D['anchor'] = [r(E[0]+x['adx']), r(E[1]+x['adz'])]
    D['band'] = dict(F0=r(x['F0']), k=round(float(x['k']), 2)); D['link_pin'] = [r(x['lx']), r(z+x['lz'])]; D['front'] = [r(x['fx']), r(z+x['fz'])]; D['swing'] = dict(F0=r(x['sF0']), k=round(float(x['sk']), 2)); D['stop'] = [round(float(x['fwd'])), round(float(x['back']))]
    D['foot_k'] = r(x['foot_k']); D['clear'] = r(x['clear'])
    D['block'] = [[r(E[0]-x['lever']-6), r(E[1]+9)], [r(E[0]-15.5), r(E[1]+9)]]; D['flex_max'] = flex_limit(D); return D
def cost(r, w=1.):
    p = lambda v, lim, s: max(0., v-lim)/s
    return p(r['lie'], .85, .3)+p(r['rest'], .06, .08)+p(65, r['fold'], 15)+(p(r['buckle'], 6, 6) if r['duty'] >= .1 else 3)+p(r['scuff'], .10, .05)+p(r['up'], 2, 5)+3*max(0, .25-r['support'])/.1*.3
def stays_open(D):
    """the elbow band must still pull the leg straight at full fold (not go over centre)"""
    a = math.radians(D['flex_max']+4); E, A = D['E'], D['anchor']; t = (-D['lever']*math.cos(a), -D['lever']*math.sin(a)); x, z = A[0]-E[0], A[1]-E[1]; return (t[0]*z-t[1]*x)/math.dist(t, (x, z)) < -.5
def valid(D):
    t = (D['E'][0]-D['lever'], D['E'][1]); L0 = math.dist(D['anchor'], t); f = L0-D['band']['F0']/D['band']['k']; mx = math.dist(D['anchor'], D['E'])+D['lever']
    l0 = math.dist(D['link_pin'], D['front']); g = l0-D['swing']['F0']/D['swing']['k']; a = math.radians(D['stop'][1]); x, z = D['link_pin'][0], D['link_pin'][1]-D['S'][1]
    far = math.dist((x*math.cos(a)+z*math.sin(a), D['S'][1]-x*math.sin(a)+z*math.cos(a)), D['front']); near = math.dist(D['link_pin'], D['S']) 
    return f > 10 and g > 10 and mx/f < 2.7 and far/g < 2.7 and near > 28 and stays_open(D) and D['flex_max'] > 95 and math.dist(D['anchor'], D['S']) > 14 and D['anchor'][1] < D['S'][1]+4
if __name__ == '__main__':
    src, dst, G = sys.argv[1], sys.argv[2], int(sys.argv[3]); rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    fixed = next((a[6:].split(',') for a in sys.argv if a.startswith('fixed=')), []); K = [k for k in B if k not in fixed]
    D0 = design(src); lo = np.array([B[k][0] for k in K]); hi = np.array([B[k][1] for k in K]); x0 = pack(D0); mu = (np.array([x0[k] for k in K])-lo)/(hi-lo); sig = np.full(len(K), .12); NS, POP, EL = 20, 22, 6; best = (1e9, None); t0 = time.time()
    with ProcessPoolExecutor(8) as ex:
        for g in range(G):
            C = [np.clip(mu, 0, 1)]
            while len(C) < POP:
                c = np.clip(mu+sig*rng.normal(size=len(K)), 0, 1)
                if valid(unpack(D0, dict(x0, **dict(zip(K, lo+c*(hi-lo)))))): C.append(c)
            DS = [unpack(D0, dict(x0, **dict(zip(K, lo+c*(hi-lo))))) for c in C]; base = 500*g
            R_ = list(ex.map(one, [(D, base+i) for D in DS for i in range(NS)], chunksize=5)); J = []
            for j in range(POP): c = sorted(min(cost(r), 12) for r in R_[j*NS:(j+1)*NS]); J.append(np.mean(c)+.5*np.mean(c[-NS//4:]))
            o = np.argsort(J); E_ = np.array([C[i] for i in o[:EL]]); w = np.log(EL+.5)-np.log(np.arange(1, EL+1)); w /= w.sum(); mu = .3*mu+.7*(w@E_); sig = np.clip(.5*sig+.5*np.sqrt(w@(E_-mu)**2)*1.1, .02, .3)
            print(f'gen {g} best {J[o[0]]:.2f} mean {np.mean(J):.2f} start {J[0]:.2f} {time.time()-t0:.0f}s', flush=True)
        D = unpack(D0, dict(x0, **dict(zip(K, lo+mu*(hi-lo))))); print('valid', valid(D)); (R/f'designs/{dst}.json').write_text(json.dumps(D)); s = summary(test(D, 160, ex, 20000)); print({k: v for k, v in s.items() if k != 'pct'}, s['pct'])
    print({k: round(float(v), 1) for k, v in pack(D).items()})
