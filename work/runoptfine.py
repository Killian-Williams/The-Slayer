from runrig import *
import torch as t
t.set_num_threads(3)
f=lambda a:t.as_tensor(a,dtype=t.float32)
keys=sorted(D)
A=f(np.stack([D[i] for i in keys],1)[:-1])
z=A[:,:,:,:2].clone().requires_grad_()
def matrices():
 a,b=z.unbind(-1);a=t.nn.functional.normalize(a,dim=-1)
 c=t.nn.functional.normalize(t.linalg.cross(a,b),dim=-1)
 return t.stack([a,t.linalg.cross(c,a),c],-1)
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

tr0,Q0,X0=pose(D)
base=skin(X0)[:-1,ids[::2]]+travel[:-1,None,:]
assert np.max(np.abs(base-target[:,::2].numpy()-X0[:-1,2,None,:3,3]-travel[:-1,None,:]))<.01
mask=np.zeros((15,2),bool)
mask[2:10,0]=True
mask[:,1]=~mask[:,0]
goal=base.copy()
for i in range(15):
 for j in range(2):
  if mask[i,j]:
   goal[i,j]=[-8,55,0] if j==0 else [5,144-travel[-1,1]*(i<2),0]
  else:
   phase=((i-10)%15+1)/8 if j==0 else (i-1)/9
   goal[i,j,2]=18*np.sin(np.pi*phase)**1.45
lock=t.tensor(mask)
def accel(x):return x.roll(1,0)+x.roll(-1,0)-2*x
edges=f(J[[1415,1436]]-J[[1409,1430]]).flatten(1).T.contiguous()
opt=t.optim.LBFGS([z],max_iter=380,line_search_fn='strong_wolfe')
def closure():
 opt.zero_grad();a=matrices()
 r=points(a,F).norm(dim=-1)
 diff=points(a,H)-target
 feet=diff[:,::2]+f(base)
 err=feet-f(goal)
 loss=((a-A)**2).sum()+.04*diff[:,1::2].square().sum()+.003*diff[:,::2].square().sum()
 loss+=6*err[lock][:,:2].square().sum()+.008*err[~lock][:,:2].square().sum()
 loss+=.75*(err[:,:,2].diff(dim=1)).square().sum()+0+1.2*t.relu(1-feet[~lock][:,2]+feet[~lock.flip(1)][:,2]).square().sum()
 loss+=.005*accel(feet-f(travel[:-1,None,:])).square().sum()+1.2*accel(a).square().sum()+.2*(z-a[:,:,:,:2]).square().sum()
 loss+=.5*(r-r.clamp(.7,1.3)).square().sum()+100*(r-r.clamp(.5,1.55)).square().sum()
 loss+=1500*t.relu(.465-r).square().sum()
 loss+=7*t.relu(.02-points(a,edges)[:,:,2][lock]).square().sum()
 loss.backward();return loss
opt.step(closure)
a=matrices().detach()
for j,i in enumerate(keys):D[i]=t.cat((a[:,j],a[:1,j])).numpy().astype(float)
P[-1]=P[0]
tr,Q,X=pose(D)
y=skin(X)
feet=y[:,ids[::2]]+travel[:,None,:]
print('foot heights',feet[:,:,2].round(1).T)
print('slide',np.linalg.norm((feet[:-1]-goal)[mask,:2],axis=1).max(),'floor',abs(y[:,:,2].min(1)).max())
print('step mesh',np.linalg.norm(np.diff(y,axis=0),axis=2).max(1).round(1))
r=length(y)[:,survive]/length(v)[survive];print('strain',r.min(),r.max(),'hands',y[:,ids[1::2],2].min())
assert np.allclose(X[0],X[-1])
for i in range(1,len(Q)):Q[i,(Q[i]*Q[i-1]).sum(1)<0]*=-1
print('step',np.min((Q[1:]*Q[:-1]).sum(-1)))
json.dump(dict(names=names,parents=parents,translations=tr.tolist(),xyzw=Q.tolist(),fps=30,events=M['events'],source=668,phase_offset_cycles=-2/15,contacts=[dict(name="FootLeft",time=2/30),dict(name="FootRight",time=10/30)],reference_motion=travel.tolist(),source_rate=M["info"]["Rate"]),open(out/'RunForward.json','w'))
