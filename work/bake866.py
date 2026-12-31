import bpy,json,pathlib,numpy as np
from mathutils import Matrix
base=pathlib.Path(__file__).resolve().parent
out=base.parent/'outputs/SlayerAttack'
read=lambda p:json.loads(p.read_text())
d=read(out/'Attack866.json');b=read(base/'bake866.json');g=read(base/'joint.json')
sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=41;sc.render.fps=30;sc.render.fps_base=1
body=bpy.data.objects['Body_2'];a=body.find_armature();a.name='FeralGhoul';a.animation_data_clear()
for o in [body,bpy.data.objects['Head_157']]:
 m=g[o.name];assert len(o.data.vertices)==len(m['vertices'])
 o.vertex_groups.clear()
 for i,(v,row) in enumerate(zip(m['vertices'],m['weights'])):
  o.data.vertices[i].co=v
  for k,val in row.items():(o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([i],val/sum(row.values()),'REPLACE')
 o.data.update()
sc.timeline_markers.clear()
for e in d['events']:
 if e['Type']==1:sc.timeline_markers.new(('L' if e['Bone']==4022841925 else 'R')+' source '+str(e['Code']),frame=1+round(30*e['Time']))
bpy.context.view_layer.objects.active=a;a.select_set(True)
bpy.ops.object.mode_set(mode='EDIT');eb=a.data.edit_bones
for bone in list(eb):eb.remove(bone)
for i,k in enumerate(d['names']):
 bone=eb.new(k);bone.tail=(0,3,0);bone.matrix=Matrix(b['ref'][i])
 if i:bone.parent=eb[d['names'][d['parents'][i]]]
bpy.ops.object.mode_set(mode='OBJECT');a.hide_render=True;a.show_in_front=False;a.data.display_type='STICK'
last={}
for f,frame in enumerate(b['world'],1):
 for i,k in enumerate(d['names']):
  pb=a.pose.bones[k];pb.rotation_mode='QUATERNION'
  local=pb.bone.matrix_local.copy();target=Matrix(frame[i])
  if i:
   local=pb.parent.bone.matrix_local.inverted()@local
   target=Matrix(frame[d['parents'][i]]).inverted()@target
  basis=local.inverted()@target
  q=basis.to_quaternion()
  if i in last:q.make_compatible(last[i])
  last[i]=q.copy();pb.rotation_quaternion=q;pb.location=basis.translation
  for attr in ('location','rotation_quaternion'):pb.keyframe_insert(data_path=attr,frame=f,group=k)
a.animation_data.action.name='Slayer 866 Grounded sweep'
sc.frame_set(16);bpy.context.preferences.filepaths.save_version=0
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active;space.overlay.show_overlays=False;space.shading.color_type='TEXTURE';space.region_3d.view_location=(0,15,62);space.region_3d.view_distance=210
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Attack866.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'Attack866.blend'))
sc=bpy.context.scene;a=bpy.data.objects['FeralGhoul']
err=0;floor=[]
for f,frame in enumerate(b['world'],1):
 sc.frame_set(f)
 err=max(err,np.abs(np.array([np.array(a.pose.bones[k].matrix) for k in d['names']])-frame).max())
 obj=bpy.data.objects['Body_2'].evaluated_get(bpy.context.evaluated_depsgraph_get())
 floor.append(min(v.co.z for v in obj.data.vertices))
print('RELOAD',err,min(floor),max(floor),len(a.pose.bones))
assert err<.005 and max(map(abs,floor))<.15
bpy.ops.export_scene.gltf(filepath=str(out/'Attack866.glb'),export_format='GLB',export_animations=True,export_force_sampling=True,export_frame_range=True,export_skins=True)
