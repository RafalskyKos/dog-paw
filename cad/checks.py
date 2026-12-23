"""Hand calculations at the design load (400 N + 30% back + 20% sideways). Not a substitute for a bench test."""
import math, sys
from leg import P, S, E, A, L, F, TIP, VERSION
N, lev, off, c, z0 = P["design_N"], P["lever"], -E[0], P["cant"], S[1]; F0, k0, sF, sk = P["band"]["F0"], P["band"]["k"], P["swing"]["F0"], P["swing"]["k"]
def rotp(p, o, d):
    t = math.radians(d); x, z = p[0]-o[0], p[1]-o[1]; return o[0]+x*math.cos(t)+z*math.sin(t), o[1]-x*math.sin(t)+z*math.cos(t)
def line(p, q, o): l = math.dist(p, q); return l, abs((p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0]))/l
l0, a0 = line(TIP, A, E); free = l0-F0/k0; mx = max(line(rotp(TIP, E, -d), A, E)[0] for d in range(0, int(P["flex_max"])+1))
print(f"{VERSION}: elbow band free {free:.0f} mm, standing {l0:.0f}, max {mx:.0f} ({mx/free:.1f}x); folds at {F0*a0/off:.0f} N vertical")
g0 = math.dist(L, F); gf = g0-sF/sk; gm = max(math.dist(rotp(L, S, d), F) for d in range(0, int(P["stop"][1])+1)); print(f"swing band free {gf:.0f} mm, standing {g0:.0f}, max {gm:.0f} ({gm/gf:.1f}x)")
Mb = .3*N*E[1]; Ml = N*c+.2*N*E[1]; Ms = .3*N*z0
s = dict(forearm_fore_aft=Mb/(19*(28**3-7**3)/12/14), forearm_lateral=Ml/((28-7)*19**2/6), extension_stop=Mb/(lev+1)/((lev-9)*19),
         swing_stop_on_tongue=Ms/16/(8*19), swing_stop_on_plates=Ms/16/(8*13), elbow_axle_on_plates=(N+Mb/(lev+1))/(8*13),
         tongue_root_bending=(N*(25+c)+.2*N*(P["S"][1]+30))/(58*19**2/6), swing_band_arm=300*(F[0]-10)/(19*22**2/6))
for n, v in s.items(): print(f"  {n}: {v:.1f} MPa, safety {40/v:.1f}{'   <-- WEAK' if 40/v < 1.5 else ''}")
sys.exit(any(40/v < 1.5 for v in s.values()))
