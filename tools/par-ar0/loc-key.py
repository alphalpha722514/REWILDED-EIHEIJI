# AR-0 診断：回転に加えて骨の位置（胸・両肩）にもキーを付け、位置を含む往復が戻るかを確かめる
import bpy, sys, math, json
argv=sys.argv[sys.argv.index('--')+1:]; src,out_glb,out_json=argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='TEMPERANCE')
arm=[o for o in bpy.context.scene.objects if o.type=='ARMATURE'][0]
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE')
sc=bpy.context.scene; sc.render.fps=60; sc.frame_start=0; sc.frame_end=20
R=lambda d:math.radians(d)
keys={0:{'armL':((0,0,0),(0,0,0)),'chest':((0,0,0),(0,0,0)),'armR':((0,0,0),(0,0,0)),'foreL':((0,0,0),None)},
      10:{'armL':((R(-60),0,R(20)),(0,-.03,.01)),'chest':((0,R(25),0),(0,.012,0)),'armR':((R(30),0,0),(.01,-.035,0)),'foreL':((R(-80),0,0),None)},
      20:{'armL':((R(-20),0,R(5)),(0,-.02,0)),'chest':((0,R(-10),0),(0,-.008,0)),'armR':((R(-10),0,0),(0,-.02,.01)),'foreL':((R(-30),0,0),None)}}
for f,pose in keys.items():
    for n,(e,l) in pose.items():
        pb=arm.pose.bones[n]; pb.rotation_mode='XYZ'; pb.rotation_euler=e; pb.keyframe_insert('rotation_euler',frame=f)
        if l is not None: pb.location=l; pb.keyframe_insert('location',frame=f)
heads={}
for f in range(0,21):
    sc.frame_set(f); bpy.context.view_layer.update()
    heads[f]={pb.name:[(arm.matrix_world@pb.head).x,(arm.matrix_world@pb.head).z,-(arm.matrix_world@pb.head).y] for pb in arm.pose.bones}
json.dump(heads,open(out_json,'w'))
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=out_glb,export_format='GLB',export_animations=True,export_skins=True)
print('done')
