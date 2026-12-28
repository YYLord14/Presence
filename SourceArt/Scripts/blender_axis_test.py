import bpy, bmesh, sys
from mathutils import Matrix

out = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

bm = bmesh.new()
# big box centered at +X (1m), small box at +Y (1m), tiny at +Z
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((1.0, 0, 0)) @ Matrix.Diagonal((0.4, 0.2, 0.2, 1)))
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 1.0, 0)) @ Matrix.Diagonal((0.1, 0.1, 0.1, 1)))
bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.5)) @ Matrix.Diagonal((0.05, 0.05, 0.05, 1)))
me = bpy.data.meshes.new("SM_AxisTest")
bm.to_mesh(me)
ob = bpy.data.objects.new("SM_AxisTest", me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                         object_types={"MESH"})
print("AXIS_TEST_EXPORTED", out)
