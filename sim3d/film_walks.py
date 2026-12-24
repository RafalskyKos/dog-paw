"""The same moment for several ways of walking, one under another. usage: film_walks.py out.mp4 list.json   list: [["caption", "sound"|"none"|"v0.17", [walk numbers], speed m/s]]"""
from film import *
from gait_check import args, L4, rollout, design, metrics
def shot(cap, v, x, speed=.6, fps=25, slow=2, T=6., t0=2., size=(960, 400)):
    D = None if v in ('sound', 'none') else design(v); legs = L4 if v == 'sound' else ('FL', 'HL', 'HR'); k = args(x)
    if v == 'sound': k['phase']['FR'] = x[13] % 1; k['home']['FR'] = (x[5], -x[6])
    r = rollout(D, legs=legs, T=T, v=speed, ref=dict(roll=float(x[12])), dz=float(x[11]), film=fps*slow, **k); me = metrics(r, 2.); m = r['m']; d = mujoco.MjData(m); rn = mujoco.Renderer(m, size[1], size[0]); cam = mujoco.MjvCamera(); o = mujoco.MjvOption(); o.geomgroup[3] = 0; L = r['log'].copy(); L[:, 1:9] = B.smooth(L[:, 1:9], 30); out = []
    bars = [('левая передняя', 1, BAR[0][2]), ('правая передняя', 2, BAR[0][2]), ('задняя левая', 3, BAR[2][2]), ('задняя правая', 4, BAR[2][2])] if v == 'sound' else BAR if D else (BAR[0], *BAR[2:]); step = round(1/(fps*slow)/m.opt.timestep)
    for i, q in list(enumerate(r['frames']))[int(t0*fps*slow):]:
        d.qpos[:] = q; mujoco.mj_forward(m, d); cam.lookat[:] = [q[0]-.03, q[1], .19]; cam.distance = .95; cam.azimuth = 100; cam.elevation = -6; rn.update_scene(d, cam, o); im = Image.fromarray(rn.render()); w = ImageDraw.Draw(im); w.text((16, 10), cap, fill=(20, 20, 20), font=fnt(24)); w.text((16, 40), f"замедлено в {slow} раза; корпус вверх-вниз {me['bob']:.0f} мм", fill=(70, 70, 70), font=fnt(16)); l = L[min(i*step, len(L)-1)]
        for j, (t, c, col) in enumerate(bars): y = 14+j*24; w.text((size[0]-388, y), t, fill=(20, 20, 20), font=fnt(16)); w.rectangle((size[0]-230, y+2, size[0]-230+min(l[c], 1.8)*115, y+16), fill=col)
        z = size[0]-115; w.line((z, 8, z, 110), fill=(200, 30, 30), width=1); w.text((z-24, 111), 'вес тела', fill=(200, 30, 30), font=fnt(13)); out.append(np.asarray(im))
    print(cap, 'fell', r['fell'], 'bob %.0f' % me['bob'], len(out), flush=True); return out
if __name__ == '__main__':
    F = [shot(*c) for c in json.loads(Path(sys.argv[2]).read_text())]; n = min(map(len, F)); A = [np.vstack([f[i] for f in F]) for i in range(n)]; h, w = A[0].shape[:2]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', '25', '-i', '-', '-pix_fmt', 'yuv420p', '-crf', '22', sys.argv[1]], stdin=subprocess.PIPE); [p.stdin.write(a.tobytes()) for a in A]; p.stdin.close(); p.wait(); print('done', p.returncode)
