from fo import *
def clip(q):
 with (data/'Fallout4 - Animations.ba2').open('rb') as f:
  sig,ver,k,n,pos=st.unpack('<4sI4sIQ',f.read(24));assert ver==1
  f.seek(pos)
  for j in range(n):
   name=f.read(int.from_bytes(f.read(2),'little')).decode('latin1').lower().replace(chr(92),'/')
   if '/feralghoul/' not in name:continue
   if q is None:
    if any(t in name for t in ['walk','skeleton','attack3']):print(j,name)
   elif j==q:
    f.seek(24+36*j+16);off,z,l=st.unpack('<QII',f.read(16));f.seek(off)
    return zlib.decompress(f.read(z)) if z else f.read(l)
if __name__=='__main__':
 clip(None)
 b=clip(830);print(len(b),b[:80],b[80:128])
 import re
 print(re.findall(rb'hka\w+',b)[:25])
def unpack(j):
 b=clip(j)
 cl=st.unpack_from('<I',b,100)[0]
 p,l,g,v,r,e,end=st.unpack_from('<7I',b,228)
 d=b[p:p+l]
 local={x:y for x,y in st.iter_unpack('<2i',b[p+l:p+g]) if x>=0}
 typ={b[cl+y:].split(b'\0')[0].decode():x for x,_,y in st.iter_unpack('<3i',b[p+v:p+v+((r-v)//12)*12]) if x>=0}
 return d,local,typ
