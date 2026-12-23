"""Leg jams against the backward shoulder stop when the dog lies straight down. How far back must it swing, and which band helps?"""
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from robust import V03, one
def cell(a):
    p, i = a; return one((p, i))
if __name__ == '__main__':
    V = [(sb, F, ks) for sb in (46, 58, 70, 85) for F, ks in ((60, 5.9), (45, 5.9))] + [(70, 60, 4.), (70, 60, 8.)]
    N = 36
    with ProcessPoolExecutor(8) as ex:
        R = list(ex.map(cell, [(dict(V03, stop_back=s, F0=F, ks=k), i) for s, F, k in V for i in range(N)], chunksize=3))
    for j, v in enumerate(V):
        r = R[j*N:(j+1)*N]; g = lambda k: np.percentile([x[k] for x in r], (50, 95)).round(2)
        print('stop %d band %d swing %.1f' % v, 'lie_peak', g('lie_peak'), 'over 1 BW', sum(x['lie_peak'] > 1 for x in r), 'buckled', sum(x['buckle'] > 10 for x in r), 'rest', g('rest'), 'flex', min(x['lie_flex'] for x in r).round(), 'impulse', g('impulse')[0], 'not straight', sum(x['up_flex'] > 5 for x in r), flush=True)
