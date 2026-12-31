import native_gh as ng
from pose_eval import *
import json
from hk866 import pack
from hashlib import sha256
def sha(path):return sha256(path.read_bytes()).hexdigest()
out=pathlib.Path('../outputs/SlayerRun668')
dest=out/'RunForward.hkx'
src=json.load(open(out/'RunForward.json'))
assert src['names']==names and tuple(src['parents'])==parents
tr=np.array(src['translations']);Q=np.array(src['xyzw'])
N=len(tr);dur=(N-1)/30
assert N==16 and np.isfinite(tr).all() and np.allclose(np.linalg.norm(Q,axis=-1),1)
def encode(index):
 masks=bytearray();body=bytearray()
 def pad():body.extend(bytes(-len(body)%4))
 def header():
  body.extend(pack('HB',N-1,1)+bytes([0,*range(N),N-1]))
 def quat(q):
  k=int(abs(q).argmax());c=np.rint(np.delete(q,k)*(2047*np.sqrt(2))+2047).astype(int)
  assert min(c)>=0 and max(c)<=4094
  return (sum(int(i)<<(12*j) for j,i in enumerate(c))+(k<<36)+(int(q[k]<0)<<38)).to_bytes(5,'little')
 for i in range(65):
  t=tr[:,i];q=Q[:,i];dynamic=np.ptp(t,axis=0)>1e-5
  posmask=sum((16 if dynamic[j] else int(abs(t[0,j])>1e-6))<<j for j in range(3))
  varied=np.ptp(q,axis=0).max()>1e-6
  rotmask=240 if varied else sum(int(abs(q[0,j]-(j==3))>1e-6)<<j for j in range(4))
  masks.extend([69,posmask,rotmask,0])
  if dynamic.any():header();pad()
  samples=[]
  for j,x in enumerate(t.T):
   if dynamic[j]:
    body.extend(pack('ff',x.min(),x.max()));samples.append(np.rint((x-x.min())/np.ptp(x)*65535))
   elif posmask&(1<<j):body.extend(pack('f',x[0]))
  if samples:body.extend(np.array(samples).T.astype('<u2').tobytes());pad()
  if varied:header();body.extend(b''.join(map(quat,q)))
  elif rotmask:body.extend(quat(q[0]))
  pad()
 payload=masks+body
 old=clip(index);p,l,g,v,r,e,end=st.unpack_from('<7I',old,228)
 d,f,t=unpack(index)
 frame=t['hkaDefaultAnimatedReferenceFrame']
 assert N in (16,20,24,28) and f[456]==3168 and t['hkaAnimationBinding']==frame+96+16*N
 assert st.unpack_from('<I',d,360)[0]==N and st.unpack_from('<f',d,324)[0]==np.float32(dur)
 tags=[d[f[k]:].split(bytes(1))[0] for k in (2056,2072)]
 assert tags==([b'FootLeft',b'FootRight'] if N in (16,24) else [b'FootRight',b'FootLeft'])
 a=bytearray(d[:3168])
 st.pack_into('<I',a,3152,len(payload))
 payload.extend(bytes(-len(payload)%16))
 st.pack_into('<II',a,464,len(payload),len(payload)|0x80000000)
 a.extend(payload);delta=len(a)-frame
 a.extend(d[frame:])
 move=lambda x:x+(delta if x>=frame else 0)
 shift=len(a)-l
 assert shift==delta
 buf=bytearray(old[:p])+a+old[p+l:]
 st.pack_into('<6I',buf,232,*[n+shift for n in [l,g,v,r,e,end]])
 for start,stop,size,inds in [(l,g,8,[0,4]),(g,v,12,[0,8]),(v,r,12,[0])]:
  for i in range(p+start+shift,p+stop+shift-size+1,size):
   if buf[i:i+4]==b'\xff'*4:break
   for off in inds:st.pack_into('<I',buf,i+off,move(st.unpack_from('<I',buf,i+off)[0]))
 return buf
def test(file):
 raw=file.read_bytes()
 ng.clip=lambda j:raw if j==-1 else clip(j)
 d,f,t=unpack(-1);a=t['hkaDefaultAnimatedReferenceFrame']
 assert f[a+72]==a+96 and t['hkaAnimationBinding']==a+96+16*N
 assert all(0<=i<len(d) for i in list(f)+list(f.values())+list(t.values()))
 X=decode(-1);ref=fk(tr,Q)
 werr=np.linalg.norm(X[:,:,:3,3]-ref[:,:,:3,3],axis=2)
 print('error',werr.max(),werr.mean(),sha(file))
 assert werr.max()<.35
rel=pathlib.Path('Meshes/Actors/HorrorPrototype/Animations')
slots={909:'RunForward.hkx',884:'RunForwardVar1.hkx',902:'RunForwardVar2.hkx',901:'RunForwardVar3.hkx'}
def inject(raw,label):
 p,l,g,v,r,e,end=st.unpack_from('<7I',raw,228)
 assert (p,l,g,v,r,e,end)==(528,7232,7904,7984,8064,8064,8064)
 d=raw[p:p+l]
 events=[d[2048:2064],st.pack('<f12x',.14),st.pack('<f12x',.20),d[2064:2080]]
 tags=[b'FootLeft',label,b'_test',b'FootRight']
 assert d[2080:2112]==b'FootLeft'.ljust(16,b'\0')+b'FootRight'.ljust(16,b'\0')
 nd=bytearray(d[:2048]+b''.join(events)+b''.join(s.ljust(16,b'\0') for s in tags)+d[2112:])
 st.pack_into('<II',nd,496,4,0x80000004)
 def mv(x):return x+64 if x>=2112 else x
 loc=bytearray()
 for i,k in st.iter_unpack('<ii',raw[p+l:p+g]):
  if i<0 or i==2072:continue
  if i==2056:
   for j in range(4):loc.extend(st.pack('<ii',2056+16*j,2112+16*j))
  else:loc.extend(st.pack('<ii',mv(i),mv(k)))
 loc.extend(b'\xff'*(-len(loc)%16))
 assert len(loc)==g-l+16
 def fix(start,stop,glob):
  b=bytearray(raw[p+start:p+stop])
  for j in range(0,len(b)-11,12):
   i,s,k=st.unpack_from('<iii',b,j)
   if i<0:break
   st.pack_into('<iii',b,j,mv(i),s,mv(k) if glob and s==2 else k)
  return b
 buf=bytearray(raw[:p])+nd+loc+fix(g,v,True)+fix(v,r,False)+raw[p+r:]
 st.pack_into('<6I',buf,232,l+64,*[x+80 for x in (g,v,r,e,end)])
 assert len(buf)==p+end+80
 return buf,tags,events

if __name__=='__main__':
 folder=out/'Data'/rel
 folder.mkdir(exist_ok=True,parents=True)
 for i,(index,name) in enumerate(slots.items()):
  file=folder/name
  buf,tags,events=inject(encode(index),('HP668_Run'+str(i)).encode())
  file.write_bytes(buf)
  test(file)
  d,f,t=unpack(-1)
  assert all(d[f[2056+16*k]:].split(bytes(1))[0]==tag for k,tag in enumerate(tags))
