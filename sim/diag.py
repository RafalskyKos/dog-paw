"""Which part touches the floor while lying? usage: diag.py v0.4 [back_m]"""
import sys
from legsim import *
def pts(D):
    S, E = D['S'], D['E']; c = lambda p, r: [(p[0]+r*math.cos(t/6), p[1]+r*math.sin(t/6)) for t in range(38)]
    return dict(block=(0, D['block']), elbow=(0, c(E, D['elbow_r'])), lever=(1, c((E[0]-D['lever'], E[1]), 7)), foot=(1, D['sole']))
def rot(p, o, d): t = math.radians(d); x, z = p[0]-o[0], p[1]-o[1]; return o[0]+x*math.cos(t)+z*math.sin(t), o[1]-x*math.sin(t)+z*math.cos(t)
def low(D, sh, fl, dz):
    r = {}
    for n, (k, P) in pts(D).items():
        r[n] = round(min(rot(rot(p, D['E'], -fl) if k else p, D['S'], sh)[1] for p in P)+dz, 1)
    return r
if __name__ == '__main__':
    D = design(sys.argv[1]); back = float(sys.argv[2]) if len(sys.argv) > 2 else 0.; r, o = liedown(D, {}, back=back); print({k: round(float(v), 2) for k, v in r.items()}, 'chest drop', CHEST(D))
    for t in (.2, .6, .7, .8, .9, 1.0, 1.1, 1.2, 1.4, 1.75):
        x = o[int(t/.0005)-1]; a, _ = seg(t, .2, 1.2); dz = -1000*CHEST(D)*a; print(t, 'sh %.0f fl %.0f load %.2f' % (x[1], x[2], x[3]/BW), low(D, x[1], x[2], dz+x[5]/8))
