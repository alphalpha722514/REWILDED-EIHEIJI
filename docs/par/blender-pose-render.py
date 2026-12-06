# 適合試験：ゲームから書き出した主人公（肌の重み・15本の骨）を Blender に読み込み、骨を回してポーズを付け、4方向から描く。骨の回転をそのまま書き出す。
import bpy, sys, math, json, mathutils
argv=sys.argv[sys.argv.index('--')+1:]; src,out=argv[0],argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='TEMPERANCE')
arm=[o for o in bpy.context.scene.objects if o.type=='ARMATURE'][0]
print('bones',[b.name for b in arm.data.bones])
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('meshes',len(meshes),[ (m.name,len(m.data.vertices)) for m in meshes][:6])
# 右腕を少し前へ・右肘を曲げる（試し）
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE')
pb=arm.pose.bones.get('foreR'); pb.rotation_mode='XYZ'; pb.rotation_euler=(math.radians(-60),0,0)
bpy.ops.object.mode_set(mode='OBJECT')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=4; sc.world=bpy.data.worlds.new('w'); sc.world.color=(0.6,0.65,0.7); bpy.ops.object.light_add(type='SUN', location=(2,-3,5)); sc.render.resolution_x=360; sc.render.resolution_y=480
sc.display.shading.color_type='VERTEX' if hasattr(sc.display.shading,'color_type') else 'MATERIAL'
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
# 体の中心
import statistics
c=arm.matrix_world.translation.copy(); c.z+=0.9*arm.scale.z if False else 0.0
bb=[m.matrix_world @ mathutils.Vector(v) for m in meshes for v in m.bound_box]
cx=sum(v.x for v in bb)/len(bb); cy=sum(v.y for v in bb)/len(bb); cz=sum(v.z for v in bb)/len(bb)
for name,(dx,dy) in {'front':(0,-1),'side':(1,0),'back':(0,1),'oblique':(0.7,-0.7)}.items():
    cam.location=(cx+dx*3.2,cy+dy*3.2,cz+0.3); d=mathutils.Vector((cx,cy,cz))-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'{out}-{name}.png'; bpy.ops.render.render(write_still=True)
print('ok')
