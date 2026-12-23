"""Final exam on conditions never used for tuning. usage: fresh.py START N v0.8 v0.9"""
import sys
from robust import *
if __name__ == '__main__':
    st, n = int(sys.argv[1]), int(sys.argv[2])
    with ProcessPoolExecutor(8) as ex:
        for v in sys.argv[3:]: r = test(design(v), n, ex, st); s = summary(r); p = s.pop('pct'); print(v, s, '\n   ', p, '\n    pressure over 1:', sorted(round(x['lie'], 2) for x in r if x['lie'] > 1)[-8:], flush=True)
