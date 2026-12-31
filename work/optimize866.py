from retarget import *
import torch as t
t.set_num_threads(3)
f=lambda a:t.as_tensor(a,dtype=t.float32)
keys=sorted(D)
A=f(np.stack([D[i] for i in keys],1))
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
opt=t.optim.LBFGS([z],max_iter=105,line_search_fn='strong_wolfe')
def closure():
 opt.zero_grad();a=matrices()
 r=points(a,F).norm(dim=-1)
 diff=points(a,H)-target
 loss=((a-A)**2).sum() + .055*diff.square().sum()+.12*diff[:,::2].square().sum()
 loss+=.8*a.diff(n=2,dim=0).square().sum()+.2*(z-a[:,:,:,:2]).square().sum()
 loss+=.5*(r-r.clamp(.7,1.3)).square().sum()+16*(r-r.clamp(.48,1.57)).square().sum()
 loss.backward();return loss
opt.step(closure)
a=matrices().detach()
print('tip rms',((points(a,H)-target).square().sum(-1).mean(0)).sqrt())
for j,i in enumerate(keys):D[i]=a[:,j].numpy().astype(float)
tr,Q,X=pose(D);stats(X)
for i in range(1,len(Q)):Q[i,(Q[i]*Q[i-1]).sum(1)<0]*=-1
print('step',np.min((Q[1:]*Q[:-1]).sum(-1)))
json.dump(dict(names=names,parents=parents,translations=tr.tolist(),xyzw=Q.tolist(),fps=30,events=M['events'],source=866),open(out/'Attack866.json','w'))
json.dump(dict(ref=ref.tolist(),world=X.tolist()),open('bake866.json','w'))
