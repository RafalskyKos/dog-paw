"""Search for a lighter TPU foot: same spring, same strain, same grip outline, less plastic. The outline that rolls on the floor stays as it is.
usage: foot_shape.py v0.17 [-g 90]   prints the lightest shape for several widths"""
from foot_fe import *
import cma, os
from scipy import ndimage as nd
from concurrent.futures import ProcessPoolExecutor
D = json.loads((R/f'designs/{sys.argv[1] if len(sys.argv) > 1 else "v0.17"}.json').read_text()); X0 = D['foot_x']
LO = np.array([44, 48, 20, 3, -28, 0, 5, 4, -30, 0, 20, 4, -20, 10, 0, -20, 10, 0.]); HI = np.array([53, 65, 36, 14, -4, 40, 20, 12, 0, 34, 38, 12, 34, 40, 6, 34, 40, 6.])
def shape(x, w):
    """front top x; toe x, z; back x; slot 1: x0, x1, z0, height; slot 2 the same; two round holes x, z, r"""
    s = [list(p) for p in D['sole']]; s[2] = [x[0], 45]; s[3] = [x[1], x[2]]; s[11] = [x[3], 40]; q = {**D, 'sole': s, 'foot_w': w}
    q['slots'] = [[x[4], x[5], x[6], x[6]+x[7]], [x[8], x[9], x[10], min(x[10]+x[11], 38.)]]; q['holes'] = [h for h in (list(x[12:15]), list(x[15:18])) if h[2] > 1.5]; return q
def mask(q, h=.5):
    P = [(p[0]-X0, p[1]) for p in q['sole']]; xs = np.arange(-30, 40, h)+h/2; zs = np.arange(0, 66, h)+h/2; X, Z = np.meshgrid(xs, zs, indexing='ij'); full = inside(P, X, Z); m = full.copy()
    for x, z, r in q['holes']: m &= (X-x)**2+(Z-z)**2 > r*r
    for x0, x1, z0, z1 in q['slots']: r = (z1-z0)/2; m &= np.hypot(X-np.clip(X, x0+r, max(x1-r, x0+r)), Z-(z0+z1)/2) > r
    must = full & ((Z < 4.5) | ((abs(X) < 16) & (Z > 38))); lost = (must & ~m).sum()
    k = int(3.2/h/2); yy, xx = np.ogrid[-k:k+1, -k:k+1]; pad = np.pad(m, 8); thin = (pad & ~nd.binary_opening(pad, xx**2+yy**2 <= k*k)).sum(); parts = nd.label(m)[1]; return lost, thin, parts
def look(q):
    r = {}
    for t in (0., 12., -12.): r[t] = stiffness(q, tilt=t)
    return r[0.][0], stiffness(q, shear=True)[0], max(v[1]*100/v[0] for v in r.values()), r[0.][2]
def cost(a):
    x, w, B = a; q = shape(x, w); lost, thin, parts = mask(q)
    if parts != 1 or q['slots'][0][1]-q['slots'][0][0] < 6 or q['slots'][1][1]-q['slots'][1][0] < 6: return 900.+lost
    try: k, kx, e, g = look(q)
    except Exception: return 999.
    if not np.isfinite(k) or k < 1: return 800.
    return g+.5*lost+.15*max(thin-25, 0)+25*max(abs(k/B[0]-1)-.03, 0)*10+200*max(.9-kx/B[1], 0)+300*max(e/B[2]-1.03, 0)
def hunt(a):
    w, seed, B, n = a; x0 = np.array([52, 64, 28, 4, -18, 60-22, 9.25, 8.5, -30, 15, 26.25, 8.5, 20, 20, 1, -15, 20, 1.]); x0 = np.clip(x0, LO+.01, HI-.01); es = cma.CMAEvolutionStrategy((x0-LO)/(HI-LO), .12, dict(bounds=[0, 1], popsize=14, seed=seed+1, verbose=-9)); best = (9e9, None)
    for _ in range(n):
        U = es.ask(); c = [cost((LO+np.array(u)*(HI-LO), w, B)) for u in U]; es.tell(U, c); i = int(np.argmin(c)); best = min(best, (c[i], (LO+np.array(U[i])*(HI-LO)).tolist()), key=lambda z: z[0])
    return w, seed, best
if __name__ == '__main__':
    a = sys.argv; n = int(a[a.index('-g')+1]) if '-g' in a else 90; B = look(D); print('now: spring %.1f, fore-aft %.1f N/mm, worst strain at 100 N %.3f, %d g' % B, flush=True)
    with ProcessPoolExecutor(9) as ex:
        out = list(ex.map(hunt, [(w, s, B, n) for w in (44., 38., 32.) for s in range(3)]))
    for w, s, (c, x) in out: q = shape(x, w); print(f'width {w:.0f} try {s}: cost {c:.1f} | spring %.1f, fore-aft %.1f, strain %.3f, %d g' % look(q), '| lost, thin, parts', mask(q), flush=True)
    (R/'out/scratch').mkdir(parents=True, exist_ok=True); (R/'out/scratch/feet.json').write_text(json.dumps([[w, s, c, {k: shape(x, w)[k] for k in ('sole', 'slots', 'holes', 'foot_w')}] for w, s, (c, x) in out]))
