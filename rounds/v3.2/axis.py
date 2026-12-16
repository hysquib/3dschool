import numpy as np,json
from pathlib import Path
def read(path):
 f=open(path,'rb');h=f.read(3000).split(b'end_header\n')[0]+b'end_header\n';f.close()
 return h,np.memmap(path,mode='r',offset=len(h),dtype='<f4').reshape(-1,62)
# Origin near tower. Positive longitudinal coordinate points into campus.
basis=np.array([[-.34,-.94042544,0],[.94042544,-.34,0],[0,0,1]],'f')
def xyz(a):return a[:,:3]@basis.T
if __name__=='__main__':
 from PIL import Image,ImageDraw
 h,a=read('sample.ply')
 x,y,z=xyz(a).T
 for i in range(-10,2):
  k=(abs(x-i)<.25)&(abs(y)<.45)
  print(i,k.sum(),np.percentile(z[k],[5,25,50,75,95]).round(2))
 im=Image.new('RGB',(1200,430),'#151a24')
 A=np.array(im)
 m=(x>-10)&(x<2)&(abs(y)<2)&(z<1.9)&(z>-.35)
 A[(210-y[m]*100).astype(int),((10+x[m])*100).astype(int)]=(127.5+a[m,6:9]*72).clip(0,255)
 im=Image.fromarray(A);d=ImageDraw.Draw(im)
 for i in range(12):d.text((i*100,210),str(i-10),'orange')
 im.save('plan.jpg',quality=94)
