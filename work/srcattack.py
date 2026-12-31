from pose_eval import *
import json
src=pathlib.Path('../outputs/SlayerSource')
bones=json.load(open(src/'rig2.json'))['skeleton']['Bones']
B=np.linalg.inv([np.array(b['Matrix']+[0,0,0,1]).reshape(4,4) for b in bones])
if __name__=='__main__':
 for i,b in enumerate(bones):print(i,b['Parent'],b['Id'],B[i,:3,3].round(2))
 ref=fk(rest[:,:3],rest[:,4:8])
 for i,k in enumerate(names[:48]):print(i,k,parents[i],ref[i,:3,3].round(1))
 t=json.load(open(src/'motions/2.json'))['tracks']
 for k in list(t)[:5]:print(k,t[k]['Stride'],t[k]['Rest'],t[k]['Keys'][:8])
