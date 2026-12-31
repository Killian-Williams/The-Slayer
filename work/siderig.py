from motion2 import *
from evaluate import *

import sys
slots={883:'RunLeft',882:'RunRight',908:'RunBackward',874:'RunBackwardLeft',875:'RunBackwardRight'}
jidx=int(sys.argv[1]);name=slots[jidx]
out=src.parent/'SlayerDirectional668'
out.mkdir(exist_ok=True)
assert not (out/'Install.json').exists()
travel=reference(jidx)[:,:3].astype(float)
N=len(travel);n=N-1
native=decode(jidx)
left,right=(3,15) if jidx==883 else (20,5) if jidx==882 else (6,15)
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Slerp

import runhk as hk
times=(np.arange(N)-left)%n
h=(right-left)%n
phi=PchipInterpolator([-n,h-n,0,h,n,n+h,2*n],[-15,-7,0,8,15,23,30])(times)
phase=(phi+2)%15
rot=fk(hk.tr,hk.Q)[:,:,:3,:3]
ref=fk(rest[:,:3],rest[:,4:8]);R=ref[:,:3,:3];p=ref[:,:3,3]
g=json.load(open('joint.json'));body=g['Body_2']
v[:]=body['vertices'];w[:]=[[z.get(k,0) for k in groups] for z in body['weights']]
keys=[3,4,5,8,9,12,13,14,15,16,17,21,22,25,26,43,44,47,48]
D={}
angle={883:32,882:-32,874:-24,875:24,908:0}[jidx]
for i in keys:
 a=Slerp(np.arange(16),Rotation.from_matrix(rot[:,i]@R[i].T))(phase).as_matrix()
 yaw=angle*({12:.85,13:.7,14:.42,15:.2,16:.1}.get(i,1 if i<=9 else 0))
 D[i]=Rotation.from_euler('z',yaw,degrees=True).as_matrix()@a
def pose(D):

 Q=np.tile(rest[:,4:8],(N,1,1)).astype(float);tr=np.tile(rest[:,:3],(N,1,1)).astype(float)
 tr[:,2]+=(native[:,2,:3,3]-p[2])@R[1];tr[-1,2]=tr[0,2]
 for i,A in D.items():
  parent=D.get(parents[i],np.eye(3))
  Q[:,i]=Rotation.from_matrix(np.swapaxes(parent@R[parents[i]],-1,-2)@A@R[i]).as_quat()
 X=fk(tr,Q)
 z=skin(X)[:,:,2].min(1)
 tr[:,2]-=z[:,None]*R[1,2]
 X=fk(tr,Q)
 return tr,Q,X
