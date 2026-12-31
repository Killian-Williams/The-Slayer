from fo import *
import io
def resource(archive,suffix):
 with (data/('Fallout4 - '+archive+'.ba2')).open('rb') as f:
  _,ver,_,n,pos=st.unpack('<4sI4sIQ',f.read(24));f.seek(pos)
  for j in range(n):
   name=f.read(int.from_bytes(f.read(2),'little')).decode('latin1').lower().replace(chr(92),'/')
   if name.endswith(suffix.lower()):
    f.seek(24+36*j+16);p,z,l=st.unpack('<QII',f.read(16));f.seek(p);return zlib.decompress(f.read(z)) if z else f.read(l)
def readnif(raw):
 s=io.BytesIO(raw)
 def u(fmt):return st.unpack('<'+fmt,s.read(st.calcsize('<'+fmt)))
 def n():return u('I')[0]
 def name():return s.read(n()).decode('latin1')
 s.readline();_,_,_,count,ver=u('IBIII')
 for _ in range(4):s.read(u('B')[0])
 types=[name() for _ in range(u('H')[0])]
 typ=u(str(count)+'H');sizes=u(str(count)+'I')
 ns,mx=u('II');strings=[name() for _ in range(ns)]
 assert n()==0
 return strings,[(types[k],s.read(size)) for k,size in zip(typ,sizes)],s.read()
if __name__=='__main__':
 ss,blocks,tail=readnif(resource('Meshes','/feralghoulbase.nif'))
 print(ss[:60],tail)
 for i,(t,b) in enumerate(blocks):
  if i<4 or t!='NiNode':print(i,t,len(b),b[:110].hex() if i<5 or t!='NiNode' else '')
 for i,h,b in records(master,[b'ARMO',b'ARMA']):
  if i in (0x6b4ed,0x6b4ee):print(hex(i),h.hex(),[(k,v[:50]) for k,v in fields(b)])
 for i,h,b in records(data/'HorrorPrototype.esp',[b'NPC_']):print([(k,v[:10]) for k,v in fields(b) if not k.startswith(b'AT')])
