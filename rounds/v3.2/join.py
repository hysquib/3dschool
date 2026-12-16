from pathlib import Path
from hashlib import sha256
import sys
def sums(key):
 return {f:h for h,f in (l.split() for l in Path('SHA256SUMS.'+key+'.txt').read_text().splitlines())}
parts=sums('parts')
for f,h in sums('originals').items():
 if sys.argv[1:] and not any(s in f for s in sys.argv[1:]):continue
 assert Path(f).name==f
 paths=sorted(n for n in parts if n.startswith(f+'.part'))
 a=sha256()
 with open(f+'.tmp','wb') as out:
  for i,n in enumerate(paths,1):
   assert n==f+'.part%03d'%i
   data=Path(n).read_bytes()
   assert sha256(data).hexdigest()==parts[n],n
   out.write(data);a.update(data)
 assert a.hexdigest()==h
 Path(f+'.tmp').replace(f)
 print(f,len(paths),h,'OK')
