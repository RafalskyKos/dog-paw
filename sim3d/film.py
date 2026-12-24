"""Physics on video, nothing drawn by hand: film.py out.mp4 scene v0.10 [none ...]     several versions go one under another.
Bars show the load on every leg right now, in body weights. Also saves a 6-frame picture next to the video."""
import sys, json, subprocess
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R/'bench'), str(R/'sim3d'), str(R/'cad')]
import bench as B, numpy as np, mujoco
from PIL import Image, ImageDraw, ImageFont
FONT = next((f for f in ('/System/Library/Fonts/Supplemental/Arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if Path(f).exists()), None)
fnt = lambda s: ImageFont.truetype(FONT, s) if FONT else ImageFont.load_default(s)
BAR = (('здоровая передняя', 1, (70, 120, 190)), ('протез', 7, (235, 125, 20)), ('задняя левая', 2, (150, 155, 165)), ('задняя правая', 3, (150, 155, 165)))
def film(v, name, fps=25, slow=2, dog=0, size=(960, 540)):
    D = None if v == 'none' else B.design(v); f = R/f'bench/results_v{B.VERSION}'; g = lambda n: json.loads((f/f'{n}.json').read_text())['gaits'][dog]; box = {}; old = B.rollout
    def grab(*a, **k): box['r'] = old(*a, film=fps*slow, **k); return box['r']
    B.rollout = grab; m_ = B.scene((D, g(v), g('none'), next(s for s in B.scenes(dog*200) if s[0] == name))); B.rollout = old; r = box['r']; m = r['m']; d = mujoco.MjData(m); rn = mujoco.Renderer(m, size[1], size[0]); cam = mujoco.MjvCamera(); o = mujoco.MjvOption(); o.geomgroup[3] = 0; L = r['log'].copy(); L[:, 1:9] = B.smooth(L[:, 1:9], 30); out = []
    for i, q in enumerate(r['frames']):
        d.qpos[:] = q; mujoco.mj_forward(m, d); cam.lookat[:] = [q[0]-.03, q[1], .17]; cam.distance = 1.0; cam.azimuth = 115; cam.elevation = -9; rn.update_scene(d, cam, o); im = Image.fromarray(rn.render()); w = ImageDraw.Draw(im); w.text((16, 12), 'Без протеза' if v == 'none' else f'С протезом {v}', fill=(20, 20, 20), font=fnt(26)); w.text((16, 44), f'замедлено в {slow} раза, модель', fill=(70, 70, 70), font=fnt(16)); l = L[min(i*int(1/(fps*slow)/m.opt.timestep), len(L)-1)]
        for j, (t, c, col) in enumerate(BAR if D else (BAR[0], *BAR[2:])): y = 16+j*26; w.text((size[0]-388, y), t, fill=(20, 20, 20), font=fnt(16)); w.rectangle((size[0]-230, y+2, size[0]-230+min(l[c], 1.8)*115, y+17), fill=col)
        x = size[0]-230+115; w.line((x, 10, x, 16+4*26), fill=(200, 30, 30), width=1); w.text((x-24, 118), 'вес тела', fill=(200, 30, 30), font=fnt(13)); out.append(np.asarray(im))
    return out, m_
if __name__ == '__main__':
    out, name, *V = sys.argv[1:]; dog = int(V.pop(V.index('-dog')+1)) if '-dog' in V else 0; V = [v for v in V if v != '-dog']; F = [film(v, name, dog=dog) for v in V]; n = max(len(f) for f, _ in F); F2 = [f+[f[-1]]*(n-len(f)) for f, _ in F]; H = sum(f[0].shape[0] for f in F2); W = F2[0][0].shape[1]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '25', '-i', '-', '-pix_fmt', 'yuv420p', '-crf', '22', out], stdin=subprocess.PIPE); A = [np.vstack(z) for z in zip(*F2)]; [p.stdin.write(a.tobytes()) for a in A]; p.stdin.close(); p.wait(); print(n, 'frames', [m.get('fell') for _, m in F])
    k = np.linspace(n*.5, n*.75, 6).astype(int); w = [np.asarray(Image.fromarray(A[i]).resize((W//2, H//2))) for i in k]; Image.fromarray(np.vstack([np.hstack(w[j:j+3]) for j in (0, 3)])).save(out.replace('.mp4', '.png'))
