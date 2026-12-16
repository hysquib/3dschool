import numpy as np,struct,json,tarfile
from scipy.spatial.transform import Rotation
from pathlib import Path
t=tarfile.open('colmap_undistorted_v2_ckpt.tar.gz')
for m in t:
 if m.isfile() and m.name.split('/')[-1] in ('cameras.bin','images.bin'):
  Path(m.name.split('/')[-1]).write_bytes(t.extractfile(m).read())
def get(fmt):
 return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
f=open('cameras.bin','rb');K={}
for _ in range(get('Q')[0]):
 cid,model,w,h=get('iiQQ')
 assert model in (0,1)
 params=get('4d' if model else '3d')
 K[cid]=[w,h,*((params[0],)+params if model==0 else params)]
print(len(K),next(iter(K.values())))
T=json.load(open('scene_transform.json'));N=T['norm_info']
R=np.array(T['R_level']);b=np.array(T['t_level'])
f=open('images.bin','rb');views={}
for _ in range(get('Q')[0]):
 i,*q,cid=get('i7di')
 name=bytearray()
 while (ch:=f.read(1))!=b'\0':
  if not ch:raise EOFError
  name+=ch
 f.seek(24*get('Q')[0],1)
 M=Rotation.from_quat(q[1:4]+q[:1]).as_matrix()
 C=R@((-M.T@q[4:]-N['scene_center'])*N['norm_scale'])+b
 views[Path(name.decode()).stem]=[K[cid],C.tolist(),(M@R.T).tolist()]
print(len(views),list(views)[:2])
Path('views.json').write_text(json.dumps(views))
for n in sorted(views):
 if n.endswith(('0005','0031','0052','0071','0107')) and '0106' in n:print(n,np.round(views[n][1],3),np.round(views[n][2][2],3))
