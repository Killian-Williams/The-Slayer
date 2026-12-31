from retarget import *
from PIL import Image,ImageDraw,ImageFont
import struct
b=(out/'Attack866.glb').read_bytes();d=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
assert len(d['skins'][0]['joints'])==65 and len(d['animations'])==1
tt=[d['accessors'][a['input']] for a in d['animations'][0]['samplers']]
print(max(a['count'] for a in tt))
assert max(a['count'] for a in tt)==41
X=np.array(json.load(open('bake866.json'))['world'])
Y=[];F=[];colors=[]
for nm,ts in [('Body_2',[402,404,442]),('Head_157',[423,442])]:
 obj=g[nm];pos=np.array(obj['vertices'])
 y=skin(X) if nm=='Body_2' else np.einsum('fij,vj->fvi',(X[:,17]@np.linalg.inv(bind['HEAD']))[:,:3],np.c_[pos,np.ones(len(pos))])
 imgs=[np.asarray(Image.open(src.parent/f'SlayerMaterials/textures/{i}.png').convert('RGB')) for i in ts]
 for slot,face in obj['faces']:
  ls=[obj['loops'][j] for j in face];F.append([l[0]+sum(q.shape[1] for q in Y) for l in ls])
  u,vv=np.mean([l[1] for l in ls],0);img=imgs[slot];h,w0=img.shape[:2];colors.append(img[int((1-vv)*h)%h,int(u*w0)%w0])
 Y.append(y)
Y=np.concatenate(Y,1);F=np.array(F)
frames=[];font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
for n,a in enumerate(Y):
 im=Image.new('RGB',(560,440),'#141c25');draw=ImageDraw.Draw(im)
 def proj(a):
  x,y,z=a.T;dep=.64*x+.768*y
  return np.stack([280+2.25*(.768*x-.64*y),375-2.25*(z+.19*dep),dep],1)
 for i in range(-100,121,20):
  for l in [[[i,-100,0],[i,120,0]],[[-100,i,0],[120,i,0]]]:draw.line(list(map(tuple,proj(np.array(l))[:,:2])),fill='#25323c')
 tri=proj(a)[F];normal=unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
 c=np.clip(np.array(colors)*(.52+.65*np.abs(normal@unit(np.array([.4,.6,1]))))[:,None],0,255).astype(int)
 for j in np.argsort(-tri[:,:,2].mean(1)):draw.polygon(list(map(tuple,tri[j,:,:2])),fill=tuple(c[j]))
 draw.rectangle((0,0,560,35),fill='#10171e');draw.text((14,9),'SLAYER   /   866     FERAL GHOUL RIG',font=font,fill='#dae8f1');draw.text((462,9),f'{n/30:5.2f} s',font=font,fill='#86d7b8')
 draw.rectangle((0,436,14*n,439),fill='#86d7b8')
 frames.append(im)
frames[15].save('check866.png')
frames[0].save(out/'Sweep.gif',save_all=True,append_images=frames[1:],duration=[30,30,40]*13+[30,500],loop=0)
