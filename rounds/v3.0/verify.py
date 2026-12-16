import bpy as B,os,json
S=B.context.scene
ref=next(c for c in S.collection.children if c.name.startswith('00'))
B.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='FONT':o.select_set(True);B.context.view_layer.objects.active=o
B.ops.object.convert(target='MESH')
for o in S.objects:
 if o.type=='MESH' and ref not in o.users_collection:o.select_set(True)
assert not any(ref in o.users_collection for o in B.context.selected_objects)
def stats():
 a=[o for o in B.context.selected_objects if o.type=='MESH']
 return [len(a),sum(len(o.data.loop_triangles) for o in a)]
before=stats()
path=os.path.abspath('axis.glb')
B.ops.export_scene.gltf(filepath=path,use_selection=True,export_format='GLB')
B.ops.wm.read_factory_settings(use_empty=True)
B.ops.import_scene.gltf(filepath=path)
after=stats()
json.dump(dict(blender=B.app.version_string,source=before,reimport=after),open('verify.json','w'))
assert before==after
