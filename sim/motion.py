"""Writes sim/motion.json for the animation. usage: motion.py v0.8"""
import sys
from legsim import *
D = design(sys.argv[1]); s = 40; _, w = walk(D, v=.6, P=.6); _, u = liedown(D, {}, back=.03)
c = lambda o: [[round(float(x), 3) for x in r[:4]] for r in o[::s]]
(R/'sim/motion.json').write_text(json.dumps(dict(design=sys.argv[1], v=.6, chest=CHEST(D), walk=c(w), updown=c(u)))); print(len(w[::s]), len(u[::s]))
