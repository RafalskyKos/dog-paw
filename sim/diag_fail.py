"""What happens in the worst lie-down cases, and in which conditions. usage: diag_fail.py v0.8"""
import sys
from robust import *
def lie(a):
    D, i = a; q, _, how = sample(i); r, o = liedown(D, q, **how); k = o[:, 3].argmax(); return i, r['lie'], *o[k, :3], o[:, 2].max(), o[:, 1].min(), o[:, 1].max(), o[k, 5]
if __name__ == '__main__':
    D = design(sys.argv[1])
    with ProcessPoolExecutor(8) as ex: A = list(ex.map(lie, [(D, i) for i in range(50000, 50600)], chunksize=8))
    X = np.array([[*sample(a[0])[0].values(), *sample(a[0])[2].values()] for a in A]); names = [*sample(0)[0], *sample(0)[2]]; bad = np.array([a[1] > 1 for a in A])
    for j, n in enumerate(names): print(f'{n:6} bad {np.percentile(X[bad, j], (0, 50, 100)).round(2)}  good {np.percentile(X[~bad, j], (0, 50, 100)).round(2)}')
    print('id lie t shoulder flex | flexmax shmin shmax vestN')
    for a in sorted(A, key=lambda a: -a[1])[:14]: print(a[0], *np.round(a[1:], 2), {k: round(v, 2) for k, v in sample(a[0])[0].items() if k in ('mu', 'vest', 'dE', 'band', 'foot')}, 'back', round(sample(a[0])[2]['back'], 3))
    print('stop', D['stop'], 'flex_max', D['flex_max'], 'flex_limit', flex_limit(D))
