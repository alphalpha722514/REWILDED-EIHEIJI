# 制作用の簡易骨格（主人公と同じ 15 本の骨の名前と親子）を作り、短い待機を付けて glTF に書き出す（適合試験）
import bpy, math, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
arm=bpy.data.armatures.new('PlayerRig'); ob=bpy.data.objects.new('PlayerRig',arm); bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active=ob; bpy.ops.object.mode_set(mode='EDIT')
# Blender は Z が上。ゲーム(x,y,z) → Blender(x,-z,y)
J={'body':(None,(0,0,0)),'chest':('body',(0,0.62,0)),'head':('chest',(0,1.02,0)),
   'armL':('chest',(-0.21,0.90,0)),'foreL':('armL',(-0.38,0.69,0)),'handL':('foreL',(-0.45,0.50,0)),
   'armR':('chest',(0.21,0.90,0)),'foreR':('armR',(0.38,0.69,0)),'handR':('foreR',(0.45,0.50,0)),
   'legL':('body',(-0.12,0.40,0)),'shinL':('legL',(-0.12,0.21,0)),'footL':('shinL',(-0.12,0.075,0)),
   'legR':('body',(0.12,0.40,0)),'shinR':('legR',(0.12,0.21,0)),'footR':('shinR',(0.12,0.075,0))}
B={}
for n,(p,(x,y,z)) in J.items():
    e=arm.edit_bones.new(n); e.head=(x,-z,y); e.tail=(x,-z,y+0.08)
    if p: e.parent=B[p]
    B[n]=e
bpy.ops.object.mode_set(mode='POSE')
sc=bpy.context.scene; sc.render.fps=60; sc.frame_start=0; sc.frame_end=60
for f in range(0,61,10):
    s=math.sin(f/60*2*math.pi)
    pb=ob.pose.bones['chest']; pb.rotation_mode='XYZ'; pb.rotation_euler=(0.03*s,0,0.02*s); pb.keyframe_insert('rotation_euler',frame=f)
    pb=ob.pose.bones['body']; pb.location=(0,0,-0.01*abs(s)); pb.keyframe_insert('location',frame=f)
bpy.ops.export_scene.gltf(filepath=sys.argv[-1],export_format='GLB',export_animations=True)
print('exported')
