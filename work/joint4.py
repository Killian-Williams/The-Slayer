from evaluate import *
from scipy.optimize import minimize
g=json.load(open('refit.json'));body=g['Body_2']
v[:]=np.array(body['vertices'],dtype='f2')
w[:]=np.array([[row.get(k,0) for k in groups] for row in body['weights']],dtype='f2')
p,u,inv=np.unique(v,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
a=w[u].copy();assert np.all(a[inv]==w)
joint=['UPPERARM','ForeArm1','CALF','HEAD']
D=np.stack([np.min([np.linalg.norm(p-bind[s+k][:3,3],axis=1) for s in ([''] if k=='HEAD' else 'LR')],axis=0) for k in joint],1)
D[:,3]=np.minimum(D[:,3],np.linalg.norm(p-[0,-4,115],axis=1))
which=D.argmin(1)
ok=(D.min(1)<np.array([14,12,14,10])[which]) & ((a>0).sum(1)>1)
ok[inv[m['metal']]]=False
ok[np.isin(which,[3]) & (a[:,groups.index('HEAD')]==0)]=False
ok[(which==2)&(a[:,[groups.index(s+'CALF') for s in 'LR']].sum(1)==0)]=False
for i in range(4):print(joint[i],sum(ok&(which==i)))
x=np.concatenate(list(clips.values()))
e=np.unique(np.sort(inv[ed],axis=1),axis=0)
e=e[ok[e].any(1)];L=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
e=e[L>.1];L=L[L>.1]
X=np.einsum('fgij,vj->vfgi',(x[:,idx]@I)[:,:,:3,:],np.c_[p,np.ones(len(p))])
base=np.einsum('vfgi,vg->vfi',X,a)
ix,jx=np.where(ok[:,None]&(a>0))
orig=a[ix,jx]
Z=X[ix,:,jx]
def weights(z):
 b=a.copy();b[ix,jx]=z
 n=b.sum(1);n[~ok]=1
 return b/n[:,None],n
def measure(b):
 pts=base.copy()
 np.add.at(pts,ix,Z*(b[ix,jx]-orig)[:,None,None])
 dif=pts[e[:,0]]-pts[e[:,1]]
 dist=np.maximum(1e-8,np.linalg.norm(dif,axis=2))
 return dist/L[:,None],dif,dist
r0=measure(a)[0]
lo=np.minimum(.81,r0.min(1,keepdims=True)+.012)
hi=np.maximum(1.19,r0.max(1,keepdims=True)-.012)
for sl in [slice(0,48),slice(48,None)]:
 pass
lo=np.hstack([np.broadcast_to(np.minimum(.8,t.min(1,keepdims=True)+.01),t.shape) for t in (r0[:,:48],r0[:,48:])])
hi=np.hstack([np.broadcast_to(np.maximum(1.2,t.max(1,keepdims=True)-.01),t.shape) for t in (r0[:,:48],r0[:,48:])])
lo[lo<.56]+=.02
knee=(ok&(which==2))[e].any(1)
lo[knee]=.58
hi[knee]=1.42
hi[hi>1.36]-=.028
lo[lo<.56]+=.022
def fun(z):
 b,n=weights(z);r,dif,dist=measure(b)
 ext=r-np.clip(r,.74,1.26)
 tail=r-np.clip(r,lo,hi)
 grad=(2*((r-1)*.12+ext+36*tail)/(L[:,None]*dist))[:,:,None]*dif
 G=np.zeros_like(base)
 np.add.at(G,e[:,0],grad);np.add.at(G,e[:,1],-grad)
 h=np.zeros_like(a);h[ix,jx]=np.einsum('vfi,vfi->v',G[ix],Z)
 h=(h-(h*b).sum(1)[:,None])/n[:,None]+4*(b-a)
 return ( .12*(r-1)**2+ext**2+36*tail**2).sum()+2*((b-a)**2).sum(),h[ix,jx]
z=minimize(fun,orig,jac=True,method='L-BFGS-B',bounds=[(max(.00001,q-.12),min(1,q+.12)) for q in orig],options={'maxiter':250,'maxcor':20})
print(z.message,z.fun)
b=weights(z.x)[0].astype('f2').astype(float)
print('delta',abs(b-a).max())
for B in [a,b]:
 r=measure(B)[0]
 for i in range(4):
  t=r[(ok&(which==i))[e].any(1)&(L>1)]
  print(joint[i],np.round([t.min(),t.max(),np.mean(abs(t-1)),np.mean(abs(t[:,:48]-1)),np.mean(abs(t[:,48:]-1))],5))
 w[:]=B[inv];rr=length(skin(x))[:,survive]/length(v)[survive]
 for t in [rr[:48],rr[48:]]:print(t.min(),t.max(),(t<.5).sum(),(t>1.5).sum())
for i in np.where(ok[inv])[0]:body['weights'][i]={k:float(t) for k,t in zip(groups,w[i]) if t>0}
json.dump(g,open('joint.json','w'))



