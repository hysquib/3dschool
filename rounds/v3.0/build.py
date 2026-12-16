import bpy as B,json,random,math,os,sys
from mathutils import Matrix,Vector
from math import sin,cos,pi
from pathlib import Path
B.ops.wm.read_factory_settings(use_empty=True)
S=B.context.scene
A=json.load(open('campus_alignment.json'))
B.ops.import_scene.gltf(filepath=os.path.abspath('mesh.glb'))
raw=B.context.selected_objects[0];raw.matrix_world=Matrix(A['matrix'])@raw.matrix_world
ref=B.data.collections.new('00 | v2.3 locked');S.collection.children.link(ref)
for col in list(raw.users_collection):col.objects.unlink(raw)
ref.objects.link(raw);ref.hide_select=True
print('IMPORT',len(raw.data.vertices),len(raw.data.polygons),flush=True)
M={}
def mat(h):
 if h not in M:
  m=B.data.materials.new(h);m.diffuse_color=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,);M[h]=m
 return M[h]
def group(name):
 global G
 G=B.data.collections.new(name);S.collection.children.link(G)
def obj(name,d):
 o=B.data.objects.new(name,d);G.objects.link(o);return o
def mesh(name,V,F,h):
 d=B.data.meshes.new(name);d.from_pydata(V,[],F);d.update();d.materials.append(mat(h));return obj(name,d)
cache={}
def box(x,y,z,a,b,h,m,r=0):
 key=(a,b,h,m)
 if key not in cache:
  o=mesh(G.name,[(i*a/2,j*b/2,k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],m);cache[key]=o.data
 else:o=obj(G.name,cache[key])
 o.location=(x,y,z);o.rotation_euler.z=r;return o
def cone(x,y,z,r,t,h,m,n=16):
 v=[(x+q*cos(i*2*pi/n+pi/n),y+q*sin(i*2*pi/n+pi/n),z+k*h) for k,q in enumerate([r,t]) for i in range(n)]
 return mesh('Profile',v,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
font=B.data.fonts.load('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')
def inscription(x,y,z,s,size):
 d=B.data.curves.new(s,'FONT');d.body=s;d.font=font;d.size=size*1.78;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.024;d.materials.append(mat('931916'))
 o=obj(s,d);o.rotation_euler=(pi/2,0,-pi/2);o.location=x,y,z
stone='dfcdb1';ivory='efe9db';iron='36414c';glass='365365';roof='435261';red='85443f';gold='b9955a'
random.seed(72)
group('01 | Plaza and walk')
box(-47,0,-.27,240,180,.44,'668345')
box(-130,0,-.04,65,86,.07,'60666a')
box(-108,0,0,28,53,.12,'c6baaa')
for s in [-1,1]:
 box(-54,s*6,0,108,7,.1,'c6beb0')
 box(-54,s*12,0,108,4,.09,'b8b4aa')
 for y in [2.55,9.45,13.95]:box(-54,s*y,.09,108,.16,.18,ivory)
 for i in range(1,54):box(-2*i,s*6,.053,.024,6.72,.005,'867e72')
 for y in [4,8]:box(-54,s*y,.058,108,.18,.01,'998e7a')
box(-54,0,.012,108,2.25,.11,'354f51')
for i in range(7,96,5):box(-i,0,.13,.34,2.55,.2,'908c80')
box(-3,0,.11,16,22,.15,'b3aca4')
for i in range(4):box(0,0,.26+i*.17,10-i*.48,10-i*.48,.18,'877f79')
group('02 | West gate estimated')
for s in [-1,1]:
 for j in range(4):
  y=s*(10+j*1.95)
  box(-112,y,3.1,2.5,1.04,6.1,stone)
  box(-112,y,.44,2.57,1.09,.78,'726a60')
 for z,h in [(3.25,.69),(5.95,.95),(.69,1.29)]:
  box(-112,s*12.925,z,2.513,6.89,h,stone)
 for z,b,h in [(6.14,11.2,.27),(7.23,11,2.02),(8.29,11.24,.18),(8.46,10.82,.17)]:
  box(-112,s*11,z,2.62,b,h,stone)
 box(-113.33,s*11,7.25,.055,10.5,1.73,'e7d7bd')
 for i in range(15):box(-113.265,s*12.925,.48+i*.37,.012,6.89 if i<3 else 1,.012,'ac9d88')
 for i in range(23):
  y=s*(5.1+.19*i);box(-112,y,1.05,.065,.065,2,iron)
 for z in [.33,1.63,1.88]:box(-112,s*7.22,z,.11,4.48,.09,iron)
 for i in range(70):box(-112,s*(16.5+i*.21),1,.06,.06,1.94,iron)
 for z in [.38,1.72]:box(-112,s*23.75,z,.09,14.8,.09,iron)
 for i in range(4):box(-116-i*.45,s*13,.11+i*.055,.45,7,.1+i*.11,'ada497')
# rounded traffic island
for z,m,a,b in [(0,ivory,7.6,10.2),(.09,'62833a',7.35,9.95)]:
 v=[]
 for i in range(80):
  t=i*pi/40;v.append((-136+a*math.copysign(abs(cos(t))**.55,cos(t)),b*math.copysign(abs(sin(t))**.55,sin(t)),z+.1))
 mesh('Island',v,[tuple(range(80))],m)
box(-131,0,1.14,1.13,13.4,1.96,'d8c6ad')
for i,ch in enumerate('张北第一中学'):inscription(-131.58,4.9-1.96*i,1.16,ch,1.34)
group('03 | Bell tower')
box(0,0,13.1,4.85,4.85,24.44,red)
for s in [-1,1]:
 for t in [-1,1]:
  box(s*2.65,t*2.65,13.25,.65,.65,24.9,iron)
  box(s*2.65,t*2.65,27.1,.4,.4,4.8,iron)
 for i in range(5):
  z=22.55-i*3.52
  for a in [0,1]:
   X,Y=(s*2.49,0) if a==0 else (0,s*2.49)
   box(X,Y,z,.18 if not a else 3.1,3.1 if not a else .18,2.89,ivory)
  if s==-1:inscription(-2.61,0,z,'开拓的一中'[i],2.24)
 if s==1:
  for z in [4.25,6.67,10.18,13.7,17.22,20.74,24.26,25.42,26.58,27.76]:
   a=6.1 if z<24 else 7.7
   box(0,0,z,a,a,.29,iron if z<24 else ivory)
 for t in [-1,1]:
  box(s*2.55,t*1.81,14,.28,.25,20,iron)
  box(t*1.81,s*2.55,14,.25,.28,20,iron)
 box(s*2.5,0,2.49,.22,1.72,3.12,iron)
for i in range(4):
 box(0,0,28+i*.25,8.4-i*.27,8.4-i*.27,.26,ivory)
 if i%2==0:
  for t in [-1,1]:box(t*2.83,(-1 if i<2 else 1)*2.83,30.48,.4,.4,3,ivory)
box(0,0,31.99,7.54,7.54,.35,ivory)
cone(0,0,29.24,1.04,.48,1.56,'574332');cone(0,0,29.16,1.21,1.21,.19,'302922')
cone(0,0,30.77,.11,.11,1.2,iron);cone(0,0,32.16,5.44,.1,3.13,roof,4);cone(0,0,35.27,.14,.025,.81,gold)
group('04 | Academic context estimated')
for s in [-1,1]:
 for x in [-45,40]:
  y=s*26
  box(x,y,8.45,57,16,17,'deddd5')
  for i in range(5):
   z=2.35+3.27*i
   for j in range(19):
    X=x+3*j-27
    box(X,y-s*8.05,z,2.77,.13,1.93,glass)
    for k in [-.91,0,.91]:box(X+k,y-s*8.14,z,.055,.08,1.96,ivory)
    box(X,y-s*8.14,z+.42,2.78,.08,.065,ivory)
   box(x,y-s*8.06,z-1.4,57,.19,.65,'bc9465')
   for t in [-1,1]:
    for j in range(4):box(x+t*28.55,y-5.4+3.6*j,z,.14,2.54,1.9,glass)
  for j in range(7):box(x-27+9*j,y-s*8.22,8.5,.45,.5,17,iron)
  box(x,y,17.18,59,18,.47,iron)
  for t in [-1,1]:
   X=x+t*28.5
   mesh('Gable',[(X,y-8,17.25),(X,y+8,17.25),(X,y,20.01)],[(0,1,2) if t>0 else (2,1,0)],'d7d7cf')
   for dy in [-7.6,-3.6,3.6,7.6]:box(X+t*.12,y+dy,8.5,.31,.38,17,iron)
   for z in [3.96,7.23,10.5,13.77]:box(X+t*.06,y,z,.14,16,.24,'b5aa96')
   for i in range(6):
    box(x-23+i*9,y+t*4,19.15,1.15,.9,1.44,'b8b5aa')
    box(x-23+i*9,y+t*4,19.94,1.32,1.02,.16,iron)
   o=box(x,y+t*4.5,18.68,58.7,9.44,.22,roof);o.rotation_euler.x=-t*.29
group('04b | Path fixtures estimated')
for s in [-1,1]:
 for i in range(8):
  x=-10-i*12
  cone(x,8*s,0,.095,.054,3.64,iron,10)
  box(x,8*s,3.68,.46,.46,.46,ivory)
  cone(x,8*s,3.92,.45,.09,.21,iron,4)
 for i in range(22):
  box(-113.29,s*(9.62+i*.31),1.12,.035,.02,1.08,'b5ae9e')
 for j in range(7):
  box(-136,s*(12+j*1.4),.006,5,.55,.014,'ded9c6')
 for x in [-125,-135,-145]:
  box(x,s*18,.006,4,.22,.015,'eee6cb')
 for i in range(8):
  box(-131.8,s*(7.2+.25*i),.22,.24,.21,.26,'49582d')
group('04c | Observatory estimated')
box(-92,-31,8.48,30,16,17,'e3dfd5')
for j in range(5):
 z=2.22+3.3*j
 for i in range(10):
  x=-105.5+3*i
  box(x,-22.94,z,2.66,.15,2.03,glass)
  for t in [-1,0,1]:box(x+t*.88,-22.84,z,.05,.1,2.05,ivory)
  box(x,-22.83,z+.44,2.72,.11,.072,ivory)
 box(-92,-22.9,z-1.38,30,.26,.6,'b98755')
 box(-107.06,-31,z-1.38,.18,16,.39,'b7b5aa')
 for i in range(3):box(-107.13,-29+i*.87,z,.24,.62,2.46,glass)
for i in range(6):box(-107.2,-23.25-i*3.1,8.5,.43,.45,17,iron)
box(-92,-31,17.18,31.3,17.4,.45,iron)
for t in [-1,1]:
 o=box(-92,-31+t*4.3,18.44,31,9,.27,roof);o.rotation_euler.x=-t*.25
box(-87,-30,19.86,7,7,3.4,ivory)
box(-87,-30,21.6,7.5,7.5,.3,iron)
for i in range(12):
 a=i*pi/24;b=(i+1)*pi/24
 cone(-87,-30,21.75+3.55*sin(a),3.55*cos(a),max(.01,3.55*cos(b)),3.55*(sin(b)-sin(a)),'ccc6b5' if i%2 else 'e4e2da',32)
group('04d | Garden estimated')
cone(-91,26,0,6,6,.08,'b1ab9e',48)
cone(-91,26,.08,2.25,2.16,.64,'776961',32)
cone(-91,26,.72,1.3,.72,1.82,red)
for i in range(12):
 a=i*pi/12;b=(i+1)*pi/12
 cone(-91,26,2.54+1.46*(1-cos(a)),max(.01,1.46*sin(a)),max(.01,1.46*sin(b)),1.46*(cos(a)-cos(b)),'578e88',24)
for t in [-1,1]:
 box(-91+t*10.5,26,.016,9,2,.09,'c4b8a1')
 box(-91,26+t*9,.016,2,6,.09,'c4b8a1')
 for i in range(6):cone(-91+8*t,19+i*2.8,0,.89,.56,1.3,'507532',9)
group('05 | Summer canopy')
def crown(seed):
 random.seed(seed);V=[];F=[]
 for i in range(340):
  a=random.uniform(0,2*pi);z=random.uniform(-1,1);r=(1-z*z)**.5*random.random()**.34
  x,y=r*cos(a),r*sin(a)
  for j in range(12):
   X,Y,Z=[p+random.uniform(-.14,.14) for p in (x,y,z)]
   l=len(V);q=random.random()*6.28;u=.089
   V.extend([(X+u*cos(q+k*2.094),Y+u*sin(q+k*2.094),Z+random.uniform(-.11,.11)) for k in range(3)])
   F.append((l,l+1,l+2))
 o=mesh('Leaves',V,F,['426d27','547f35','38662d','718c35'][seed]);return o
trees=[crown(i) for i in range(4)]
for s in [-1,1]:
 for y,n,start,step in [(3.8,16,-13,5.3),(10.7,17,-10,5.4),(16,13,-16,6.1),(35,15,-6,7.4),(23,6,-77,5.8),(6,7,9,6)]:
  for i in range(n):
   x=start-i*step if start<0 else start+i*step
   h=random.uniform(6.7,10.8) if y!=3.8 else random.uniform(5.8,7.4)
   cone(x,s*y,0,.19,.085,h*.75,'584630',8)
   o=obj('Crown',random.choice(trees).data);o.location=(x,s*y,h*.67);o.scale=(2.55,2.35 if y!=3.8 else 1.97,h*.39);o.rotation_euler.z=random.random()*6
for o in trees:B.data.objects.remove(o,do_unlink=True)
group('06 | Lighting')
sun=B.data.lights.new('Sun','SUN');sun.energy=4.1;sun.angle=.085;obj('Sun',sun).rotation_euler=Vector((.55,.48,-1)).to_track_quat('-Z','Y').to_euler()
S.world=B.data.worlds.new('Day');S.world.use_nodes=True
N=S.world.node_tree;bg=N.nodes.get('Background');bg.inputs[0].default_value=(.48,.65,.94,1);bg.inputs[1].default_value=.68
ray=N.nodes.new('ShaderNodeLightPath');mix=N.nodes.new('ShaderNodeMixRGB');N.links.new(ray.outputs[0],mix.inputs[0]);mix.inputs[1].default_value=(.48,.65,.94,1);mix.inputs[2].default_value=(1.42,2.18,3.55,1);N.links.new(mix.outputs[0],bg.inputs[0])
S.render.engine='CYCLES';S.cycles.samples=16;S.cycles.max_bounces=2;S.cycles.use_denoising=False
S.render.resolution_x=1280;S.render.resolution_y=720;S.render.resolution_percentage=100
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
cams=[]
for name,pos,target,lens in [('gate',(-166,0,11),(-111,0,6.7),36),('axis',(-103,0,17),(-27,0,11),34),('tower',(-45,-14,19),(0,0,17.6),23),('overview',(-172,-132,124),(-58,0,0),35)]:
 d=B.data.cameras.new(name);d.lens=lens;o=obj(name,d);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();cams.append(o)
S.camera=cams[0]
ref.hide_render=True;ref.hide_viewport=True
B.ops.file.pack_all();B.ops.wm.save_as_mainfile(filepath=os.path.abspath('axis.blend'),compress=True)
for mode in ['after']:
 for col in S.collection.children:col.hide_render=(mode=='after') if col==ref else (mode=='before' and col!=G)
 for o in cams:
  S.camera=o;S.render.filepath=os.path.abspath(o.name+'_'+mode+'.png');B.ops.render.render(write_still=True)
