"""What is the lie-down peak: an impact or lasting pressure? Prints when it happens and for how long load stays above 1 body weight."""
import walk as w, numpy as np
from walk import *
from robust import V03
src = w.xml
for k in (8000, 20000):
    w.xml = lambda p, k=k: src(p).replace('stiffness="8000" damping="60"', f'stiffness="{k}" damping="{60*(k/8000)**.5:.0f}"')
    for back in (0, .03, .06):
        for sh in (True, False):
            if not sh: continue
            def tr(t, back=back):
                q = min(max((t-.2)/1.2, 0), 1); e = q*q*(3-2*q); de = 6*q*(1-q)/1.2 if 0 < q < 1 else 0
                return -back*e, -back*de, 0, -CHEST*e, -CHEST*de, 0
            o = run(V03, tr, 1.7); i = o[:, 3].argmax(); hi = (o[:, 3] > BW)
            print(f"vest {k/1000:.0f} back {back*1000:.0f}: peak {o[i,3]/BW:.2f} BW at t={o[i,0]:.2f}s shoulder {o[i,1]:.0f} elbow {o[i,2]:.0f}; above 1 BW {hi.sum()*.5:.0f} ms; max of 20 ms average {np.convolve(o[:,3],np.ones(40)/40,'valid').max()/BW:.2f}")
