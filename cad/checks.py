"""Hand calculations at the design load (400 N + 30% back + 20% sideways). Not a substitute for a bench test."""
import math, sys
from leg import P, S, E, A, L, F, TIP, VERSION
N, lev, off, c, z0 = P["design_N"], P["lever"], P.get("foot_x", 0)-E[0], P["cant"], S[1]; F0, k0, sF, sk = P["band"]["F0"], P["band"]["k"], P["swing"]["F0"], P["swing"]["k"]
def rotp(p, o, d):
    t = math.radians(d); x, z = p[0]-o[0], p[1]-o[1]; return o[0]+x*math.cos(t)+z*math.sin(t), o[1]-x*math.sin(t)+z*math.cos(t)
def line(p, q, o): l = math.dist(p, q); return l, abs((p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0]))/l
B = P.get("biceps"); A = B or A; l0, a0 = line(TIP, A, E); free = l0-F0/k0; mx = max(line(rotp(TIP, E, -d), A, E)[0] for d in range(0, int(P["flex_max"])+1)); Mk = 0
if B:                                                                         # band to the fixed crank: its length depends on both joints, and it twists the axle
    for h in range(int(P["stop"][0]), int(P["stop"][1])+1, 2):
        for d in range(0, int(P["flex_max"])+1, 5): l, a = line(B, rotp(rotp(TIP, E, -d), S, h), S); mx = max(mx, l); Mk = max(Mk, max(0, k0*(l-free))*a)
    u = lambda h, d: .5*k0*max(0, math.dist(B, rotp(rotp(TIP, E, -d), S, h))-free)**2; back = min((u(h, P["flex_max"]+.5)-u(h, P["flex_max"]-.5))/math.radians(1)/1000 for h in range(int(P["stop"][0]), 1, 2)); print(f"fully folded, leg forward: band opens the elbow with {back:.2f} N m at least (negative: may stay folded)")
    print(f"band twists the shoulder axle by {Mk/1000:.1f} N m at most")
print(f"{VERSION}: elbow band free {free:.0f} mm, standing {l0:.0f}, max {mx:.0f} ({mx/free:.1f}x); folds at {F0*a0/off:.0f} N vertical")
g0 = math.dist(L, F); gf = g0-sF/sk; gm = max(math.dist(rotp(L, S, d), F) for d in range(0, int(P["stop"][1])+1)); print(f"swing band free {gf:.0f} mm, standing {g0:.0f}, max {gm:.0f} ({gm/gf:.1f}x)")
Mb = .3*N*E[1]; Ml = N*c+.2*N*E[1]; Ms = .3*N*z0
s = dict(forearm_fore_aft=Mb/(19*(28**3-7**3)/12/14), forearm_lateral=Ml/((28-7)*19**2/6), extension_stop=Mb/(lev+1)/((lev-9)*19),
         swing_stop_on_tongue=Ms/16/(8*19), swing_stop_on_plates=Ms/16/(8*13), elbow_axle_on_plates=(N+Mb/(lev+1))/(8*13),
         tongue_root_bending=(N*(25+c)+.2*N*(P["S"][1]+30))/(58*19**2/6), swing_band_arm=300*(F[0]-10)/(19*22**2/6))
ALU = 240.                                                                   # 6061-T6 yield, MPa
if B: s.update(fold_stop_bar=.6*137*E[1]*math.sin(math.radians(P['flex_max']))/24*26.5/4/(math.pi*6**3/4), axle_flats_in_mount=Mk/(2*19.2*4**2/3), axle_flats_in_crank=Mk/2/(2*4*4**2/3), crank_bending=Mk/2/(4*10**2/6))
def section_stress():
    """real forearm cross-sections with slot and groove; compression + both bendings at once, worst direction of push. (MPa, z)"""
    from leg import forearm, box
    f = forearm(); X, h, worst = P.get("foot_x", 0), .2, (0, 0)
    for z in range(96, int(E[1])-18, 3):
        cut = f.intersect(box(-90, 90, -40, 90, z, z+h)).combine().val(); V = cut.Volume(); o = cut.Center(); I = type(cut).matrixOfInertia(cut); sxy = -I[0][1]/h
        syy = (I[0][0]-V*h*h/12)/h; sxx = (I[1][1]-V*h*h/12)/h; det = sxx*syy-sxy**2      # second moments of area
        for sx in (-1, 1):
            for sy in (-1, 1):
                mx, my = N*(X-o.x)+sx*.3*N*z, N*(c-o.y)+sy*.2*N*z                                                                                     # moment = integral of stress*x, stress*y
                a, b = (mx*syy-my*sxy)/det, (my*sxx-mx*sxy)/det
                worst = max(worst, max((abs(a*(v.X-o.x)+b*(v.Y-o.y))+N/(V/h), z) for v in cut.Vertices()))
    return worst
sig, zw = section_stress(); s["forearm_real_section"] = sig; print(f"  weakest real forearm section at z={zw} mm")
import json; from pathlib import Path; MATS = json.loads((Path(__file__).resolve().parent.parent/'materials.json').read_text()); mt = P.get('material', {})
PART = dict(fold_stop_bar='upper', axle_flats_in_mount='mount', swing_stop_on_tongue='mount', tongue_root_bending='mount', swing_band_arm='mount', swing_stop_on_plates='upper', elbow_axle_on_plates='upper')
def limit(n):
    if 'crank' in n: return ALU
    q = PART.get(n, 'forearm'); m = MATS[mt.get(q, 'PETG-HF')]; return m['wet']*m['z' if q == 'mount' else 'xy']      # damp plastic; the mount is judged across its layers, the weak way
bad = [n for n, v in s.items() if limit(n)/v < 1.5]
for n, v in s.items(): print(f"  {n}: {v:.1f} of {limit(n):.0f} MPa, safety {limit(n)/v:.1f}{'   <-- WEAK' if n in bad else ''}")
sys.exit(bool(bad))
