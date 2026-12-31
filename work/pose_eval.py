from native_gh import *
import numpy as np,io
from scipy.spatial.transform import Rotation
from scipy.interpolate import BSpline
from ghoul_metrics import nodes
bind={};par={}
def descend(i,mat,parent):
 if i not in nodes:return
 k,x,kids=nodes[i];w=mat@x;bind[k]=w;par[k]=parent
 for child in kids:descend(child,w,k)
descend(0,np.eye(4),None)
d,fix,t=unpack(919)
parents=st.unpack_from('<65h',d,fix[536])
names=[d[fix[fix[552]+16*i]:].split(b'\0')[0].decode() for i in range(65)]
names=[next(k for k in bind if k.lower()==s.lower()) for s in names]
rest=np.frombuffer(d,'<f4',65*12,fix[568]).reshape(65,12)
def fk(tr,qu):
 mat=np.tile(np.eye(4),(*tr.shape[:-1],1,1))
 mat[...,:3,:3]=Rotation.from_quat(qu.reshape(-1,4)).as_matrix().reshape(*tr.shape[:-1],3,3)
 mat[...,:3,3]=tr
 for i,j in enumerate(parents):
  if j>=0:mat[...,i,:,:]=mat[...,j,:,:]@mat[...,i,:,:]
 return mat
def decode(j):
 d,f,t=unpack(j);a=t['hkaSplineCompressedAnimation']
 dur,nt=st.unpack_from('<fI',d,a+20);nf,nb=st.unpack_from('<II',d,a+56)
 assert nb==1 and nt==65 and st.unpack_from('<65h',d,f[t['hkaAnimationBinding']+32])==tuple(range(65))
 n=st.unpack_from('<I',d,a+160)[0];start=f[a+152];r=io.BytesIO(d[start:start+n])
 masks=list(st.iter_unpack('4B',r.read(260)))
 def read(fmt):return st.unpack('<'+fmt,r.read(st.calcsize('<'+fmt)))
 def pad():r.seek((-r.tell())%4,1)
 def header():
  count,degree=read('HB');count+=1
  knots=list(r.read(count+degree+1))
  assert 0<=degree<=4 and sorted(knots)==knots,(count,degree,knots[:8],r.tell())
  return count,lambda cp: BSpline(knots,cp,degree)(np.arange(nf))
 def quat():
  w=int.from_bytes(r.read(5),'little')
  q=[(((w>>(12*z))&4095)-2047)*(.70710678118655/2047) for z in range(3)]
  q.insert((w>>36)&3,(-1 if w&(1<<38) else 1)*np.sqrt(max(0,1-np.dot(q,q))))
  return q
 tr=np.zeros((nf,nt,3));qu=np.zeros((nf,nt,4));qu[:,:,3]=1
 for i,(mode,v,q,scale) in enumerate(masks):
  assert mode==69 and scale==0
  if v&240:count,sample=header();pad()
  ranges={}
  for z in range(3):
   if v&(16<<z):ranges[z]=read('ff')
   elif v&(1<<z):tr[:,i,z]=read('f')[0]
  if ranges:
   values=np.array(read(str(count*len(ranges))+'H')).reshape(count,-1)
   for k,(z,(lo,hi)) in enumerate(ranges.items()):tr[:,i,z]=sample(lo+values[:,k]*(hi-lo)/65535)
  pad()
  if q&240:
   count,sample=header();qu[:,i]=sample([quat() for _ in range(count)])
  elif q:qu[:,i]=quat()
  pad()
 print(j,nf,dur,'tail',n-r.tell(),'qmin',np.linalg.norm(qu,axis=2).min())
 assert 0<=n-r.tell()<16
 return fk(tr,qu)
if __name__=='__main__':
 ref=fk(rest[:,:3],rest[:,4:8])
 print(names[:27],set(names)-set(bind))
 for k in ['Pelvis','HEAD','LFOOT','LUpperArm','LUPPERARM','LForeArm2']:
  if k in names: print(k,ref[names.index(k),:3,3],bind[k][:3,3],np.max(abs(ref[names.index(k)]-bind[k])))
 for j in [907,830]:
  x=decode(j)
  for k in ['Root','COM','HEAD','LFOOT','LHAND']:
   if k in names:print(k,x[::15,names.index(k),:3,3].round(1))

