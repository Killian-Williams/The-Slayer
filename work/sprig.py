from motion2 import *
from evaluate import *
from scipy.optimize import least_squares
import sys
jidx=int(sys.argv[1])
assert jidx in (899,894)
name='SprintForward'+('Var1' if jidx==894 else '')
out=src.parent/'SlayerSprint668';out.mkdir(exist_ok=True)
M=json.load(open(src/'motions/668.json'));right,left,countR,countL=(6,17,7,6) if jidx==899 else (8,16,6,6)
from scipy.interpolate import PchipInterpolator
frames=np.array([right,left,right+19,left+19])
phi=PchipInterpolator(np.r_[frames[:2]-19,frames],np.r_[-7,0,8,15,23,30]/15)(np.arange(20))
T=(phi%1)*M["info"]["Duration"]
T[-1]=T[0]
W=sample(M,T)
C=Rotation.from_euler('x',90,degrees=True).as_matrix()
S=C@W[:,:,:3,:3]@np.linalg.inv(B[:,:3,:3])@C.T
P=W[:,:,:3,3]@C.T
travel=P[:,0].copy()*48
travel[:,2]=0
P=P-travel[:,None]/48
travel=reference(jidx)[:,:3].astype(float)
ref=fk(rest[:,:3],rest[:,4:8]);R=ref[:,:3,:3];p=ref[:,:3,3]
g=json.load(open('joint.json'));body=g['Body_2']
v[:]=body['vertices'];w[:]=[[z.get(k,0) for k in groups] for z in body['weights']]
def unit(a):return a/np.linalg.norm(a,axis=-1,keepdims=True)
def align(a,b):
 a,b=unit(a),unit(b)
 return Rotation.from_quat(np.column_stack([np.cross(a,b),1+(a*b).sum(-1)])).as_matrix()
def mv(A,b):return (A@b[...,None])[...,0]
D={3:S[:,20],12:S[:,3],13:S[:,3],14:S[:,5],15:S[:,6],16:S[:,17],17:S[:,18]}
for s,j,h,l in [('L',8,22,4),('R',13,44,8)]:
 D[h-1]=S[:,j-1]
 for i,b,end in [(h,j,j+1),(h+3,j+1,j+3),(l,21+l-4,22+l-4),(l+1,22+l-4,24+l-4)]:
  d=p[i+(3 if i==h else 1)]-p[i]
  A=S[:,b]
  D[i]=align(mv(A,d),P[:,end]-P[:,b])@A
 D[h+4]=D[h+3]
def pose(D):
 Q=np.tile(rest[:,4:8],(20,1,1)).astype(float);tr=np.tile(rest[:,:3],(20,1,1)).astype(float)
 tr[:,2]+= (P[:,1]-B[1,:3,3]@C.T)@R[1]*48
 for i,A in D.items():
  parent=D.get(parents[i],np.eye(3))
  Q[:,i]=Rotation.from_matrix(np.swapaxes(parent@R[parents[i]],-1,-2)@A@R[i]).as_quat()
 X=fk(tr,Q)
 z=skin(X)[:,:,2].min(1)
 tr[:,2]-=z[:,None]*R[1,2]
 X=fk(tr,Q)
 return tr,Q,X
