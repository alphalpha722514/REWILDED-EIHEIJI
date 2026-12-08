# Blender の往復（複数のキー）：ゲームの主人公に 3 つのキー（0・10・20 コマ）を付け、glTF の動きとして書き出す。各コマの骨の頭の位置を JSON に残す。
import bpy, sys, math, json
argv=sys.argv[sys.argv.index('--')+1:]; src,out_glb,out_json=argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='TEMPERANCE')
arm=[o for o in bpy.context.scene.objects if o.type=='ARMATURE'][0]
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE')
sc=bpy.context.scene; sc.render.fps=60; sc.frame_start=0; sc.frame_end=20
# 体の右腕（コードの armL・foreL）を振り上げて戻す、胸をひねる、体の左腿（legR）を前へ出す
keys={0:{'armL':(0,0,0),'foreL':(0,0,0),'chest':(0,0,0),'legR':(0,0,0)},
      10:{'armL':(math.radians(-60),0,math.radians(20)),'foreL':(math.radians(-80),0,0),'chest':(0,math.radians(25),0),'legR':(math.radians(-40),0,0)},
      20:{'armL':(math.radians(-20),0,math.radians(5)),'foreL':(math.radians(-30),0,0),'chest':(0,math.radians(-10),0),'legR':(math.radians(10),0,0)}}
for f,pose in keys.items():
    for n,e in pose.items():
        pb=arm.pose.bones[n]; pb.rotation_mode='XYZ'; pb.rotation_euler=e; pb.keyframe_insert('rotation_euler',frame=f)
heads={}
for f in range(0,21):
    sc.frame_set(f); bpy.context.view_layer.update()
    heads[f]={pb.name:[(arm.matrix_world@pb.head).x,(arm.matrix_world@pb.head).z,-(arm.matrix_world@pb.head).y] for pb in arm.pose.bones}
json.dump(heads,open(out_json,'w'))
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=out_glb,export_format='GLB',export_animations=True,export_skins=True)
print('done')
