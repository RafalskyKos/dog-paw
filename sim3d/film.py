"""Watch a scene: film.py v0.10|none scene_name out.mp4   (uses the gait saved by bench). Physics frames, nothing drawn by hand."""
import sys, json, subprocess
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R/'bench'), str(R/'sim3d'), str(R/'cad')]
import bench as B, numpy as np, mujoco
def film(v, name, out, fps=25, slow=2, seed=0, size=(960, 540), side=-1):
    D = None if v == 'none' else B.design(v); f = R/f'bench/results_v{B.VERSION}'; x = json.loads((f/f'{v}.json').read_text())['gait']; xn = json.loads((f/'none.json').read_text())['gait']; box = {}; old = B.rollout
    def grab(*a, **k): box['r'] = old(*a, film=fps*slow, **k); return box['r']
    B.rollout = grab; m_ = B.scene((D, x, xn, next(s for s in B.scenes(seed*1000) if s[0] == name))); B.rollout = old; r = box['r']; m = r['m']; d = mujoco.MjData(m); rn = mujoco.Renderer(m, size[1], size[0]); cam = mujoco.MjvCamera(); o = mujoco.MjvOption(); o.geomgroup[3] = 0
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-', '-pix_fmt', 'yuv420p', '-crf', '21', out], stdin=subprocess.PIPE); imgs = []
    for q in r['frames']:
        d.qpos[:] = q; mujoco.mj_forward(m, d); cam.lookat[:] = [q[0]-.03, q[1], .19]; cam.distance = 1.05; cam.azimuth = 90*side*-1 + (0 if side > 0 else 0)+25; cam.elevation = -12; rn.update_scene(d, cam, o); im = rn.render(); p.stdin.write(im.tobytes()); imgs.append(im)
    p.stdin.close(); p.wait(); return imgs, m_
if __name__ == '__main__':
    imgs, m = film(*sys.argv[1:4]); print(len(imgs), 'frames', m.get('fell')); 
    from PIL import Image; k = np.linspace(len(imgs)*.45, len(imgs)-1, 9).astype(int); w = [np.asarray(Image.fromarray(imgs[i]).resize((640, 360))) for i in k]; Image.fromarray(np.vstack([np.hstack(w[j:j+3]) for j in (0, 3, 6)])).save(sys.argv[3].replace('.mp4', '.png'))
