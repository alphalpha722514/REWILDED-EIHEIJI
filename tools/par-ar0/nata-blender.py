# AR-0 診断：ゲームから書き出した構え（鉈・鞘つき）を Blender で読み、固い部品の位置と向きが書き出し元と同じかを比べる。
# 次に体の右の腕を回し、鉈が手の骨に付いて動くか（手から見た鉈の変換が変わらないか）を見る。
import bpy, sys, json, math
from mathutils import Matrix
argv=sys.argv[sys.argv.index('--')+1:]; src,ref_path,out=argv
ref=json.load(open(ref_path))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='TEMPERANCE')
C=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))  # glTF(Y上) → Blender(Z上)
roots=[o for o in bpy.context.scene.objects if o.parent is None]
arm=[o for o in bpy.context.scene.objects if o.type=='ARMATURE'][0]
def to_gltf(M): return C.inverted()@M@C
def find_root():
    # pm.root に当たる最上位の空（またはアーマチュアの親）
    o=arm
    while o.parent: o=o.parent
    return o
root=find_root()
res={'root':root.name,'objects':sorted(o.name for o in bpy.context.scene.objects)[:60],'rigid':{}}
bpy.context.view_layer.update()
Rinv=root.matrix_world.inverted()
for r in ref['rigid']:
    obs=[o for o in bpy.context.scene.objects if o.name.startswith(r['name'])]
    if not obs: res['rigid'][r['name']]='not found'; continue
    o=obs[0]
    M=to_gltf(Rinv@o.matrix_world)
    R=Matrix([r['mwRoot'][i*4:i*4+4] for i in range(4)]).transposed()  # three は列優先
    dpos=(M.translation-R.translation).length
    q1=M.to_quaternion(); q2=R.to_quaternion(); dang=math.degrees(q1.rotation_difference(q2).angle)
    s1=M.to_scale(); s2=R.to_scale()
    res['rigid'][r['name']]={'blender_obj':o.name,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'dpos_mm':round(dpos*1000,4),'dang_deg':round(dang,5),'scale_b':[round(x,4) for x in s1],'scale_t':[round(x,4) for x in s2]}
# 腕を回して鉈が付いてくるか
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE')
nata=[o for o in bpy.context.scene.objects if o.name.startswith('rig0_')][0]
def hand_rel():
    bpy.context.view_layer.update()
    pb=arm.pose.bones['handL']; Mh=arm.matrix_world@pb.matrix
    return Mh.inverted()@nata.matrix_world
before=hand_rel()
for n,e in {'armL':(math.radians(-60),0,math.radians(20)),'foreL':(math.radians(-80),0,0),'chest':(0,math.radians(25),0)}.items():
    pb=arm.pose.bones[n]; pb.rotation_mode='XYZ'; pb.rotation_euler=e
after=hand_rel()
res['follow_hand']={'dpos_mm':round((after.translation-before.translation).length*1000,4),'dang_deg':round(math.degrees(after.to_quaternion().rotation_difference(before.to_quaternion()).angle),5)}
json.dump(res,open(out,'w'),indent=1,ensure_ascii=False); print('done')
