"""Does the leg unfold after the dog gets up? usage: unfold.py v0.13 v0.17"""
from lie_test import *
def go(a):
    D,x,xn,s,tag,tr=a; box={}; old=bench.rollout
    def keep(*p,**k): box['r']=old(*p,**k); return box['r']
    bench.rollout=keep; m=bench.scene((D,x,xn,s)); bench.rollout=old; L=box['r']['log']; F=smooth(L[:,1:9]); n=len(L); q=slice(int(n*.96),n)
    return bool(m['fell']),L[q,26].mean(),L[q,25].mean(),F[q,6].mean(),L[:,26].min(),L[-1,0],L[::50,26]
if __name__=='__main__':
    for v in sys.argv[1:]:
        J=[(design(v),*j[1:]) for j in jobs('v0.14',{})]; vest_stiffness(J[0][0])
        with ProcessPoolExecutor(8) as ex: A=[r for r in ex.map(go,J) if not r[0]]
        e=np.array([-r[1] for r in A]); print(v,'ends standing:',len(A),'| elbow still folded >40 deg at the end:',(e>40).sum(),'| >15:',(e>15).sum(),'| prosthesis load at end mean %.2f, zero load in %d'%(np.mean([r[3] for r in A]),sum(r[3]<.02 for r in A)),'| scene length',A[0][5])
        print('   typical elbow over time',(-A[1][6][::4]).round(),'\n  ',(-A[9][6][::4]).round())
