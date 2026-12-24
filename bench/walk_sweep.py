"""Quick walk test of variants with every known walk. usage: walk_sweep.py v0.17 variants.json (same file as for lie_sweep.py)"""

from explore import *
import json
def go(a): n,D,x,h=a; return n,ad.hard((D,x,ad.HARD[h],5.))
if __name__=='__main__':
    D=design(sys.argv[1]); vest_stiffness(D); V={'base':{},**json.load(open(sys.argv[2]))}
    G=json.loads((R/'bench/gaits.json').read_text()); J=[(n,apply(D,c),np.array(x),h) for n,c in V.items() for x in G for h in (0,1,2)]
    with ProcessPoolExecutor(8) as ex: O=list(ex.map(go,J,chunksize=4))
    for n in V:
        q=[r for k,r in O if k==n]; e=np.array([s for s,_ in q]).reshape(-1,3).mean(1); o=np.argsort(e)[:3]; M=[q[3*i+h][1] for i in o for h in range(3) if 'FL' in q[3*i+h][1]]
        print(n.ljust(14),'best effort',e[o].round(2),'gaits',o,'FL %.2f/%.2f P %.2f/%.2f drag %.3f v/ref %.2f roll %.1f bob %.0f side %.2f fold %.1f'%tuple(np.mean([[m['FL']['peak'],m['FL']['mean'],m['pros']['peak'],m['pros']['mean'],m['pros']['drag'],m['v']/m['v_ref'],m['roll'],m['bob'],m['pros']['side'],m['fold']] for m in M],0)),flush=True)
