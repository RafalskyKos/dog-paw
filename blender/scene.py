"""Run: blender -b -P blender/scene.py  -> out/sprite_leg.blend + renders. Units: 1 BU = 100 mm. Dog is a rough proxy."""
import bpy, math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent.parent; K=0.01
S=Vector((0,0,268))*K; E=Vector((8,0,200))*K
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(n,c,rough=.5,metal=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; m.diffuse_color=(*c,1); return m
M=dict(lime=mat('PETG lime',(.35,.7,.04)),dark=mat('PETG dark',(.035,.04,.05)),blue=mat('PETG blue',(.03,.2,.55)),tpu=mat('TPU',(.75,.16,.03),.8),steel=mat('Steel',(.7,.7,.72),.25,1),band=mat('Elastic',(.8,.03,.03)),fur=mat('Dog proxy',(.62,.52,.42),.9),fl=mat('Floor',(.8,.8,.78),.9))
def empty(n,loc,par=None):
    o=bpy.data.objects.new(n,None); o.empty_display_size=.15; sc.collection.objects.link(o)
    o.parent=par; o.location=loc-(par.matrix_world.translation if par else Vector()); bpy.context.view_layer.update(); return o
root=empty('BODY',S.copy()); sh=empty('SHOULDER',S,root); el=empty('ELBOW',E,sh)
def put(o,par):
    bpy.context.view_layer.update(); o.parent=par
    if par: o.matrix_parent_inverse=par.matrix_world.inverted()
def stl(f,m,par):
    bpy.ops.wm.stl_import(filepath=str(R/f'out/stl/{f}.stl'),global_scale=K); o=bpy.context.object; o.name=f; o.data.materials.append(M[m]); put(o,par); return o
stl('mount','lime',root); stl('upper','dark',sh); stl('forearm','blue',el); stl('foot','tpu',el)
for n,p in dict(shoulder_axle=root,stop_pin=root,lock_pin=root,elbow_axle=sh,anchor_pin=sh,lever_pin=el,foot_bolt=el).items(): stl('hw_'+n,'steel',p)
for y in (-21,21):   # elastics: cylinder that tracks between the two pins
    a=empty(f'a{y}',Vector((4,y,236))*K,sh); b=empty(f'b{y}',Vector((-14,y,200))*K,el)
    bpy.ops.mesh.primitive_cylinder_add(radius=.03,depth=1); o=bpy.context.object; o.name=f'elastic{y}'; o.data.materials.append(M['band'])
    for v in o.data.vertices: v.co.z+=.5
    o.scale=(1,1,.4025)
    c=o.constraints.new('COPY_LOCATION'); c.target=a
    c=o.constraints.new('STRETCH_TO'); c.target=b; c.rest_length=1; c.volume='NO_VOLUME'
    o.scale=(1,1,1)
    # Stretch To maps local Y; rotate mesh so its length runs along Y
    for v in o.data.vertices: v.co=Vector((v.co.x,v.co.z,-v.co.y))
dog=[]
def ell(c,r,ry=0,m='fur'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=Vector(c)*K); o=bpy.context.object; o.scale=Vector(r)*K; o.rotation_euler.y=ry; o.data.materials.append(M[m]); bpy.ops.object.shade_smooth(); return o
Y=100
dog+= [ell((-130,Y,275),(210,72,82)),ell((-290,Y,275),(80,68,80)),ell((75,Y,340),(95,45,50),-.8),ell((135,Y,405),(62,48,48)),ell((195,Y,390),(48,26,25)),ell((240,Y,396),(9,10,8)),
 ell((115,Y-50,385),(28,9,52)),ell((115,Y+50,385),(28,9,52)),ell((-385,Y,345),(75,9,10),.7)]
for y in (Y-48,Y+48): dog+=[ell((-305,y,200),(50,28,75)),ell((-325,y,100),(18,17,75),.25),ell((-310,y,15),(34,19,15))]
dog+=[ell((0,Y+52,205),(32,25,75)),ell((0,Y+52,100),(17,16,90)),ell((10,Y+52,14),(30,19,14))]
vest=ell((-130,Y,275),(218,79,89),m='lime'); vest.name='VEST_placeholder'
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
import bmesh
bm=bmesh.new(); bm.from_mesh(vest.data)
for co,no in (((.3,0,0),(1,0,0)),((-1.5,0,0),(-1,0,0))): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no,clear_outer=True)
bm.to_mesh(vest.data)
for i,o in enumerate(dog): o.name=f'dog_{i:02}'
for o in dog+[vest]: put(o,root)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0)); bpy.context.object.data.materials.append(M['fl'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
for loc,e,s in (((4,-8,8),900,4),((-7,-6,5),350,5)):
    l=bpy.data.lights.new('L','AREA'); l.energy=e; l.size=s; o=bpy.data.objects.new('L',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera=cam
def look(p,t,lens): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=32; sc.render.resolution_x=1200; sc.render.resolution_y=900; sc.view_settings.view_transform='AgX'
def pose(e,s=0): el.rotation_euler.y=math.radians(-e); sh.rotation_euler.y=math.radians(s)
def shot(n): sc.render.filepath=str(R/f'out/render/{n}.png'); bpy.ops.render.render(write_still=True)
pose(0); look((6,-13,4.5),(-.7,.5,2.1),50); shot('1_standing')
look((3.2,-7.5,2.9),(0,0,1.7),58); shot('2_leg_straight')
pose(90); shot('3_leg_folded'); pose(0)
for f,e in ((1,0),(30,90),(45,90),(75,0)): pose(e); el.keyframe_insert('rotation_euler',frame=f)
sc.frame_end=75; sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(R/'out/sprite_leg.blend'))
