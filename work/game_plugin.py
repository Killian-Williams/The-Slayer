from appearance import *
import hashlib
original=pathlib.Path('../outputs/Recovery2/HorrorPrototype.esp')
live=data/original.name
esp=stage/live.name
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(original)=='0aee4688d152abb0102d90956b17c51196aaa84333a7f357bee7ef1ab0346f21'
skin,addon=0x01000802,0x01000803
path=z(r'Actors\HorrorPrototype\CharacterAssets\Body.nif')
def u(x):return pack('I',x)
def field(t,v):return t+pack('H',len(v))+v
def record(tag,i,body,ver=131):
 return pack('4sIIIIHH',tag,len(body),0,i,0,ver,0)+body
def group(tag,i,b,version=131):
 r=record(tag,i,b,version)
 return b'GRUP'+u(24+len(r))+tag+bytes(12)+r
def create():
 (_,_,hdr),(aid,_,npc),(cid,ch,cs)=list(records(original,[b'TES4',b'NPC_',b'CSTY']))
 header=record(b'TES4',0,b''.join(field(t,pack('fII',1.,8,0x804) if t==b'HEDR' else v) for t,v in fields(hdr)))
 body=b''
 for t,v in fields(npc):
  if t==b'DOFT':continue
  body+=field(t,v)
  if t==b'RNAM':body+=field(b'WNAM',u(skin))
 race=u(0x6b4ec)
 armor=field(b'EDID',z('HP_PrivateSkin'))+field(b'OBND',bytes(12))+field(b'BOD2',u(8))+field(b'RNAM',race)+field(b'DESC',bytes(4))+field(b'INDX',bytes(2))+field(b'MODL',u(addon))+field(b'DATA',bytes(10))+field(b'FNAM',bytes(8))
 aa=field(b'EDID',z('HP_PrivateBody'))+field(b'BOD2',u(8))+field(b'RNAM',race)+field(b'DNAM',pack('12B',0,0,0,0,2,0,0,23,0,0,0,0))+field(b'MOD2',path)+field(b'MOD3',path)+field(b'SNDD',u(0x98180))
 esp.write_bytes(header+group(b'ARMO',skin,armor)+group(b'NPC_',aid,body)+group(b'CSTY',cid,cs,st.unpack_from('<H',ch,20)[0])+group(b'ARMA',addon,aa))
 print(esp,sha(esp))
if __name__=='__main__':create()
