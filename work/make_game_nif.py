from appearance import *
from pose_eval import bind
import numpy as np
g=json.load(open('refit.json'))
ss=[];blocks=[]
def sid(s):
 if s not in ss:ss.append(s)
 return ss.index(s)
def add(t,b):blocks.append((t,b))
def xf(m):return [*m[:3,3],*m[:3,:3].flatten(),1]
def av(label,flags,m):
 return pack('IIiI13fi',sid(label),0,-1,flags,*xf(m),-1)
def sphere(v):
 centre=(v.min(0)+v.max(0))/2
 return [*centre,np.linalg.norm(v-centre,axis=1).max()+.1]
def norm(v):
 length=np.linalg.norm(v)
 return v/length if length>1e-5 else np.array([0.,0.,1.])
def enc(v):return np.clip(np.rint((np.array(v)+1)*127.5),0,255).astype('uint8').tobytes()
def vert(m,l,keys):
 i,uv,no,tangent,sign=l
 point=m['vertices'][i]
 n=norm(np.array(no));t=norm(np.array(tangent));bt=sign*np.cross(n,t)
 pairs=sorted([(v,keys.index(k)) for k,v in m['weights'][i].items()],reverse=True)
 assert 1<=len(pairs)<=4
 pairs+=[(0.,0)]*(4-len(pairs))
 return pack('6e',*point,bt[0],uv[0],1-uv[1])+enc([*n,bt[1]])+enc([*t,bt[2]])+pack('4e4B',*[p[0] for p in pairs],*[p[1] for p in pairs])
def shape(m,slot,texture,label):
 base=len(blocks)
 loops=[m['loops'][i] for k,tri in m['faces'] if k==slot for i in tri]
 keys=sorted({k for i,*_ in loops for k in m['weights'][i]})
 pool={};ids=[]
 for l in loops:
  raw=vert(m,l,keys)
  ids.append(pool.setdefault(raw,len(pool)))
 pts=np.array([m['vertices'][i] for i,*_ in loops])
 tri=len(ids)//3
 geo=b''.join(pool)+pack(str(len(ids))+'H',*ids)
 assert len(geo)==32*len(pool)+6*tri
 hdr=av(label,14,np.eye(4))+pack('4fIIiQ I H I',*sphere(pts),base+1,base+3,-1,0x0005b00050430208,tri,len(pool),len(geo))
 seg=pack('11I',tri,2,2,0,0,0xffffffff,0,0,tri,0xffffffff,0)
 add('BSSubIndexTriShape',hdr+geo+seg)
 add('BSSkin::Instance',pack('III',0,base+2,len(keys))+b''.join(pack('I',allkeys.index(k)+1) for k in keys)+pack('I',0))
 bones=pack('I',len(keys))
 for k in keys:
  inv=np.linalg.inv(bind[k])
  local=np.array([m['vertices'][i] for i,*_ in loops if k in m['weights'][i]])@inv[:3,:3].T+inv[:3,3]
  bones+=pack('17f',*sphere(local),*inv[:3,:3].flatten(),*inv[:3,3],1)
 add('BSSkin::BoneData',bones)
 path='Materials\\Actors\\HorrorPrototype\\HP%d.bgsm'%texture
 sh=pack('IIIiII4fI4fII',0,sid(path),0,-1,0x80400203,0x91,0,0,1,1,base+4,0,0,0,1,sid('template/CreatureTemplate_Wet.bgsm'),3)
 sh+=pack('18f',1,0,.55 if texture==442 else .25,1,1,1,.45 if texture==442 else .18,5,3.4028234e38,10,1,5,.8,.7,.3,1,1.2,.1)
 assert len(sh)==140
 add('BSLightingShaderProperty',sh)
 add('BSShaderTextureSet',pack('I',10)+b''.join(string(t) for t in material(texture)))
 print(label,tri,len(pool),len(keys))
allkeys=sorted({k for m in g.values() for d in m['weights'] for k in d})
kids=list(range(1,len(allkeys)+1))+[len(allkeys)+1+j*5 for j in range(5)]
add('NiNode',av('HP_Slayer',0x80000e,np.eye(4))+pack('I',len(kids))+pack(str(len(kids))+'I',*kids))
for k in allkeys:add('NiNode',av(k,14,bind[k])+pack('I',0))
for nm,ts in [('Body_2',[402,404,442]),('Head_157',[423,442])]:
 for i,t in enumerate(ts):shape(g[nm],i,t,nm+'_'+str(i))
types=list(dict.fromkeys(t for t,b in blocks))
nif=b'Gamebryo File Format, Version 20.2.0.7\n'+pack('IBIII',0x14020007,1,12,len(blocks),130)+bytes([1,0])*4
nif+=pack('H',len(types))+b''.join(string(x) for x in types)+b''.join(pack('H',types.index(t)) for t,b in blocks)+b''.join(pack('I',len(b)) for t,b in blocks)
nif+=pack('II',len(ss),max(map(len,ss)))+b''.join(string(x) for x in ss)+pack('I',0)+b''.join(b for t,b in blocks)+pack('II',1,0)
dest('Meshes','CharacterAssets/Body.nif').write_bytes(nif)
from examine import readnif
assert readnif(nif)==(ss,blocks,pack('II',1,0))
print('NIF verified',len(nif),len(blocks))
