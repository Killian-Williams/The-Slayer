from diag668 import *
from runrig import pose
import torch as t
t.set_num_threads(3)
f=lambda a:t.as_tensor(a,dtype=t.float64)
keys=sorted(D)
J=np.zeros((len(v),len(keys),3))
for j,i in enumerate(idx):
 J[:,keys.index(i)]+=w[:,j,None]*(v-p[i])
 while parents[i] in keys:
  h=parents[i];J[:,keys.index(h)]+=w[:,j,None]*(p[i]-p[h]);i=h
e=np.unique(np.sort(ed[survive],1),axis=0)
e=e[np.any(w[e[:,0]]!=w[e[:,1]],1)]
F=f((J[e[:,0]]-J[e[:,1]])/np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)[:,None,None]).flatten(1).T.contiguous()
def refine(j):
 build(j)
 A=f(np.stack([D[i] for i in keys],1)[:-1])
 z=A[:,5:,:,:2].clone().requires_grad_()
 assert keys[5]==12
 def matrices():
  a,b=z.unbind(-1);a=t.nn.functional.normalize(a,dim=-1)
  c=t.nn.functional.normalize(t.linalg.cross(a,b),dim=-1)
  return t.cat((A[:,:5],t.stack([a,t.linalg.cross(c,a),c],-1)),1)
 opt=t.optim.LBFGS([z],max_iter=175,line_search_fn='strong_wolfe')
 def closure():
  opt.zero_grad();a=matrices()
  r=(a.transpose(1,2).flatten(2)@F).norm(dim=1)
  diff=a-A
  loss=diff.square().sum()+3*(diff.roll(1,0)-diff).square().sum()+.1*(z-a[:,5:,:,:2]).square().sum()
  loss+=.35*(r-r.clamp(.65,1.35)).square().sum()+200*(r-r.clamp(.47,1.55)).square().sum()
  loss.backward();return loss
 opt.step(closure)
 a=matrices().detach().numpy()
 for k,i in enumerate(keys):D[i]=np.concatenate((a[:,k],a[:1,k]))
 tr,q,x=pose(D)
 for i in range(1,len(q)):q[i,(q[i]*q[i-1]).sum(1)<0]*=-1
 assert np.min((q[1:]*q[:-1]).sum(-1))>.85
 return tr,q,x
baseQ=hk.Q.copy();baseT=hk.tr.copy()
for j,name in [(885,'RunForwardLeft'),(886,'RunForwardRight')]:
 tr,q,x=refine(j)
 hk.tr[:]=tr;hk.Q[:]=q
 folder=dest/'Data'/hk.rel;folder.mkdir(parents=True,exist_ok=True)
 file=folder/(name+'.hkx')
 file.write_bytes(hk.encode(j))
 hk.test(file)
 y=hk.decode(-1)
 assert np.array_equal(y[0],y[-1])
 travel=reference(j)[:,:3]
 assert np.array_equal(reference(-1),reference(j))
 d,l,ty=unpack(-1);old,ll,tt=unpack(j)
 assert d[:464]==old[:464] and d[472:3152]==old[472:3152] and d[ty['hkaDefaultAnimatedReferenceFrame']:]==old[tt['hkaDefaultAnimatedReferenceFrame']:]
 assert d[l[2056]:].startswith(b'FootLeft') and d[l[2072]:].startswith(b'FootRight')
 result=metrics(y,travel)
 print('FINAL',name,result)
 assert max(max(k) for k in result['stance'])<.45 and result['floor']<.14 and result['armLegGap']>5
 if (q*baseQ).sum(-1).min()<0:q[(q*baseQ).sum(-1)<0]*=-1
 mixed=fk((tr+baseT)*.5,unit(q+baseQ))
 mix=metrics(mixed,(travel+reference(909)[:,:3])*.5)
 print('MID',mix)
 (dest/(name+'.json')).write_text(json.dumps(dict(clip=name,source=668,native=j,decoded=result,approximateHalfBlend=mix,sha256=hk.sha(file)),indent=2))
