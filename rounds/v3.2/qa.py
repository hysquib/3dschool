from axis import *
from PIL import Image
import hashlib
h,a=read('zhangbei_3dgs_leveled.ply')
_,b=read('axis.ply')
k=np.load('keep.npy')
j=0
for i in range(0,len(a),200000):
 p=a[i:i+200000][k[i:i+200000]]
 assert p.tobytes()==b[j:j+len(p)].tobytes()
 j+=len(p)
assert j==len(b)
print('Identical retained records',j)
for n,label in [(52,'tower'),(5,'gate'),(31,'avenue'),(71,'side')]:
 gt=Image.open('images/DJI_0106/DJI_0106_%04d.jpg'%n)
 for suffix in ['_raw','']:
  im=Image.open(label+suffix+'.png')
  mse=np.mean((np.asarray(gt.resize(im.size),float)-np.asarray(im))**2)
  print(label+suffix,round(10*np.log10(255**2/mse),2))
