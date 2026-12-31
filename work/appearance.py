from fo import *
import json,subprocess
from PIL import Image
stage=pathlib.Path('../outputs/SlayerTest/Data')
name='Actors/HorrorPrototype'
def dest(kind,path):
 p=stage/kind/name/path;p.parent.mkdir(parents=True,exist_ok=True);return p
def pack(fmt,*v):return st.pack('<'+fmt,*v)
def z(s):return s.encode()+bytes(1)
def string(s,zero=False):
 b=z(s) if zero else s.encode();return pack('I',len(b))+b
def material(t):
 metal=t==442
 diffuse=f'{name}/HP{t}_d.dds'
 normal='Shared/FlatFlat_n.dds'
 spec=f'{name}/HP{t}_s.dds'
 # FO4 BGSM v2. Tile UVs, opaque, depth test/write, no environment pass.
 b=bytearray(63)
 b[:8]=b'BGSM'+pack('I',2)
 st.pack_into('<I5fBII',b,8,3,0,0,1,1,1,0,6,7)
 b[41]=128;b[43]=b[44]=b[48]=1
 st.pack_into('<f',b,58,1)
 b+=b''.join(string(s,True) for s in [diffuse,normal,spec,'','','','','',''])
 a=bytearray(64)
 st.pack_into('<f',a,2,2.0)
 st.pack_into('<f',a,11,.5)
 a[15]=1
 st.pack_into('<12f',a,16,1,1,1,.85 if metal else .23,.7,5,*([-1]*6))
 b+=a+string('template/CreatureTemplate_Wet.bgsm',True)
 end=bytearray(59);st.pack_into('<f',end,2,1);end[11]=1
 st.pack_into('<3f',end,18,.5,.5,.5);st.pack_into('<f',end,54,1)
 b+=end
 dest('Materials',f'HP{t}.bgsm').write_bytes(b)
 return [diffuse,normal,'','','','','',spec,'','']
if __name__=='__main__':
 for t in [402,404,442,423]:
  material(t)
  img=Image.open(f'../outputs/SlayerMaterials/textures/{t}.png').convert('RGB')
  for suffix,im,fmt in [('d',img,'BC1_UNORM_SRGB'),('s',Image.new('RGB',img.size,(115,155,0) if t==442 else (30,55,0)),'BC5_UNORM')]:
   src=pathlib.Path(f'HP{t}_{suffix}.png');im.save(src)
   out=dest('Textures',src.stem+'.dds')
   cmd=[str(root/'Tools/Elric/texconv.exe'),'-m','0','-f',fmt,'-o',str(out.parent),str(src)]
   r=subprocess.run(cmd,capture_output=True)
   print(t,suffix,r.returncode,r.stdout[-190:],r.stderr[-90:])
   if r.returncode:break
  if r.returncode:break
