"""Is the learning reliable? The same leg, dogs with different luck: they should end up equally good, also in conditions they never practised.
usage: learn_check.py v0.17 v0.13 [-s 3] [-w 9]"""
from adapt import *
import time
NEW = [(dict(mu=.6, vest=.9, short=1.), .7, .95), (dict(mu=.8, foot=.9, m=1.05), .55, 1.), (dict(mu=.55, short=-1., band=1.1), .65, 1.05), (dict(mu=.7, vest=1.2, sw=.9), .8, .9)]
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n)+1]) if n in a else d; V = [x for x in a[1:] if x.startswith('v')]; n = opt('-s', 3); T = time.time()
    lib = json.loads((R/'bench/gaits.json').read_text()); DD = {v: design(v) for v in V}; [vest_stiffness(D) for D in DD.values()]
    with ProcessPoolExecutor(opt('-w', 9)) as ex:
        dogs = [(DD[v], s) for v in V for s in range(n)]; new = learn_wide(dogs, ex, log=lambda g, e: print(g, f'{time.time()-T:.0f}s', e, flush=True)); t1 = time.time()
        old = [learn(D, ex, lib, 70+s) for D, s in dogs]; t2 = time.time(); print(f'wide {t1-T:.0f}s, old {t2-t1:.0f}s')
        for tag, res in (('old', old), ('wide', new)):
            r = list(ex.map(hard, [(D, x, h, 5.) for (D, _), (x, _) in zip(dogs, res) for h in NEW]))
            for i, v in enumerate(V):
                k = [4*n*i+4*j for j in range(n)]; e = [np.mean([q[0] for q in r[z:z+4]]) for z in k]; M = [q[1] for z in k for q in r[z:z+4] if 'FL' in q[1]]
                print(f"{v} {tag:4} unseen conditions {np.mean(e):.2f}, spread {np.std(e, ddof=1):.2f}", np.round(e, 2), 'hind apart', [round(abs((res[n*i+j][0][4]+.5) % 1-.5), 2) for j in range(n)], 'period', [round(float(res[n*i+j][0][0]), 2) for j in range(n)], 'bob %.0f own paw %.2f' % (np.mean([m['bob'] for m in M]), np.mean([m['FL']['peak'] for m in M])), flush=True)
    Path(R/'out/scratch/learned.json').write_text(json.dumps([[v, s, x.tolist(), e] for (v, s), (x, e) in zip([(v, s) for v in V for s in range(n)], new)]))
