import numpy as np,json
from pathlib import Path
b=Path('mesh.glb').read_bytes()
h=int.from_bytes(b[12:16],'little')
j=json.loads(b[20:20+h])
def data(i,d,n):
 return np.frombuffer(b,d,j['accessors'][i]['count']*n,28+h+j['bufferViews'][i]['byteOffset']).reshape(-1,n)
f=data(0,'<u4',1).reshape(-1,3)
u=data(1,'<f4',3)
_,k=np.unique(u,axis=0,return_inverse=True)
deg=int(np.any(np.diff(np.sort(k.reshape(-1)[f]),axis=1)==0,axis=1).sum())
p=Path('cloud.ply').read_bytes()
v=np.frombuffer(p,dtype='3f8,3u1',offset=p.index(b'end_header')+11)['f0']
theta=np.arctan2(.9404,.34)
R=np.array([[np.cos(theta),np.sin(theta),0],[-np.sin(theta),np.cos(theta),0],[0,0,1]])
w=v@R.T
sel=(abs(w[:,0])<.24)&(abs(w[:,1])<.24)
xy=np.median(w[sel&(w[:,2]>.35)&(w[:,2]<1.1),:2],0)
rows=[]
for x,y in [(-.65,0),(-1.,0),(-4.25,0),(-4.5,0),(-.6,.32),(-.6,-.32)]:
 a=w[(abs(w[:,0]-x)<.1)&(abs(w[:,1]-y)<.08)&(w[:,2]>-.28)&(w[:,2]<.06),2]
 rows.append([x,y,len(a),float(np.median(a))])
z=float(np.median([r[3] for r in rows[:4]]))
origin=np.r_[xy,z]
scale=21.
T=np.eye(4);T[:3,:3]=R*scale;T[:3,3]=-origin*scale
print(origin,rows,deg)
out=dict(metric_scale_known=False,north_aligned=False,source='v2.3 leveled Z up',matrix=T.tolist(),scale=scale,legacy_gate=-198,legacy_height=34.8,estimated_gate=-112,gate_measured=False,raw_faces=len(f),collapsed_by_exact_positions=deg,raw_vertices=len(u),point_count=len(v))
Path('campus_alignment.json').write_text(json.dumps(out,indent=2))
with open('checks.csv','w') as o:
 print('role,x_pre,y_pre,n,z_median,z_residual_relative',file=o)
 for i,r in enumerate(rows):print('control' if i<4 else 'check',*r,(r[-1]-z)*scale,sep=',',file=o)
