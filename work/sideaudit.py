from runrig import *
import runhk as hk
from scipy.spatial.distance import cdist
from pathlib import Path
dest=out.parent/'SlayerDirectional668'
slots={883:'RunLeft',882:'RunRight',908:'RunBackward',874:'RunBackwardLeft',875:'RunBackwardRight'}
folder=dest/'Data'/hk.rel
assert not (dest/'Install.json').exists()
folder.mkdir(exist_ok=True,parents=True)
legs=[i for i,z in enumerate(body['weights']) if any(k[1:] in ('THIGH','CALF','FOOT') and b>.25 for k,b in z.items())]
arms=sum([blade(s,'ForeArm2') for s in 'LR'],[])
for j,name in slots.items():
 assert Path(name+'668.npz').exists()
 a=np.load(name+'668.npz')
 hk.tr=a['tr'];hk.Q=a['Q'];hk.N=len(hk.tr);hk.dur=(hk.N-1)/30
 file=folder/(name+'.hkx')
 file.write_bytes(hk.encode(j))
 hk.test(file)
 X=hk.decode(-1)
 assert np.array_equal(X[0],X[-1]) and np.array_equal(reference(j),reference(-1))
 d,l,ty=unpack(-1);old,ll,tt=unpack(j)
 assert d[:464]==old[:464] and d[472:3152]==old[472:3152] and d[ty['hkaDefaultAnimatedReferenceFrame']:]==old[tt['hkaDefaultAnimatedReferenceFrame']:]
 y=skin(X);gap=min(cdist(frame[arms],frame[legs]).min() for frame in y)
 calfGap=min(cdist(frame[blade('L','CALF')],frame[blade('R','CALF')]).min() for frame in y)
 r=length(y)[:,survive]/length(v)[survive]
 motion=reference(j)[:,:3]
 feet=y[:-1,a['ids'][::2]]+motion[:-1,None]
 stance={}
 for b in [2056,2072]:
  tag=d[l[b]:].split(bytes(1))[0].decode()
  k=['FootLeft','FootRight'].index(tag)
  start=round(st.unpack_from('<f',d,b-8)[0]*30)
  mask=a['mask'][:,k];assert mask[start] and not mask[start-1]
  feet[:start,k]+=motion[-1]
  pts=feet[mask,k]
  stance[tag]=[start,float(pdist(pts[:,:2]).max()),float(abs(pts[:,2]).max())]
 assert min(gap,calfGap)>4 and r.min()>.43 and r.max()<1.65
 assert max(max(z[1:]) for z in stance.values())<.4
 assert abs(y[:-1,:,2].min(1)-a['air']).max()<.15
 result=dict(clip=name,source=668,sha256=hk.sha(file),decoded=dict(stance=stance,armLegGap=float(gap),calfGap=float(calfGap),strain=[float(r.min()),float(r.max())],floorError=float(abs(y[:-1,:,2].min(1)-a['air']).max()),travel=motion[-1].tolist(),seconds=hk.dur))
 print(name,stance,'gaps',round(gap,2),round(calfGap,2),'strain',round(r.min(),3),round(r.max(),3),'floor',round(result['decoded']['floorError'],3))
 (dest/(name+'.json')).write_text(json.dumps(result,indent=2))
