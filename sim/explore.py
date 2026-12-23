"""What drives the remaining failures? Splits them by condition and tries single changes. usage: explore.py design key=value,key=value ..."""
from robust import *
if __name__ == '__main__':
    D0 = design(sys.argv[1]); V = [('as is', D0)]
    for a in sys.argv[2:]:
        D = copy.deepcopy(D0)
        for kv in a.split(','):
            k, v = kv.split('='); o = D; *p, l = k.split('.'); [o := o[i] for i in p]; o[int(l) if isinstance(o, list) else l] = float(v)
        V.append((a, D))
    with ProcessPoolExecutor(8) as ex:
        for n, D in V:
            Rs = test(D, 200, ex, 30000); s = summary(Rs); print(n, {k: v for k, v in s.items() if k != 'pct' and v}, 'support', s['pct']['support'][1], 'lie95', s['pct']['lie'][2])
            if n == 'as is':
                fail = [any(f(r) for f in FAIL.values()) for r in Rs]; X = [sample(int(r['i'])) for r in Rs]
                for k, g in dict(vest=lambda x: x[0]['vest'], mu=lambda x: x[0]['mu'], band=lambda x: x[0]['band'], sw=lambda x: x[0]['sw'], dE=lambda x: x[0]['dE'], speed=lambda x: x[1]['v'], sink_mm=lambda x: 1000*x[1]['sink'], mass=lambda x: x[0]['m']).items():
                    v = np.array([g(x) for x in X]); q = np.quantile(v, (.33, .67)); f = np.array(fail); print(f'   {k:8} fail% low/mid/high third:', *[round(100*f[m].mean()) for m in (v < q[0], (v >= q[0]) & (v < q[1]), v >= q[1])])
