import struct as st,zlib,pathlib
root=pathlib.Path(r'C:\Program Files (x86)\Steam\steamapps\common\Fallout 4')
data=root/'Data'
def records(path,groups):
 with path.open('rb') as f:
  while h:=f.read(24):
   t,n=st.unpack_from('<4sI',h)
   if t==b'GRUP':
    if h[8:12] not in groups:f.seek(n-24,1)
    continue
   b=f.read(n)
   if t not in groups:continue
   if st.unpack_from('<I',h,8)[0]&0x40000:b=zlib.decompress(b[4:])
   yield st.unpack_from('<I',h,12)[0],h,b
def fields(b):
 i=0
 while i<len(b):
  t,n=st.unpack_from('<4sH',b,i);i+=6
  yield t,b[i:i+n];i+=n
 assert i==len(b)
master=data/'Fallout4.esm'
if __name__=='__main__':
 for id,h,b in records(master,[b'TES4',b'NPC_',b'CSTY']):
  if id in [0,0x11669d,0x758ad] or b'csferalghoul\0' in b[:80].lower():
   print(hex(id),h.hex(),[(t.decode(),v.hex() if len(v)<44 else len(v)) for t,v in fields(b) if t not in [b'ONAM',b'OFST']][:65])
