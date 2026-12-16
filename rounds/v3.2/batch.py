from view import *
for n,label in [(52,'tower'),(5,'gate'),(31,'avenue'),(71,'side')]:
 render(n,label,1280,model='axis.ply')
 if not Path(label+"_raw.png").exists():render(n,label+"_raw",1280)
for n,label,x,y,zoom in [(52,'tower_offset',.32,.16,1.0),(31,'avenue_offset',-.23,.06,1.06),(5,'gate_offset',.12,.04,1.25),(71,'side_offset',-.17,.08,1.04)]:
 render(n,label,1280,x,y,model='axis.ply',zoom=zoom)
