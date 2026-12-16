import numpy as np,json
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
p=Path('cloud.ply').read_bytes()
a=np.frombuffer(p,dtype='3f8,3u1',offset=p.index(b'end_header')+11)
T=np.array(json.load(open('campus_alignment.json'))['matrix'])
v=a['f0']@T[:3,:3].T+T[:3,3];c=a['f1']
x,y,z=v.T
def render(name,k,pos,target,f,w=960,h=720,r=3):
 d=np.subtract(target,pos);d=d/np.linalg.norm(d);right=np.cross(d,[0,0,1]);right/=np.linalg.norm(right)
 q=(v[k]-pos)@np.array([right,np.cross(d,right),d]).T
 X,Y,Z=q.T;U=X*f/np.maximum(Z,.01)+w/2;V=Y*f/np.maximum(Z,.01)+h/2
 ok=(Z>.2)&(U>=0)&(U<w)&(V>=0)&(V<h)
 U=U[ok].astype(int);V=V[ok].astype(int);Z=Z[ok];C=c[k][ok]
 from scipy.ndimage import minimum_filter
 b=np.full((h,w),np.inf);np.minimum.at(b,(V,U),Z)
 depth=minimum_filter(b,2*r+1)
 out=np.zeros((h,w,4),'f')
 ids=Z<depth[V,U]+.36
 np.add.at(out,(V[ids],U[ids]),np.c_[C[ids],np.ones(ids.sum())])
 out=gaussian_filter(out,(r*.55,r*.55,0))
 im=np.where(out[:,:,3:]>.003,out[:,:,:3]/np.maximum(out[:,:,3:],1e-6),[35,42,49])
 Image.fromarray(np.uint8(im.clip(0,255))).save(name+'.png')
# Filter only within the study corridor. Positions and colors of survivors stay unchanged.
axis=(x>-140)&(x<9)&(abs(y)<17)&(z>-4)&(z<42)
idx=np.flatnonzero(axis)
d=cKDTree(v[idx]).query(v[idx],k=7,workers=4)[0][:,-1]
good=np.zeros(len(v),bool);good[idx]=d<np.where(x[idx]<-78,2.15,1.05)
good &= (z<36)&~((x<-13)&(abs(y)<8)&(z>16))
def ply(path,sel):
 header=p[:p.index(b'end_header')+11].replace(str(len(v)).encode(),str(sel.sum()).encode())
 Path(path).write_bytes(header+a[sel].tobytes())
ply('axis_filtered.ply',good)
np.savez_compressed('selection.npz',kept=np.flatnonzero(good),removed=np.flatnonzero(axis&~good))
# Empirical height ties from roof, canopy, louvres and foot. Image coordinates in a scaled crop.
from scipy.spatial import Delaunay
from scipy.ndimage import map_coordinates
from PIL import ImageDraw
photo=Image.open('52.jpg').convert('RGB');assert photo.size==(3840,2160)
crop=photo.crop((1610,0,2210,1420))
mask=Image.new('L',crop.size);draw=ImageDraw.Draw(mask)
def poly(ps,val=255):
 draw.polygon([(round(i*600/260),round(j*1420/615)) for i,j in ps],fill=val)
poly([(128,2),(131,2),(133,16),(180,59),(180,73),(172,89),(171,139),(199,139),(197,160),(189,168),(179,169),(179,213),(177,539),(83,539),(80,214),(80,169),(70,169),(63,160),(60,139),(88,139),(88,89),(79,73),(79,59),(127,15)])
for Y,W in [(175,65),(190,69),(211,72)]:poly([(W,Y),(259-W,Y),(256-W,Y+4),(W+3,Y+4)])
poly([(96,96),(126,96),(119,121),(115,122),(114,138),(96,138)],0)
poly([(132,96),(162,96),(162,138),(144,138),(144,122),(139,121)],0)
# Remove foliage along the lower left and background in open upper galleries.
poly([(77,460),(85,481),(90,511),(93,539),(77,540)],0)
for y0,y1 in [(168,175),(180,189),(195,210)]:
 for x0,x1 in [(69,79),(90,98),(162,169),(180,191)]:
  poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],0)
crop.putalpha(mask);crop.save('west.png')
ties=np.array([[.6,539],[21.6,213],[25.9,139],[30.9,59],[34.9,3]])
def project(V):
 X,Y,Z=V.T
 U=129.6-(Y+.55+.016*Z)*13.35
 Vv=np.interp(Z,ties[:,0],ties[:,1])
 return np.c_[U*600/260,Vv*1420/615]
# Local median depth rejects back surfaces and isolated returns.
sel=good&(x<-1.4)&(x>-8.2)&(abs(y+.9)<6.6)&(z>.6)&(z<34.9)
ids=np.flatnonzero(sel)
P=v[ids];uv=project(P)
near=cKDTree(P[:,1:]).query(P[:,1:],k=41)[1]
mid=np.median(P[near,0],axis=1)
ok=abs(P[:,0]-mid)<.88
ids=ids[ok];P=v[ids].copy();uv=project(P)
depth=P[:,0].copy()
for i in range(4):
 dist,ii=cKDTree(P[:,1:]).query(P[:,1:],k=51)
 weights=np.exp(-dist**2/.72)
 P[:,0]=(P[ii,0]*weights).sum(1)/weights.sum(1)
# Sparse bell chamber: stabilize depth with a robust local linear fit to adjacent returns.
band=(P[:,2]>25.7)&(P[:,2]<31.6)
for side in [-1,1]:
 subset=band&((P[:,1]+1)*side>=0)
 zz=P[subset,2]
 coef=np.polyfit(zz,P[subset,0],1)
 weight=np.clip(np.minimum((zz-25.7)/.9,(31.6-zz)/.9),0,1)*.86
 P[subset,0]+=weight*(np.polyval(coef,zz)-P[subset,0])
# No procedural primitives. Triangulate only nearby original samples, trimming with the source silhouette.
F=Delaunay(P[:,1:]).simplices
edges=P[F]-P[F[:,[1,2,0]]]
visible=map_coordinates(np.asarray(mask),uv[:,::-1].T,order=0)>0
valid=(np.linalg.norm(edges,axis=2).max(1)<1.88)&((map_coordinates(np.asarray(mask),uv[F].mean(1)[:,::-1].T,order=0)>0)|visible[F].any(1))
F=F[valid][:,::-1]
used,F2=np.unique(F,return_inverse=True)
F=F2.reshape(-1,3);P=P[used];uv=uv[used];ids=ids[used]
np.savez_compressed('west_surface.npz',vertices=P,faces=F,uv=uv/[600,1420],indices=ids)
K=(abs(x)<8)&(abs(y)<8)&(z>-2)&(z<40)
after=np.zeros(len(v),bool);after[ids]=True
for name,k in [('raw',K),('filtered',after)]:render(name,k,[-46,0,18],[0,0,18],850,480,770,4)
report=dict(input=len(v),corridor=int(axis.sum()),kept=int(good.sum()),surface=len(P),faces=len(F),median_depth_change=float(np.median(abs(v[ids,0]-P[:,0]))),image='DJI_0106_0052.jpg')
print(report);Path('report.json').write_text(json.dumps(report,indent=2))
