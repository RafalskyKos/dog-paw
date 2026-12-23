"""Hand calculations at the design load. Not a substitute for a bench test."""
import math
from leg import P, S, E, A
N, L, off, c = P["design_N"], P["lever"], -E[0], P["cant"]
def band(d, F0=50., k=2.):
    t = math.radians(d); x, z = E[0]-L*math.cos(t), E[1]-L*math.sin(t); l = math.hypot(A[0]-x, A[1]-z)
    arm = abs((x-E[0])*(A[1]-z)-(z-E[1])*(A[0]-x))/l; return l, arm, (F0+k*(l-math.hypot(A[0]-E[0]+L, A[1]-E[1])))*arm/1000
print("flex len arm torque hold_N(vertical load the elbow holds)")
for d in (0, 10, 20, 40, 60, 80, 90):
    l, a, T = band(d); t = math.radians(d); th = math.atan2(off, E[1]); lev = E[1]*125*math.sin(t+th+math.atan2(off, 125))/math.sqrt(E[1]**2+125**2-2*E[1]*125*math.cos(math.pi-(t+th+math.atan2(off, 125))))
    print(f"{d:3} {l:6.1f} {a:5.1f} {T:5.2f} {T*1000/lev:6.0f}")
print("Design load %.0f N, plus 30%% back and 20%% sideways" % N)
Mb = .3*N*E[1]; Ml = N*c+.2*N*E[1]
s = dict(forearm_fore_aft=Mb/(19*(28**3-7**3)/12/14), forearm_lateral=Ml/((28-7)*19**2/6), extension_stop=Mb/20/(9*19),
         swing_stop_pin_on_link=.3*N*S[1]/15/(8*17), swing_stop_pin_on_cheeks=.3*N*S[1]/15/(8*12), elbow_axle_on_clevis=(N+Mb/20)/(8*13))
for k, v in s.items(): print(f"  {k}: {v:.1f} MPa, safety {40/v:.1f} vs 40 MPa PETG")
print(f"  roll moment on vest at 60 N walking load: {60*(86-c)/1000:.1f} Nm (v0.1: {60*100/1000:.1f})")
