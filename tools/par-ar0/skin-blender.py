# AR-0：同じ動きを Blender で評価し（アーマチュアの変形後）、three の頂点ごとに最も近い Blender の頂点までの距離を測る
import bpy, sys, json
from mathutils import kdtree, Vector
argv=sys.argv[sys.argv.index('--')+1:]; src,pts_path,out=argv
P=json.load(open(pts_path))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=60
bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='TEMPERANCE')
sc=bpy.context.scene; res={}
for f in ['0','10']:
    sc.frame_set(int(f)); dg=bpy.context.evaluated_depsgraph_get(); verts=[]
    for o in sc.objects:
        if o.type!='MESH' or not any(md.type=='ARMATURE' for md in o.modifiers): continue
        e=o.evaluated_get(dg); me=e.to_mesh(); M=e.matrix_world
        for v in me.vertices: w=M@v.co; verts.append((w.x,w.z,-w.y))
        e.to_mesh_clear()
    kd=kdtree.KDTree(len(verts))
    for i,v in enumerate(verts): kd.insert(v,i)
    kd.balance(); ds=sorted(kd.find(Vector(p))[2] for p in P[f])
    res[f]={'blenderVerts':len(verts),'points':len(ds),'maxMm':round(ds[-1]*1000,4),'p99Mm':round(ds[int(len(ds)*.99)]*1000,4)}
json.dump(res,open(out,'w')); print(res)
