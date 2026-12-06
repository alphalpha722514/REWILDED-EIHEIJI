# Blender の往復の試験：ゲームの主人公（glTF）を読み、1つのポーズを付け、そのポーズを glTF の動き（1コマ）として書き出す。
# 確かめ用に、Blender の中の骨の頭の位置（Y が上の glTF の座標）を JSON に残す。
import bpy, sys, math, json
argv=sys.argv[sys.argv.index('--')+1:]; src,out_glb,out_json=argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='TEMPERANCE')
arm=[o for o in bpy.context.scene.objects if o.type=='ARMATURE'][0]
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE')
# 試しのポーズ：胸を少しひねり、体の右腕（コードの armL）の肘を曲げ、体の左腿（コードの legR）を前へ
pose={'chest':(0,math.radians(20),0),'foreL':(math.radians(-70),0,0),'armL':(math.radians(-30),0,math.radians(10)),'legR':(math.radians(-35),0,0),'shinR':(math.radians(40),0,0)}
for n,e in pose.items():
    pb=arm.pose.bones[n]; pb.rotation_mode='XYZ'; pb.rotation_euler=e
bpy.context.view_layer.update()
for pb in arm.pose.bones:
    pb.keyframe_insert('rotation_euler' if pb.rotation_mode=='XYZ' else 'rotation_quaternion',frame=1); pb.keyframe_insert('location',frame=1)
bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=1
heads={}
for pb in arm.pose.bones:
    p=arm.matrix_world @ pb.head; heads[pb.name]=[p.x,p.z,-p.y]
json.dump(heads,open(out_json,'w'))
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=out_glb,export_format='GLB',export_animations=True,export_skins=True)
print('done')
