from runrig import *
import runhk as hk
from scipy.spatial.distance import cdist
dest=out.parent/'SlayerSprint668'
assert not (dest/'Install.json').exists()
folder=dest/'Data'/hk.rel
folder.mkdir(parents=True,exist_ok=True)
for j,name in [(899,'SprintForward'),(894,'SprintForwardVar1')]:
 a=np.load(name+'Final.npz')
 hk.tr=a['tr'];hk.Q=a['Q'];hk.N=20;hk.dur=19/30
 file=folder/(name+'.hkx')
 file.write_bytes(hk.encode(j))
 hk.test(file)
 X=hk.decode(-1)
 assert np.array_equal(X[0],X[-1]) and np.array_equal(reference(j),reference(-1))
 d,l,ty=unpack(-1);old,ll,tt=unpack(j)
 assert d[:464]==old[:464] and d[472:3152]==old[472:3152] and d[ty['hkaDefaultAnimatedReferenceFrame']:]==old[tt['hkaDefaultAnimatedReferenceFrame']:]
 assert d[l[2056]:].startswith(b'FootRight') and d[l[2072]:].startswith(b'FootLeft')
 y=skin(X);legs=[i for i,z in enumerate(body['weights']) if any(k[1:] in ('THIGH','CALF','FOOT') and b>.25 for k,b in z.items())]
 arms=sum([blade(s,'ForeArm2') for s in 'LR'],[])
 gap=min(cdist(frame[arms],frame[legs]).min() for frame in y)
 r=length(y)[:,survive]/length(v)[survive]
 motion=reference(j)[:,:3]
 feet=y[:-1,a['ids'][::2]]+motion[:-1,None]
 feet[:6,0]+=motion[-1]
 stance=[]
 for k in range(2):
  pts=feet[a['mask'][:,k],k]
  stance.append([float(pdist(pts[:,:2]).max()),float(abs(pts[:,2]).max())])
 result=dict(clip=name,source=668,sha256=hk.sha(file),decoded=dict(stance=stance,armLegGap=float(gap),strain=[float(r.min()),float(r.max())],floorError=float(abs(y[:-1,:,2].min(1)-a['air']).max()),travel=float(motion[-1,1]),rightLeftSeconds=[st.unpack_from('<f',d,i)[0] for i in (2048,2064)]))
 print(result)
 assert gap>5 and r.min()>.43 and r.max()<1.65 and max(max(z) for z in stance)<.45 and result['decoded']['floorError']<.15
 (dest/(name+'.json')).write_text(json.dumps(result,indent=2))
