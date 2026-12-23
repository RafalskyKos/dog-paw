"""Hand calculations at the design load (400 N + 30% back + 20% sideways). Not a substitute for a bench test."""
import math
from leg import P, S, E, A, L, F
N, lev, off, c, z0 = P["design_N"], P["lever"], -E[0], P["cant"], S[1]
def rotp(p, o, d):
    t = math.radians(d); x, z = p[0]-o[0], p[1]-o[1]; return o[0]+x*math.cos(t)+z*math.sin(t), o[1]-x*math.sin(t)+z*math.cos(t)
def line(p, q, o): l = math.dist(p, q); return l, abs((p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0]))/l
print("elbow band (60 N standing, 2.6 N/mm): flex, length, torque Nm")
l0 = line((E[0]-lev, E[1]), A, E)[0]
for d in (0, 20, 40, 60, 75, 85):
    l, a = line(rotp((E[0]-lev, E[1]), E, -d), A, E); print(f"  {d:3} {l:5.1f} {(60+2.6*(l-l0))*a/1000:5.2f}")
print(f"  free length {l0-60/2.6:.0f} mm; vertical load that starts folding: {60*line((E[0]-lev,E[1]),A,E)[1]/off:.0f} N")
print("swing band: angle, length, arm, torque with fitted k, target torque 5.9*(a+14deg)")
free = line(rotp(L, S, -14), F, S)[0]; arm0 = line(L, F, S)[1]
k = 5.9*math.radians(14)/(arm0/1000)/(line(L, F, S)[0]-free)
for d in (-14, 0, 15, 30, 46, 58):
    l, a = line(rotp(L, S, d), F, S); print(f"  {d:3} {l:5.1f} {a:5.1f} {k*(l-free)*a/1000:5.2f} {5.9*math.radians(d+14):5.2f}")
print(f"  k {k:.1f} N/mm total, free length {free:.0f} mm, stretch at stop {(line(rotp(L,S,58),F,S)[0]/free-1)*100:.0f}%")
Mb = .3*N*E[1]; Ml = N*c+.2*N*E[1]; Ms = .3*N*z0
s = dict(forearm_fore_aft=Mb/(19*(28**3-7**3)/12/14), forearm_lateral=Ml/((28-7)*19**2/6), extension_stop=Mb/22/(11*19),
         swing_stop_on_tongue=Ms/16/(8*19), swing_stop_on_plates=Ms/16/(8*13), elbow_axle_on_plates=(N+Mb/22)/(8*13),
         tongue_root_bending=(N*(25+c)+.2*N*(P["S"][1]+30))/(58*19**2/6), swing_band_arm=300*45/(19*22**2/6))
for n, v in s.items(): print(f"  {n}: {v:.1f} MPa, safety {40/v:.1f}{'   <-- WEAK' if 40/v < 1.5 else ''}")
