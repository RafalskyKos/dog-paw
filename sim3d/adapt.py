"""The dog gets used to a leg: it tries many ways of walking and keeps the one that costs it least.
lib: walks that worked for other designs, tried first (search only). Every design gets the same tries (same seeds), then the winners are repeated in disturbed conditions so luck does not count."""
import sys, json
from concurrent.futures import ProcessPoolExecutor
from run import *
LO = np.array([.30, .45, .50, -.6, -.2, -.05, -.055, -.03, -.03, -.03, -.03, -.012, -.06]); HI = np.array([.85, .85, .85, 1.6, 1.2, .05, .02, .07, .03, .07, .03, .012, .06])      # wide: any order of paws, from quick shuffle to long slow stride
def gait(i, best=None, sc=.25):
    g = np.random.default_rng(i); lo = np.array([.34, .50, .56, 0, 0, -.03, -.055, 0, -.02, 0, -.02, -.012, -.05]); hi = np.array([.75, .76, .78, 1, 1, .03, .01, .05, .02, .05, .02, .012, .05])
    return g.uniform(lo, hi) if best is None else np.clip(best+g.normal(0, sc, 13)*(hi-lo)*.5, LO, HI)
def energy(m, P):
    """how hard the muscles work, 1 = sound dog at a walk. Kram and Taylor (1990): metabolic power = force held / time the paw is on the ground. What the prosthesis carries is free"""
    return sum(m[n]['mean']/max(m[n]['duty']*P, .05) for n in ('FL', 'HL', 'HR'))*.46      # .46 s: stance of a walking dog, Kano 2016
BRAKE = 4.7      # a prosthesis that brakes makes the sound legs push. Gottschall and Kram (2003), people walking: pulling forward with .10 body weight saves 47 % of the walking cost, so 4.7 per body weight. By muscle efficiency (.25) and Taylor (1982) it would be 8.5 for this dog; the measured, lower one is used
def braking(m): return .6*BRAKE*max(-m['pros']['drag'], 0)      # same weight as the energy term
def args(x): return dict(period=x[0], duty=dict(F=x[1], H=x[2]), phase=dict(FL=0., HL=x[3] % 1, HR=(x[3]+x[4]) % 1), home=dict(FL=(x[5], x[6]), HL=(x[7], x[8]), HR=(x[9], x[10])), )
def effort(m, P=.45):
    """what the dog avoids: hard landings on the paws it has left, rocking, drifting sideways. Lower is better"""
    if m.get('fell') is not None or 'FL' not in m: return 20.-m.get('fell', 0)
    return m['FL']['peak']+.7*max(m['HL']['peak'], m['HR']['peak'])+2*m['FL']['mean']+.04*m['roll']+.04*m['pitch']+.006*m['bob']+.002*max(m['drift']-30, 0)+3*max(.9-m['v']/m['v_ref'], 0)+(2 if m['chest'] > .02 else 0)+1.2*max(m['pros']['peak']-.6, 0)+.6*(energy(m, P)-1)+braking(m)+2*max(m['pros']['duty']-.8, 0)+15*max(m['other']-.005, 0)      # last: leaning on an elbow or a hock, which no dog does on the move; energy; dragging the prosthesis instead of lifting it; last: the vest presses on the chest, a dog does not lean on it harder than on a real leg
def trial(a):
    D, x, q, v, T = a; z = 0.; r = rollout(D, q, T=T, v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), **args(x)); m = metrics(r, T*.5); m['v_ref'] = v; return effort(m, x[0]), m
def adapt(D, ex, n=(64, 32, 24), v=.6, T=4.4, seed=0, lib=()):
    X = [np.array(x, float) for x in lib]+[gait(seed+i) for i in range(n[0])]; S = [s for s, _ in ex.map(trial, [(D, x, None, v, T) for x in X])]
    for k, nn in enumerate(n[1:]):
        o = np.argsort(S)[:4]; Y = [gait(seed+1000*(k+1)+i, X[o[i % 4]], .22/(k+1)) for i in range(nn)]; S += [s for s, _ in ex.map(trial, [(D, x, None, v, T) for x in Y])]; X += Y
    # robust winner: four best, repeated on a slightly different floor and speed
    o = np.argsort(S)[:4]; Q = [(None, v), (dict(mu=.55), v*1.1), (dict(mu=.85), v*.9)]; A = [(D, X[i], q, w, 6.) for i in o for q, w in Q]; R = list(ex.map(trial, A)); mean = [np.mean([R[3*j+k][0] for k in range(3)]) for j in range(4)]; j = int(np.argmin(mean))
    return X[o[j]], float(mean[j]), [m for _, m in R[3*j:3*j+3]]
HARD = [(None, .6, 1.), (dict(mu=.5, vest=.75), .66, 1.), (dict(mu=.85, vest=1.35, short=2.), .5, 1.), (dict(mu=.7, short=-2., foot=.8), .9, .85), (dict(mu=.6, foot=1.25, band=.9), .75, .92)]
def hard(a): D, x, (q, v, sp), T = a; x = np.array(x, float); x[0] *= sp; return trial((D, x, q, v, T))
def learn(D, ex, lib, seed=0, gens=10, pop=14, T=4.):
    """Weeks of practice. Tries the walks known to work with any leg (and a few of its own) in mixed conditions, then improves the best one step by step (CMA-ES),
    always judged on a slippery, a grippy and an ordinary walk with an imperfectly fitted leg. Same number of tries for every design."""
    import cma, warnings; warnings.filterwarnings('ignore'); H = HARD[:4]; X = [np.array(x, float) for x in lib]+[gait(seed*5000+i) for i in range(6)]
    many = lambda Z, H=H: np.array([s for s, _ in ex.map(hard, [(D, x, h, T) for x in Z for h in H])]).reshape(len(Z), -1).mean(1)
    E = many(X); o = list(np.argsort(E)); fam = lambda x: .15 < (x[3]+x[4]) % 1 < .5; o = [o[0]]+[i for i in o if fam(X[i]) != fam(X[o[0]])][:1]; best = X[o[0]], E[o[0]]
    for r, i in enumerate(o):                                      # the best start of each family of walks: front leg and prosthesis taking turns, or landing together. Luck must not choose the family
        es = cma.CMAEvolutionStrategy((np.clip(X[i], LO, HI)-LO)/(HI-LO), .06, dict(bounds=[0, 1], popsize=pop, seed=seed*10+r+1, verbose=-9))
        for _ in range(gens//2):
            U = es.ask(); f = many([LO+np.array(u)*(HI-LO) for u in U]); es.tell(U, list(f)); j = int(np.argmin(f))
            if f[j] < best[1]: best = LO+np.array(U[j])*(HI-LO), f[j]
    return best[0], float(many([best[0]], HARD)[0])
FAM = [(h, w) for w in ('together', 'turn') for h in (0, 1)]      # hind paws together or in turn; hind left lands with the sound front paw's first or second half
def family(x): return int(.25 <= x[3] % 1 < .75), ('turn' if abs((x[4]+.5) % 1-.5) > .25 else 'together')
def starts():
    W = [[P, .66, .66, h, hh, 0, -.02, .04, 0, .04, 0, 0, -.02] for P in (.45, .55, .66) for h in (0., .25, .5, .75) for hh in (0., .5)]
    return [np.array(x, float) for x in W+json.loads((R/'bench/gaits.json').read_text())+[q[1][:13] for q in json.loads((R/'sim3d/found_gaits.json').read_text())]]
def learn_wide(dogs, ex, g1=8, g2=16, pop=12, T=4., log=None):
    """Longer practice for several dogs at once, dogs: [(design, seed)]. Every dog tries all four families of walks and drops the worse half later, so an early lucky walk does not decide.
    Returns per dog: walk, effort on all five conditions, and the best effort of every family on the way"""
    import cma, warnings; warnings.filterwarnings('ignore'); H = HARD[:4]; X = starts(); n4 = len(H)
    def many(J, H=H): r = [s for s, _ in ex.map(hard, [(D, x, h, T) for D, x in J for h in H], chunksize=2)]; return np.array(r).reshape(len(J), -1).mean(1)
    U = {id(D): D for D, _ in dogs}; E = {k: many([(D, x) for x in X]) for k, D in U.items()}; runs = []
    for i, (D, sd) in enumerate(dogs):
        for f, fam in enumerate(FAM):
            o = [j for j in np.argsort(E[id(D)]) if family(X[j]) == fam][:3]; j = o[sd % len(o)]      # dogs differ: each begins from another good walk of the family
            runs.append(dict(dog=i, D=D, fam=fam, best=(E[id(D)][j], X[j]), es=cma.CMAEvolutionStrategy((np.clip(X[j], LO, HI)-LO)/(HI-LO), .1, dict(bounds=[0, 1], popsize=pop, seed=sd*10+f+1, verbose=-9))))
    for g in range(g1+g2):
        if g == g1: runs = [q for i in range(len(dogs)) for q in sorted([q for q in runs if q['dog'] == i], key=lambda q: q['best'][0])[:2]]
        A = [q['es'].ask() for q in runs]; Z = [LO+np.array(u)*(HI-LO) for us in A for u in us]; e = many([(q['D'], z) for q, z in zip([q for q in runs for _ in range(pop)], Z)])
        for i, q in enumerate(runs): f = e[pop*i:pop*i+pop]; q['es'].tell(A[i], list(f)); j = int(np.argmin(f)); q['best'] = min(q['best'], (f[j], Z[pop*i+j]), key=lambda z: z[0])
        if log and g % 4 == 3: log(g+1, [round(float(q['best'][0]), 2) for q in runs])
    C = [(q, x) for q in runs for x in (q['best'][1], LO+np.clip(q['es'].result.xfavorite, 0, 1)*(HI-LO))]; e = many([(q['D'], x) for q, x in C], HARD); out = []      # best single try or the centre of the search: whichever holds in all five conditions
    for i in range(len(dogs)): k = min([k for k, (q, _) in enumerate(C) if q['dog'] == i], key=lambda k: e[k]); out.append((C[k][1], float(e[k])))
    return out
rr = lambda x: {k: rr(y) for k, y in x.items()} if isinstance(x, dict) else (None if x is None else round(float(x), 2))
if __name__ == '__main__':
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as ex:
        D = None if sys.argv[1] == 'none' else design(sys.argv[1]); x, s, M = adapt(D, ex); print(sys.argv[1], 'effort', round(s, 2), 'gait', x.round(3).tolist())
        for m in M: print('  ', {k: v for k, v in rr(m).items() if k not in ('chest', 'v_ref')})
