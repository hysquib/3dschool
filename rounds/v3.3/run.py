"""Use a fresh working directory containing v3.2 axis.py, view.py, render.cpp, compiled render, views.json, scene_transform.json, leveled original and extracted images/DJI_0106. Run with PYTHONPATH=. and Python 3.11+."""
from view import *
for n in [5,12,21,31,52,71]: render(n,'raw'+str(n),1280)

# refine
from axis import *
from view import *
import shutil
src='zhangbei_3dgs_leveled.ply'
header,A=read(src)
x,y,z=xyz(A).T
size=A[:,55:58].max(1)
from view import *
from axis import *
from scipy.ndimage import map_coordinates
def sample(P,n):
 (w,h,f,g,c,d),C,R=views['DJI_0106_%04d'%n]
 a,b,e=((P@basis-C)@np.array(R).T).T
 im=np.asarray(Image.open('images/DJI_0106/DJI_0106_%04d.jpg'%n),float)
 return np.array([map_coordinates(ch,[b*g/e+d-.5,a*f/e+c-.5],order=1) for ch in im.transpose(2,0,1)]).T

sky=(x>-11)&(x<-7.05)&(abs(y)<4)&(z>.62)&(z<3)
mist=(x>-7.05)&(x<-6.72)&(abs(y)<.55)&(z>-.128)&(z<.32)&(size>np.log(.055))
idx=np.flatnonzero(sky|mist)
X,Y=np.mgrid[-6.92:-6.53:.003,-.84:.84:.003]
P=np.c_[X.ravel(),Y.ravel(),np.full(X.size,-.153)]
S=np.array([sample(P,n) for n in [5,7,12,15,18,21]])
rgb=np.median(S,0)
ok=(np.max(abs(S-rgb),2)<19).sum(0)>=4
ok&=(rgb.min(1)>80)&(rgb.max(1)<212)&(np.ptp(rgb,1)<48)
print(len(P),ok.sum(),sky.sum(),mist.sum())
D=np.zeros((ok.sum(),62),'<f4')
D[:,:3]=P[ok]@basis
D[:,6:9]=(rgb[ok]/255-.5)/.28209479
D[:,54]=1.8
D[:,55:58]=np.log([.0028,.0028,.00065])
D[:,58]=1
np.savez_compressed('west_delta.npz',idx=idx,D=D)
import re
out='west.ply'
with open(out,'wb') as file:
 file.write(re.sub(b'element vertex [0-9]+',b'element vertex '+str(len(A)+len(D)).encode(),header))
 for i in range(0,len(A),200000):
  chunk=A[i:i+200000].copy()
  j=idx[(idx>=i)&(idx<i+len(chunk))]
  chunk[j-i,54]=np.where(sky[j],-8,chunk[j-i,54]-1.25)
  chunk.tofile(file)
 D.tofile(file)
for n in [5,12,21,31,52,71]:render(n,'west'+str(n),1280,model=out)
# fit
from view import *
from axis import *
from scipy.ndimage import gaussian_filter
import re
source=Path('render.cpp').read_text().replace('int r,t;','int r,t,id;').replace('V.push_back(g);','g.id=i;V.push_back(g);')
source=source.replace('vector<S> V;',"""
 vector<float> residual(W*H*3),acc(4*n);
 ifstream("err.dat",ios::binary).read((char*)residual.data(),12*W*H);
 vector<char> mask(n);
 ifstream("mask.dat",ios::binary).read(mask.data(),n);
 vector<S> V;""").replace('p.w*=1-alpha;',"""
 if(mask[g.id] && p.w*alpha>.001){
 for(int k=0;k<4;k++){
 float h=p.w*alpha*(k==3?1:residual[3*(j*W+i)+k]);
 #pragma omp atomic
 acc[g.id*4+k]+=h;
 }}
 p.w*=1-alpha;""").replace('ofstream out(','''ofstream("acc.dat",ios::binary).write((char*)acc.data(),16*n);
 ofstream out(''')
Path('fit.cpp').write_text(source)
subprocess.run('g++ -O3 -march=native -fopenmp fit.cpp -o fit'.split(),check=True)
exec(Path('view.py').read_text().split("if __name__")[0].replace('./render','./fit').replace('def render','def grad'))
header,B=read('west.ply')
B=np.memmap('west.ply',offset=len(header),dtype='<f4',mode='r+').reshape(-1,62)
_,A=read('zhangbei_3dgs_leveled.ply')
x,y,z=xyz(B).T
idx=np.load('west_delta.npz')['idx']
B[idx,54]=A[idx,54]
mask=(x>-7.1)&(x<-6.04)&(abs(y)<1.64)&(z>-.26)&(z<.33)
mask.tofile('mask.dat')
J=np.flatnonzero(mask)
base=B[J,6:9].copy()
for step in range(2):
 total=np.zeros((len(J),4))
 for n in [5,12,21]:
  im=np.asarray(Image.open(('west' if step==0 else 'mid')+str(n)+'.png'),float)
  ref=np.asarray(Image.open('images/DJI_0106/DJI_0106_%04d.jpg'%n).resize((1280,720),Image.Resampling.LANCZOS),float)
  np.clip(ref-im,-42,42).astype('f').tofile('err.dat')
  grad(n,'tmp',1280,model='west.ply')
  total+=np.memmap('acc.dat','f',mode='r').reshape(-1,4)[J]
 B[J,6:9]=base+np.clip(B[J,6:9]-base+1.3*total[:,:3]/(total[:,3:]+.6)/72,-.57,.57)
 B.flush()
 for n in [5,12,21]:render(n,'mid'+str(n),1280,model='west.ply')
for n in [31,52,71]:render(n,'mid'+str(n),1280,model='west.ply')
# extra
from view import *
for n in [24,12,21]:
 for t,p in [('before','zhangbei_3dgs_leveled.ply'),('after','west.ply')]:
  render(n,t+str(n),1280,*({24:(0,0),12:(.2,.07),21:(-.24,.06)}[n]),model=p)
# check
from view import *
for n in [5,12,21,31,52,71]:
 ref=Image.open('images/DJI_0106/DJI_0106_%04d.jpg'%n).resize((1280,720),Image.Resampling.LANCZOS)
 box={5:(350,340,850,504),12:(330,360,870,555),21:(250,314,1020,653)}.get(n)
 row=[]
 for t in ['raw','mid']:
  im=Image.open(t+str(n)+'.png')
  a=(np.asarray(im,float)-np.asarray(ref))**2
  ps=lambda x:round(float(10*np.log10(255**2/x.mean())),4)
  row.append(ps(a))
  if box:
   l,b,r,d=box
   row.append(ps(a[b:d,l:r]))
 print(n,row)
# hold
from view import *
ref=np.asarray(Image.open('images/DJI_0106/DJI_0106_0024.jpg').resize((1280,720),Image.Resampling.LANCZOS),float)
for t in ['before','after']:
 a=(ref-np.asarray(Image.open(t+'24.png')))**2
 print(t,[round(10*np.log10(255**2/i.mean()),4) for i in (a,a[300:680,200:1080])])
# compare
from PIL import Image,ImageDraw
out=Image.new('RGB',(1440,772),'#122233')
d=ImageDraw.Draw(out)
for i,n in enumerate([5,12,21]):
 for j,t in enumerate(['raw','mid']):
  im=Image.open(t+str(n)+'.png')
  l,b=[(228,282),(240,316),(275,333)][i]
  out.paste(im.crop((l,b,l+716,b+221)),(j*724,i*258+30))
  d.text((j*724+8,i*258+5),'DJI 0106 / %04d     '%n+['ORIGINAL','V3.3'][j],fill='white',font_size=16)
out.save('comparison.png')
# pack
from axis import *
import hashlib
_,A=read('zhangbei_3dgs_leveled.ply')
_,B=read('west.ply')
idx=np.flatnonzero((A[:,6:9]!=B[:len(A),6:9]).any(1))
with open('west.ply','rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
print(len(idx),sha)
np.savez_compressed('delta.npz',idx=idx,dc=B[idx,6:9],D=B[len(A):],sha=sha)
