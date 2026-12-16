"""Split a local synced file into private Drive chunks without modifying the original."""
import hashlib, json, sys
from pathlib import Path

def split(src, out, size=128*1024*1024):
    out.mkdir(exist_ok=True, parents=True)
    parts=[]
    digest=hashlib.sha256()
    manifest=out/(src.name+'.json')
    if manifest.exists():
        raise FileExistsError(manifest)
    with src.open('rb') as f:
        while data:=f.read(size):
            target=out/(src.name+'.part%04d'%len(parts))
            with target.open('xb') as g:
                g.write(data)
            digest.update(data)
            parts.append([target.name,len(data),hashlib.sha256(data).hexdigest()])
    with manifest.open('x') as g:
        json.dump(dict(name=src.name,sha256=digest.hexdigest(),parts=parts),g,indent=2)

if __name__=='__main__':
    split(Path(sys.argv[1]),Path(sys.argv[2]))
