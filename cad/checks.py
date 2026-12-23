"""Hand calculations: elbow spring torque, stability, simple stresses. Not a substitute for a bench test."""
import math
from leg import P, S, E, A
L=P["lever"]
def tip(d):
    t=math.radians(d); return E[0]-L*math.cos(t), E[1]-L*math.sin(t)
def band(d):
    x,z=tip(d); l=math.hypot(A[0]-x,A[1]-z)
    ux,uz=(A[0]-x)/l,(A[1]-z)/l; rx,rz=x-E[0],z-E[1]
    return l, abs(rx*uz-rz*ux)
L0=band(0)[0]; F0,k=80.0,3.0   # both sides together: N preload, N/mm
print("flex  band_len  arm_mm  torque_Nm")
for d in (0,15,30,45,60,75,90,100):
    l,a=band(d); print(f"{d:4} {l:8.1f} {a:7.1f} {(F0+k*(l-L0))*a/1000:8.2f}")
T0=F0*band(0)[1]/1000
print("\nMax forward push (as share of load) before the elbow folds, foot under shoulder:")
for N in (40,80,140): 
    # flex moment = push*h - N*offset - spring
    print(f"  load {N} N: {(T0*1000+N*E[0])/E[1]/N:.2f}")
N=P["design_N"]; M=0.3*N*E[1]
print(f"\nDesign load {N:.0f} N + 30% sideways/backward: elbow moment {M/1000:.1f} Nm")
Z=19*(28**3-6**3)/12/14; print(f"forearm fore-aft bending {M/Z:.1f} MPa")
Zl=(28-6)*19**2/6; print(f"forearm lateral bending {M*0.6/Zl:.1f} MPa (at z~80)")
print(f"extension stop: {M/22:.0f} N, {M/22/(11*19):.1f} MPa")
Ms=0.3*N*S[1]; print(f"mount/vest moment {Ms/1000:.1f} Nm; lock pin force {Ms/15:.0f} N, bearing on link {Ms/15/(8*17):.0f} MPa, on cheeks {Ms/15/(8*12):.0f} MPa")
