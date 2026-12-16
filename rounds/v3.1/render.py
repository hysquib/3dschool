import bpy as b, numpy as np,os,json
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
a=np.load('west_surface.npz')
p=a['vertices'];f=a['faces'];uv=a['uv']
d=b.data.meshes.new('DJI_0106_0052 west survey')
d.from_pydata(p.tolist(),[],f.tolist());d.update()
o=b.data.objects.new('West | v2.3 samples',d);s.collection.objects.link(o)
attr=d.attributes.new('source_index','INT','POINT')
attr.data.foreach_set('value',a['indices'].astype('i'))
L=d.uv_layers.new()
uv[:,1]=1-uv[:,1]
L.data.foreach_set('uv',uv[f.ravel()].astype('f').ravel())
m=b.data.materials.new('DJI 0052');m.use_nodes=True
n=m.node_tree;t=n.nodes.new('ShaderNodeTexImage');t.image=b.data.images.load(os.path.abspath('west.png'));t.image.pack()
bs=n.nodes.get('Principled BSDF')
n.links.new(t.outputs[0],bs.inputs['Base Color']);n.links.new(t.outputs[1],bs.inputs['Alpha']);bs.inputs['Roughness'].default_value=1
m.surface_render_method='DITHERED';d.materials.append(m)
s.world=b.data.worlds.new('Studio');s.world.color=(.026,.039,.055)
s.world.use_nodes=True;w=s.world.node_tree;bg=w.nodes.get('Background')
ray=w.nodes.new('ShaderNodeLightPath');mix=w.nodes.new('ShaderNodeMixRGB');w.links.new(ray.outputs[0],mix.inputs[0]);mix.inputs[1].default_value=(1,1,1,1);mix.inputs[2].default_value=(.026,.039,.055,1);w.links.new(mix.outputs[0],bg.inputs[0])
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=False;s.cycles.max_bounces=1
s.render.resolution_x=600;s.render.resolution_y=1080;s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
cams=[]
for name,pos in [('front',(-75,-1,17)),('angle',(-64,-30,21))]:
 cam=b.data.objects.new(name,b.data.cameras.new(name));s.collection.objects.link(cam);cam.location=pos;cam.rotation_euler=(Vector((-5,-1,17.5))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=37;cams.append(cam)
s.camera=cams[0];o.select_set(True);b.context.view_layer.objects.active=o
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('west.blend'))
b.ops.export_scene.gltf(filepath=os.path.abspath('west.glb'),use_selection=True)
for cam in cams:
 s.camera=cam;s.render.filepath=os.path.abspath(cam.name+'.png');b.ops.render.render(write_still=True)
b.ops.wm.read_factory_settings(use_empty=True);b.ops.import_scene.gltf(filepath=os.path.abspath('west.glb'))
o=b.context.selected_objects[0]
assert len(o.data.polygons)==len(f) and len(o.data.uv_layers) and any(i.packed_file for i in b.data.images)
print('PASS',len(o.data.polygons))
