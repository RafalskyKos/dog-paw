"""Run: blender -b -P blender/scene.py  -> out/sprite_leg.blend + renders. Units: 1 BU = 100 mm. Dog is a rough proxy."""
import bpy, math, json, os
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent.parent; K=0.01
D=json.loads((R/f"designs/{os.environ.get('DESIGN') or sorted((R/'designs').glob('v*.json'), key=lambda p: [int(n) for n in p.stem[1:].split('.')])[-1].stem}.json").read_text()); v3=lambda p,y=0:(p[0],y,p[1])
S=Vector(v3(D['S']))*K; E=Vector(v3(D['E']))*K
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(n,c,rough=.5,metal=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; m.diffuse_color=(*c,1); return m
M=dict(lime=mat('PETG lime',(.35,.7,.04)),dark=mat('PETG dark',(.035,.04,.05)),blue=mat('PETG blue',(.03,.2,.55)),tpu=mat('TPU',(.75,.16,.03),.8),steel=mat('Steel',(.7,.7,.72),.25,1),band=mat('Elastic',(.8,.03,.03)),vest=mat('Vest',(.10,.12,.14),.9),shell=mat('PETG shell',(.55,.6,.62)),fur=mat('Dog proxy',(.62,.52,.42),.9),fl=mat('Floor',(.8,.8,.78),.9))
def empty(n,loc,par=None):
    o=bpy.data.objects.new(n,None); o.empty_display_size=.15; sc.collection.objects.link(o)
    o.parent=par; o.location=loc-(par.matrix_world.translation if par else Vector()); bpy.context.view_layer.update(); return o
root=empty('BODY',S.copy()); sh=empty('SHOULDER',S,root); el=empty('ELBOW',E,sh)
def put(o,par):
    bpy.context.view_layer.update(); o.parent=par
    if par: o.matrix_parent_inverse=par.matrix_world.inverted()
def stl(f,m,par):
    bpy.ops.wm.stl_import(filepath=str(R/f'out/stl/{f}.stl'),global_scale=K); o=bpy.context.object; o.name=f; o.data.materials.append(M[m]); put(o,par); return o
stl('mount','lime',root); stl('vest_shell','shell',root); stl('vest_pad','vest',root); stl('upper','dark',sh); stl('forearm','blue',el); stl('foot','tpu',el); stl('spacer','dark',el)
for n,p in dict(shoulder_axle=root,front_pin=root,stop_pin=sh,elbow_axle=sh,**(dict(crank_out=root,crank_in=root,band_pin_out=root,band_pin_in=root) if D.get('biceps') else dict(anchor_out=sh,anchor_in=sh)),**({'link_out':sh,'link_in':sh} if D.get('outer_links') else {'link_pin':sh}),lever_pin=el,foot_bolt=el).items(): stl('hw_'+n,'steel',p)
def elastic(n,pa,A,pb,B,r=.03):
    a=empty(n+'_a',Vector(A)*K,pa); b=empty(n+'_b',Vector(B)*K,pb)
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=1); o=bpy.context.object; o.name=n; o.data.materials.append(M['band'])
    for v in o.data.vertices: v.co=Vector((v.co.x,v.co.z+.5,-v.co.y))
    c=o.constraints.new('COPY_LOCATION'); c.target=a
    c=o.constraints.new('STRETCH_TO'); c.target=b; c.rest_length=1; c.volume='NO_VOLUME'
for y in (-19.5,19.5): elastic(f'elbow_band{y}',root if D.get('biceps') else sh,v3(D.get('biceps') or D['anchor'],y),el,(D['E'][0]-D['lever'],y,D['E'][1]))
for y in ((-19,19) if D.get('outer_links') else (-3,3)): elastic(f'swing_band{y}',root,v3(D['front'],y),sh,v3(D['link_pin'],y),.024)
dog=[]
def ell(c,r,ry=0,m='fur'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=Vector(c)*K); o=bpy.context.object; o.scale=Vector(r)*K; o.rotation_euler.y=ry; o.data.materials.append(M[m]); bpy.ops.object.shade_smooth(); return o
Y=D['body']['c'][1]
dog+= [ell((-130,Y,275),(205,66,76)),ell((-290,Y,275),(80,68,80)),ell((75,Y,340),(95,45,50),-.8),ell((135,Y,405),(62,48,48)),ell((195,Y,390),(48,26,25)),ell((240,Y,396),(9,10,8)),
 ell((115,Y-50,385),(28,9,52)),ell((115,Y+50,385),(28,9,52)),ell((-385,Y,345),(75,9,10),.7)]
for y in (Y-48,Y+48): dog+=[ell((-305,y,200),(50,28,75)),ell((-325,y,100),(18,17,75),.25),ell((-310,y,15),(34,19,15))]
dog+=[ell((0,Y+52,205),(32,25,75)),ell((0,Y+52,100),(17,16,90)),ell((10,Y+52,14),(30,19,14))]
import bmesh
straps=[]
for x in D['vest']['straps']:
    o=ell((-130,Y,275),(209,70,80),m='vest'); o.name=f'STRAP{x}'; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bm=bmesh.new(); bm.from_mesh(o.data)
    for co,no in (((x*K+.12,0,0),(1,0,0)),((x*K-.12,0,0),(-1,0,0))): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no,clear_outer=True)
    bm.to_mesh(o.data); straps.append(o)
for i,o in enumerate(dog): o.name=f'dog_{i:02}'
for o in dog+straps: put(o,root)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0)); bpy.context.object.name='FLOOR'; bpy.context.object.data.materials.append(M['fl'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
for loc,e,s in (((4,-8,8),900,4),((-7,-6,5),350,5)):
    l=bpy.data.lights.new('L','AREA'); l.energy=e; l.size=s; o=bpy.data.objects.new('L',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera=cam
def look(p,t,lens): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=32; sc.render.resolution_x=1200; sc.render.resolution_y=900; sc.view_settings.view_transform='AgX'
def pose(e,s=0): el.rotation_euler.y=math.radians(-e); sh.rotation_euler.y=math.radians(s)
def shot(n): sc.render.filepath=str(R/f'out/render/{n}.png'); bpy.ops.render.render(write_still=True)
pose(0); look((6,-13,4.5),(-.7,.5,2.1),50); shot('1_standing')
look((3.6,-8.5,3.2),(0,0,2.0),50); shot('2_leg_straight')
pose(80,20); shot('3_leg_folded'); pose(0); look((13,-1.2,2.6),(0,.6,2.0),62); shot('4_front'); look((5.5,-7,.35),(-.4,.5,2.2),50); shot('5_low_angle')
fl=bpy.data.objects['FLOOR']; fl.hide_render=True; look((1.5,-3.5,-8),(-.6,.9,2.2),60); shot('6_from_below')
for o in dog: o.hide_render=True
look((-6,9,6),(-.6,.7,2.4),60); shot('7_vest_inside')
for o in dog+[fl]: o.hide_render=False
sc.frame_end=1
bpy.ops.wm.save_as_mainfile(filepath=str(R/'out/sprite_leg.blend'))
