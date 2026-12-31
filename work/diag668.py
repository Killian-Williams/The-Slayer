import runhk as hk
from runrig import *
from pathlib import Path
dest=Path('../outputs/SlayerDiagonal668')
dest.mkdir(exist_ok=True)
assert not (dest/'Install.json').exists()
forward=fk(hk.tr,hk.Q)
from scipy.spatial.distance import cdist

def metrics(X,travel):
 y=skin(X)
 ft=[min(blade(s,'CALF'),key=lambda i:v[i,2]) for s in 'LR']
 feet=y[:,ft]+travel[:,None,:3]
 repeat=np.concatenate([feet[:-1],feet+travel[-1,:3]])
 drift=[]
 for k,a,b in [(0,2,10),(1,10,17)]:
  pts=repeat[a:b,k];drift.append([float(pdist(pts[:,:2]).max()),float(abs(pts[:,2]).max())])
 r=length(y)[:,survive]/length(v)[survive]
 legs=[i for i,z in enumerate(body['weights']) if any(k[1:] in ('THIGH','CALF','FOOT') and a>.25 for k,a in z.items())]
 arms=sum([blade(s,'ForeArm2') for s in 'LR'],[])
 gap=min(cdist(frame[arms],frame[legs]).min() for frame in y)
 return dict(stance=drift,floor=float(abs(y[:,:,2].min(1)).max()),strain=[float(r.min()),float(r.max())],armLegGap=float(gap),armFloor=float(y[:,arms,2].min()),step=float(np.linalg.norm(np.diff(y,axis=0),axis=2).max()))
def build(index):
 global travel
 sign=1 if index==885 else -1
 travel=reference(index)[:,:3].astype(float)
 yaw=lambda a:Rotation.from_euler('z',sign*a,degrees=True).as_matrix()
 print('path error',abs(reference(909)[:,:3]@yaw(45).T-travel).max())
 for i in D:
  angle={3:45,4:45,5:45,8:45,9:45,12:45,13:44,14:27,15:10,21:5,43:5,16:5}.get(i,0)
  D[i]=yaw(angle)@forward[:,i,:3,:3]@R[i].T
 # parent buffer orientation converts COM translations to world space
 P[:,1]=(forward[:,2,:3,3]@yaw(45).T-p[2])/48+B[1,:3,3]@C.T
 tr,Q,X=pose(D)
 print('COM',X[0,2,:3,3],forward[0,2,:3,3]@yaw(45).T)
 print(index,metrics(X,travel))
 return tr,Q,X
if __name__=='__main__':
 print('original',metrics(forward,reference(909)[:,:3]))
 for j in (885,886):build(j)
