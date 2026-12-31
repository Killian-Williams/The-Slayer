from srcattack import *
from scipy.spatial.transform import Slerp
M=json.load(open(src/'motions/2.json'))
T=np.linspace(0,M['info']['Duration'],26)
def sample(M,T):
 W=np.tile(np.eye(4),(len(T),29,1,1))
 for i,b in enumerate(bones):
  a=M['tracks'][str(b['Id'])];k=np.reshape(a['Keys'],(-1,a['Stride']))
  t=T.clip(k[0,0],k[-1,0])
  q=Rotation.from_quat(k[:,1:5])
  W[:,i,:3,:3]=(Slerp(k[:,0],q)(t) if len(k)>1 else q).as_matrix()
  W[:,i,:3,3]=np.array([np.interp(t,k[:,0],y) for y in k[:,5:].T]).T if k.shape[1]==8 else a['Rest']
  if i:W[:,i]=W[:,b['Parent']]@W[:,i]
 return W
W=sample(M,T)
if __name__=='__main__':
 for i in (0,1,7,8,9,11,13,14,15,16,18,22,24,28):print(i,W[::5,i,:3,3].round(2).tolist())
 print(B[1],W[0,1])
