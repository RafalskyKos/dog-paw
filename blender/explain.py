"""blender -b out/sprite_leg.blend -P blender/explain.py -- START END [preview]  Prosthesis angles and load come from sim/motion.json; the dog's own legs are only illustrated."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector, Matrix
R=Path(__file__).resolve().parent.parent; K=.01
a=sys.argv[sys.argv.index('--')+1:]; F0,F1=int(a[0]),int(a[1]); step=int(a[2]) if len(a)>2 else 1
sc=bpy.context.scene; O=bpy.data.objects; root,sh,el=O['BODY'],O['SHOULDER'],O['ELBOW']
el.animation_data_clear(); base=root.location.copy()
def piv(n,p):
    e=bpy.data.objects.new(n,None); sc.collection.objects.link(e); e.parent=root; e.location=Vector(p)*K-base; bpy.context.view_layer.update(); return e
def attach(names,p):
    for n in names: o=O[n]; mw=o.matrix_world.copy(); o.parent=p; o.matrix_parent_inverse=p.matrix_world.inverted(); o.matrix_basis=p.matrix_world.inverted()@p.matrix_world@o.matrix_basis
sc.frame_set(1); el.rotation_euler.y=0; bpy.context.view_layer.update()
legs=[]   # hind right, hind left, front left: (thigh pivot, shin pivot, phase)
for n,(t,s,f),hip,knee in (('hr',(9,10,11),(-300,46,255),(-318,46,165)),('hl',(12,13,14),(-300,142,255),(-318,142,165)),('fl',(15,16,17),(0,146,262),(0,146,175))):
    h=piv(n+'_hip',hip); k=bpy.data.objects.new(n+'_knee',None); sc.collection.objects.link(k); k.parent=h; k.location=(Vector(knee)-Vector(hip))*K; bpy.context.view_layer.update()
    attach([f'dog_{t:02}'],h); attach([f'dog_{s:02}',f'dog_{f:02}'],k); legs.append((n,h,k))
low=[O['forearm'],O['foot']]
MO=json.load(open(R/'sim/motion.json')); W,U=MO['walk'],MO['updown']; NW=len(W)
def ease(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*ease(t)
def cyc(p):   # p in 0..1 : stance 0-.6, swing .6-1 -> shoulder angle (+ = foot behind), knee flex
    if p<.6: return -18+36*p/.6, 0
    q=(p-.6)/.4; return 18-36*ease(q), 46*max(0,math.sin(math.pi*q))**.6
def smooth(q): q=max(0,min(1,q)); return q*q*(3-2*q)
def state(f):
    """caption, shoulder, elbow flexion, load/BW, walking phase or None, lying 0..1, trunk dz (m)"""
    if f<=NW:
        t,sh_,fl,N=W[f-1]; N/=137.3; ph=(t/.6+.3)%1
        c='ШАГ: лапа держит вес' if N>.03 else 'ПЕРЕНОС: резинка выносит лапу вперёд'
        return c,sh_,fl,N,ph,0,-.004-.010*math.cos(2*math.pi*t/.6)
    t,sh_,fl,N=U[min(f-NW,len(U))-1]; N/=137.3; ly=smooth((t-.2)/1.2)-smooth((t-1.8)/1.0)
    c='СТОИТ' if t<.2 else 'ЛОЖИТСЯ: локоть уступает и складывается' if t<1.4 else 'ЛЕЖИТ' if t<1.8 else 'ВСТАЁТ: лапа выпрямляется сама' if t<2.8 else 'СНОВА СТОИТ'
    return c,sh_,fl,N,None,ly,-MO['chest']*ly
cu=bpy.data.curves.new('cap','FONT'); cap=bpy.data.objects.new('cap',cu); sc.collection.objects.link(cap); cam=O['Cam']; cap.parent=cam
cu.size=.23; cu.align_x='CENTER'; cap.location=(0,2.2,-10)
m=bpy.data.materials.new('txt'); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.01,.01,.01,1); cu.materials.append(m)
g=bpy.data.materials.new('load'); g.use_nodes=True; b=next(x for x in g.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(1,.75,0,1); b.inputs['Emission Color'].default_value=(1,.7,0,1); b.inputs['Emission Strength'].default_value=1.5
def prim(op,**k): op(**k); o=bpy.context.object; o.data.materials.append(g); return o
shaft=prim(bpy.ops.mesh.primitive_cylinder_add,radius=.035,depth=1.3); head=prim(bpy.ops.mesh.primitive_cone_add,radius1=.12,depth=.28)
cam.data.type='PERSP'; cam.data.lens=42
sc.render.resolution_x=960; sc.render.resolution_y=640; sc.eevee.taa_render_samples=12; sc.render.image_settings.file_format='PNG'
stripes=[]
for i in range(16):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,.004)); o=bpy.context.object; o.scale=(.05,8,1); o.data.materials.append(m); stripes.append(o)
def setf(f):
    txt,s_,e,N,p,ly,dz=state(f); cu.body=f'{txt}   |   нагрузка {round(N*100)}% веса'
    walked=.6*.02*min(f,NW)/K/100
    for i,o in enumerate(stripes): o.location.x=(i*1.0-walked)%16-9
    sh.rotation_euler.y=math.radians(s_); el.rotation_euler.y=math.radians(-e)
    for n,h,k in legs:
        if p is None: hs,kf=((-62*ly,30*ly) if n!='fl' else (0,92*ly))
        else: hs,kf=cyc((p+{'fl':.5,'hr':.75,'hl':.25}[n])%1)
        h.rotation_euler.y=math.radians(hs); k.rotation_euler.y=math.radians(-kf)
    root.location=base+Vector((-.3*ly,0,dz*10)); bpy.context.view_layer.update()
    raw=min((o.matrix_world@v.co).z for o in low for v in o.data.vertices)
    if raw<0: root.location.z-=raw; bpy.context.view_layer.update()   # soft foot/vest compression is not drawn
    clear=raw; fx=O['foot'].matrix_world@Vector((0,.38,0)); on=N>.03 and ly<.6; L=max(.05,2.2*N)
    shaft.hide_render=head.hide_render=not on; shaft.scale.z=L/1.3; shaft.location=(fx.x,-.45,.05+L/2); head.location=(fx.x,-.45,.05+L+.12)
    c=Vector((1.6,-13,2.6)); cam.location=c; cam.rotation_euler=(Vector((-.6,.5,1.75))-c).to_track_quat('-Z','Y').to_euler()
    return clear,dz
if __name__=='__main__':
    lo=9
    for f in range(F0,F1+1,step):
        cl,dz=setf(f); lo=min(lo,cl); sc.render.filepath=str(R/f'out/anim/f{f:04}.png'); bpy.ops.render.render(write_still=True)
    print('MIN_CLEARANCE_MM',round(lo*100,1),'range',F0,F1)
