from game_plugin import *
from examine import readnif
from evaluate import *
from game_plugin import original,esp,stage,live,sha,skin as skinID,addon,path
import numpy as np
def verify(rootdir):
 plugin=rootdir/esp.name
 assert sha(plugin)=='352289a6a2ae465a089d53685820078adcf491dc5fd80dff41159b08497dd0ae'
 tags=[b'TES4',b'ARMO',b'NPC_',b'CSTY',b'ARMA']
 r=list(records(plugin,tags));old=list(records(original,tags))
 assert [h[:4] for i,h,c in r]==tags and [i for i,h,c in r]==[0,skinID,0x1000800,0x1000801,addon]
 assert [val for t,val in fields(r[0][2]) if t==b'MAST']==[b'Fallout4.esm\0']
 assert r[3]==old[2]
 assert [(k,val) for k,val in fields(r[2][2]) if k!=b'WNAM']==[(k,val) for k,val in fields(old[1][2]) if k!=b'DOFT']
 assert dict(fields(r[2][2]))[b'WNAM']==pack('I',skinID) and dict(fields(r[1][2]))[b'MODL']==pack('I',addon)
 aa=dict(fields(r[4][2]));assert aa[b'MOD2']==aa[b'MOD3']==path
 ss,blocks,tail=readnif((rootdir/'Meshes'/path[:-1].decode()).read_bytes())
 assert len(blocks)==43 and tail==pack('II',1,0)
 count=0;nv=0;coords={};tally=0
 for i,(typ,b) in enumerate(blocks):
  if typ!='BSSubIndexTriShape':continue
  si,sh,al,desc,nt,nv0,size=st.unpack_from('<IIiQIHI',b,88)
  assert (si,sh,al,desc,size)==(i+1,i+3,-1,0x5b00050430208,nt*6+nv0*32)
  assert len(b)==118+size+44
  count+=nt;nv+=nv0
  assert max(st.unpack_from('<'+str(nt*3)+'H',b,118+nv0*32))<nv0
  inst=blocks[si][1];_,bi,n=st.unpack_from('<3I',inst);bon=blocks[bi][1]
  assert len(bon)==4+n*68
  kn=[]
  for j,ref in enumerate(st.unpack_from('<'+str(n)+'I',inst,12)):
   k=ss[st.unpack_from('<I',blocks[ref][1])[0]];kn.append(k)
   vals=st.unpack_from('<17f',bon,4+68*j)
   inv=np.eye(4);inv[:3,:3]=np.array(vals[4:13]).reshape(3,3);inv[:3,3]=vals[13:16]
   assert np.max(abs(bind[k]@inv-np.eye(4)))<.0001
  for q in st.iter_unpack('<6e8B4e4B',b[118:118+nv0*32]):
   assert abs(sum(q[14:18])-1)<.001 and max(q[-4:])<n and np.isfinite(q).all()
   coord=tuple(q[:3]);ww={kn[j]:val for j,val in zip(q[-4:],q[14:18]) if val}
   coords[coord]=ww
  shader=blocks[sh][1];mp=rootdir/ss[st.unpack_from('<I',shader,4)[0]]
  mat=mp.read_bytes();assert mat.startswith(b'BGSM\x02')
  pos=63
  for j in range(9):
   sz=st.unpack_from('<I',mat,pos)[0];pos+=4;fn=mat[pos:pos+sz-1].decode();pos+=sz
   if fn and not fn.lower().startswith('shared/'):
    tex=(rootdir/'Textures'/fn).read_bytes()
    assert tex[:4]==b'DDS ' and st.unpack_from('<I',tex,28)[0]>1
  assert len(mat)-pos==64+4+35+59
 assert count==2307
 print('PASS: 4 records, 5 skinned shapes,',count,'triangles',nv,'vertices')
 points=np.array(json.load(open('refit.json'))['Body_2']['vertices']).astype('f2').astype(float)
 v[:]=points;w[:]=[[coords[tuple(pt)].get(k,0) for k in groups] for pt in points]
 for j,x in clips.items():
  y=skin(x);rr=length(y)[:,survive]/length(v)[survive]
  print('packed',j,'ground',y[:,:,2].min(),'stretch',rr.min(),rr.max(),(rr<.5).sum(),(rr>1.5).sum())
if __name__=='__main__':verify(stage)
