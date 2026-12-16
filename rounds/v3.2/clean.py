from axis import *
import sys
header,A=read(sys.argv[1])
views=json.load(open("views.json"))
keep=np.zeros(len(A),bool)
for start in range(0,len(A),250000):
 p=A[start:start+250000];x,y,z=xyz(p).T
 roi=(x>-9.7)&(x<8)&(abs(y)<7.7)&(z>-.72)&(z<2.0)
 corridor=(abs(y)<.65)&(x<-.64)
 high=(z>.64)&corridor
 # Limit overhead outliers but keep bell, rooftops and trees
 high|=(z>1.34)&(abs(x)>.6)
 high|=(z>1.34)&(abs(y)>.65)
 high|=(x< -7.25)&(abs(y)<1.15)&(z>.18)
 size=np.max(p[:,55:58],axis=1)
 k=roi&~high&(size<np.log(.45))&np.isfinite(p).all(1)
 # Remove airborne splats above the photographed roofline, preserving the tower.
 k &= ~((z>1.02)&(x<-.73)&(abs(y)<3.6))
 k &= ~((z>.82)&(x<-.74)&(abs(y)<1.1))
 k &= ~((z>.41)&(x<-7.05)&(abs(y)<2.5))
 # DJI 0106 0005: projected cross-street crowd, limited to the entrance depth interval.
 (w,h,fx,fy,cx,cy),C,R=views['DJI_0106_0005']
 a,b,d=((p[:,:3]-C)@np.array(R).T).T
 u=(fx*a/d+cx)*500/w;v=(fy*b/d+cy)*500/w
 strip=(v>184-.052*(u-220))&(v<211-.052*(u-220))&(u>92)&(u<345)&(x<-6.54)&(x>-7.39)
 k &= ~strip
 keep[start:start+len(p)]=k
np.save('keep.npy',keep)
print('Retained',keep.sum(),'of',len(A))
import re
h=re.sub(b'element vertex [0-9]+',b'element vertex '+str(keep.sum()).encode(),header)
with open('axis.ply','wb') as f:
 f.write(h)
 for i in range(0,len(A),250000):A[i:i+250000][keep[i:i+250000]].tofile(f)
