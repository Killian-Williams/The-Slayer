from pose_eval import *
import json,pathlib
from scipy.spatial.distance import pdist
mesh=json.load(open('fit_mesh.json'))
m=mesh['Body_2'];v=np.array(m['vertices']);ed=np.array(m['edges'])
length=lambda x:np.linalg.norm(x[...,ed[:,0],:]-x[...,ed[:,1],:],axis=-1)
survive=length(v)>1
groups=sorted(set().union(*[set(x) for x in m['weights']]))
idx=[names.index(k) for k in groups]
w=np.array([[z.get(k,0) for k in groups] for z in m['weights']])
I=np.linalg.inv([bind[k] for k in groups])
def skin(trans):
 x=trans[:,idx]@I
 return np.einsum('tvij,vj->tvi',np.einsum('vg,tgij->tvij',w,x[:,:,:3,:],optimize=True),np.c_[v,np.ones(len(v))])
def blade(s,k):return [i for i in m['metal'] if m['weights'][i].get(s+k,0)>.999]
def reference(j):
 d,f,t=unpack(j);x=t['hkaDefaultAnimatedReferenceFrame'];return np.frombuffer(d,'<f4',st.unpack_from('<I',d,x+80)[0]*4,f[x+72]).reshape(-1,4)
clips={j:decode(j) for j in [907,830]}
if __name__=='__main__':
 print(groups)
 for j,x in clips.items():
  y=skin(x);ratio=length(y)[:,survive]/length(v)[survive];print(j,ratio.min(),ratio.max(),np.percentile(ratio,[1,99]))
  for s in 'LR':
   ids=blade(s,'CALF');a=v[ids];tip=a[a[:,2].argmin()];print(s,'tip',tip)
   for k in ('CALF','FOOT'):
    b=s+k;t=x[:,names.index(b)]@np.linalg.inv(bind[b])
    z=(t@np.r_[tip,1])[:,:3]+reference(j)[:,:3];print(k,'z',z[::3,2].round(2),'min',z[:,2].min(),'xy displacement near contact',np.linalg.norm(np.diff(z[:,:2],axis=0),axis=1)[z[:-1,2]<1].round(1))
   ids=blade(s,'ForeArm2');print('arm',s,y[:,ids,2].min(),y[[15,22]][:,ids,1].max(axis=1))
