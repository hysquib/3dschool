import os,sys,json,subprocess
import numpy as np
from PIL import Image
from pathlib import Path
views=json.load(open('views.json'))
L=np.array(json.load(open('scene_transform.json'))['R_level']).T
def render(n,name,width=960,shift=0,rise=0,cut=.05,limit=5000,model='zhangbei_3dgs_leveled.ply',sh=True,zoom=1):
 (w,h,fx,fy,cx,cy),C,R=views['DJI_0106_%04d'%n]
 R=np.array(R);C=np.array(C)+R[0]*shift-R[1]*rise
 s=width/w;args=[width,round(h*s),s*fx*zoom,s*fy*zoom,s*cx,s*cy,*C,*R.ravel(),*(L if sh else np.eye(3)).ravel(),cut,limit*s]
 tmp=Path(name+'.ppm')
 subprocess.run(['./render',model,str(tmp)],input=(' '.join(map(str,args))+'\n').encode(),check=True)
 Image.open(tmp).save(name+'.png');tmp.unlink()
if __name__=='__main__':
 for n in sys.argv[1:]:render(int(n),n)
