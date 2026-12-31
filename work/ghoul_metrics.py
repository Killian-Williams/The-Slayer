from fo import *
import io,numpy as np
with (data/'Fallout4 - Meshes.ba2').open('rb') as f:
 f.seek(115283426);buf=zlib.decompress(f.read(29725))
assert len(buf)==115386
s=io.BytesIO(buf)
def u(fmt):return st.unpack('<'+fmt,s.read(st.calcsize('<'+fmt)))
def n():return u('I')[0]
def name():return s.read(n()).decode('latin1')
s.readline();_,_,_,count,ver=u('IBIII')
for _ in range(4):s.read(u('B')[0])
types=[name() for _ in range(u('H')[0])]
typ=u(str(count)+'H');sizes=u(str(count)+'I')
ns,mx=u('II');strings=[name() for _ in range(ns)]
assert n()==0
nodes={}
for idx,size in enumerate(sizes):
 pos=s.tell()
 if types[typ[idx]]=='NiNode':
  label=strings[n()];s.read(4*n()+8)
  a=u('13f');s.read(4);kids=u(str(n())+'i')
  assert s.tell()==pos+size,(label,size,s.tell()-pos)
  t=np.eye(4);t[:3,3]=a[:3];t[:3,:3]=np.array(a[3:12]).reshape(3,3)*a[-1]
  nodes[idx]=label,t,kids
 s.seek(pos+size)
world={}
def trace(i,mat):
 if i not in nodes:return
 label,x,kids=nodes[i];w=mat@x;world[label]=w[:3,3]
 for k in kids:trace(k,w)
trace(0,np.eye(4))
if __name__=='__main__':
 for label,v in world.items():print(label,v.round(1))
