import bpy as B,os
S=B.context.scene
for col in S.collection.children:
 col.hide_render=not col.name.startswith(('00','06'))
 col.hide_viewport=False
S.cycles.samples=5
for o in S.objects:
 if o.type=='CAMERA':
  S.camera=o;S.render.filepath=os.path.abspath(o.name+'_before.png');B.ops.render.render(write_still=True)
