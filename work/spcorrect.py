from sprig import *
import torch as t
t.set_num_threads(3)
f=lambda a:t.as_tensor(a,dtype=t.float32)
keys=sorted(D)
seed=np.load(name+'.npz')
pre=fk(seed['tr'],seed['Q'])
for i in D:D[i]=pre[:,i,:3,:3]@R[i].T
A=f(np.stack([D[i] for i in keys],1)[:-1])
z=A[:,5:,:,:2].clone().requires_grad_()
def matrices():
 a,b=z.unbind(-1);a=t.nn.functional.normalize(a,dim=-1)
 c=t.nn.functional.normalize(t.linalg.cross(a,b),dim=-1)
 return t.cat((A[:,:5],t.stack([a,t.linalg.cross(c,a),c],-1)),1)
# Linear skin Jacobian for absolute joint rotations, including offsets to descendants
J=np.zeros((len(v),len(keys),3))
for j,i in enumerate(idx):
 J[:,keys.index(i)]+=w[:,j,None]*(v-p[i])
 while parents[i] in keys:
  h=parents[i];J[:,keys.index(h)]+=w[:,j,None]*(p[i]-p[h]);i=h
e=np.unique(np.sort(ed[survive],1),axis=0)
e=e[np.any(w[e[:,0]]!=w[e[:,1]],1)]
F=f((J[e[:,0]]-J[e[:,1]])/np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)[:,None,None]).flatten(1).T.contiguous()
ids=[]
for s in 'LR':
 for k in ['CALF','ForeArm2']:
  a=blade(s,k);ids.append(a[np.argmin(v[a,2])])
H=f(J[ids]).flatten(1).T.contiguous()
def points(a,h):return (a.transpose(1,2).flatten(2)@h).transpose(1,2)
target=points(A,H)
yy=skin(pre)[:-1]
actual=f((yy[:,e[:,0]]-yy[:,e[:,1]])/np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)[None,:,None])
offset=actual-points(A,F)
def ratio(a):return (points(a,F)+offset).norm(dim=-1)

tr0,Q0,X0=pose(D)
base=skin(X0)[:-1,ids[::2]]+travel[:-1,None,:]
assert np.max(np.abs(base-target[:,::2].numpy()-X0[:-1,2,None,:3,3]-travel[:-1,None,:]))<.01
mask=np.zeros((19,2),bool)
goal=base.copy()
air=np.zeros(19)
for j,(begin,count) in enumerate([(left,countL),(right,countR)]):
 samples=(np.arange(count)+begin)%19
 mask[samples,j]=True
 pos=travel[samples,1]+(samples<begin)*travel[-1,1]
 anchor=(pos[0]+pos[-1])/2+6
 goal[samples,j,0]=[-8,5][j]
 goal[samples,j,1]=anchor-(samples<begin)*travel[-1,1]
 for i in range(19):
  u=(i-begin)%19
  phase=max(0,u-count+1)/(20-count)
  goal[i,j,2]=21*np.sin(np.pi*phase)**1.6
air=goal[:,:,2].min(1)
height=f(goal[:,:,2]-air[:,None])
com=f(X0[:-1,2,2,3])
lock=t.tensor(mask)
def accel(x):return x.roll(1,0)+x.roll(-1,0)-2*x
edges=f(J[[1415,1436]]-J[[1409,1430]]).flatten(1).T.contiguous()
opt=t.optim.LBFGS([z],max_iter=240,line_search_fn='strong_wolfe')
def closure():
 opt.zero_grad();a=matrices()
 r=ratio(a)
 diff=points(a,H)-target
 feet=diff[:,::2]+f(base)
 err=feet-f(goal)
 loss=((a-A)**2).sum()+.04*diff[:,1::2].square().sum()+.003*diff[:,::2].square().sum()
 loss+=6*err[lock][:,:2].square().sum()+.008*err[~lock][:,:2].square().sum()
 loss+=.75*err[:,:,2].diff(dim=1).square().sum()+1.2*t.relu(height.clamp(max=1)-feet[:,:,2]+feet[:,:,2].min(1).values[:,None]).square().sum()
 loss+=.09*accel(com-feet[:,:,2].min(1).values+f(air)).square().sum()
 loss+=.005*accel(feet-f(travel[:-1,None,:])).square().sum()+1.2*accel(a).square().sum()+.2*(z-a[:,5:,:,:2]).square().sum()
 loss+=.5*(r-r.clamp(.7,1.3)).square().sum()+500*(r-r.clamp(.5,1.55)).square().sum()
 loss+=3500*t.relu(.472-r).square().sum()
 loss+=7*t.relu(.02-points(a,edges)[:,:,2][lock]).square().sum()
 loss.backward();return loss
print('before',ratio(A).min())
opt.step(closure)
print('after',ratio(matrices()).min())
a=matrices().detach()
for j,i in enumerate(keys):D[i]=t.cat((a[:,j],a[:1,j])).numpy().astype(float)
P[-1]=P[0]
tr,Q,X=pose(D)
tr[:,2]+=np.r_[air,air[0]][:,None]*R[1,2]
X=fk(tr,Q)
y=skin(X)
feet=y[:,ids[::2]]+travel[:,None,:]
print('foot heights',feet[:,:,2].round(1).T)
print('slide',np.linalg.norm((feet[:-1]-goal)[mask,:2],axis=1).max(),'floor',abs(y[:,:,2].min(1)).max())
print('step mesh',np.linalg.norm(np.diff(y,axis=0),axis=2).max(1).round(1))
r=length(y)[:,survive]/length(v)[survive];print('strain',r.min(),r.max(),'hands',y[:,ids[1::2],2].min())
assert np.allclose(X[0],X[-1])
for i in range(1,len(Q)):Q[i,(Q[i]*Q[i-1]).sum(1)<0]*=-1
print('step',np.min((Q[1:]*Q[:-1]).sum(-1)))
np.savez(name+'Final.npz',tr=tr,Q=Q,air=air,mask=mask,ids=ids)
print('height',X[:,2,2,3].round(1))
