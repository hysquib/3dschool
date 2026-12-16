"""Apply the v3.2 selection to the original leveled model. Standard Python only."""
import hashlib, pathlib, re, zlib
src=pathlib.Path('zhangbei_3dgs_leveled.ply')
dst=pathlib.Path('axis_restored.ply')
def digest(p):
 with p.open('rb') as f:
  h=hashlib.sha256()
  while data:=f.read(8388608):h.update(data)
  return h.hexdigest()
if digest(src)!='bb398669702e79f0c450a8bb74c1ef1a5a5bfc6567e7ff3dc606aa441e0a001b':raise ValueError('Source mismatch')
bits=zlib.decompress(pathlib.Path('selection.z').read_bytes())
assert len(bits)==7948994 and sum(bits)==3803683
with src.open('rb') as f,dst.open('xb') as g:
 h=f.read(3000).split(b'end_header\n')[0]+b'end_header\n'
 g.write(h.replace(b'7948994',b'3803683'));f.seek(len(h))
 for flag in bits:
  point=f.read(248)
  if flag:g.write(point)
if digest(dst)!='685a1a5f04f2342413e44f61b2739f4bd004b111cc7ffe29c341ee49a809f9a3':raise ValueError('Output mismatch')
print('Restored and verified',dst)
