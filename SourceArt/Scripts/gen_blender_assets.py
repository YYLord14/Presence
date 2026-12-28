"""
PRESENCE - Procedural Blender 5.3 FBX Asset Generator.
Creates clean UV-unwrapped, multi-material architectural & prop meshes in meters
and exports FBX with UE-compatible scale/axes.
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

OUT = r"D:\Unreal\Presence\SourceArt\Meshes"
os.makedirs(OUT, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name=name)
    return m


def assign_box_uv(bm, scale=1.0):
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def assign_planar_uv(bm, bounds_min, bounds_max, axis="xy"):
    uv_layer = bm.loops.layers.uv.verify()
    dx = max(bounds_max[0] - bounds_min[0], 1e-4)
    dy = max(bounds_max[1] - bounds_min[1], 1e-4)
    dz = max(bounds_max[2] - bounds_min[2], 1e-4)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            if axis == "xy":
                u = (co.x - bounds_min[0]) / dx
                v = (co.y - bounds_min[1]) / dy
            elif axis == "xz":
                u = (co.x - bounds_min[0]) / dx
                v = (co.z - bounds_min[2]) / dz
            else:
                u = (co.y - bounds_min[1]) / dy
                v = (co.z - bounds_min[2]) / dz
            loop[uv_layer].uv = (u, v)


def add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0, bevel_w=0.0):
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    if bevel_w > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=2, affect="EDGES")
    return verts


def add_cyl(bm, cx, cy, cz, r, h, segs=20, mat_idx=0, rot_euler=None):
    m = Matrix.Translation((cx, cy, cz))
    if rot_euler is not None:
        from mathutils import Euler
        m = m @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r, radius2=r, depth=h, matrix=m
    )
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = True
    return ret["verts"]


def export_fbx(name, bm, mat_names, smooth=False, uv_scale=1.0, custom_uv=False):
    if not custom_uv:
        assign_box_uv(bm, scale=uv_scale)
    if smooth:
        for f in bm.faces:
            f.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    for mn in mat_names:
        obj.data.materials.append(ensure_mat(mn))

    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    fbx_path = os.path.join(OUT, f"{name}.fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE" if smooth else "OFF",
        add_leaf_bones=False,
        bake_anim=False,
        object_types={"MESH"},
    )
    bpy.data.objects.remove(obj, do_unlink=True)
    print("EXPORTED", name)


# ------------------------------------------------------------------ 1. Doors & Architecture
def build_door_panel():
    # Pivot at hinge: X=0..1.04, Y=-0.025..0.025, Z=0..2.22
    bm = bmesh.new()
    # Main slab
    add_box(bm, 0.52, 0.0, 1.11, 1.04, 0.045, 2.22, mat_idx=0, bevel_w=0.004)
    # Recessed decorative trim frames (front & back)
    for side in (-0.024, 0.024):
        add_box(bm, 0.52, side, 1.56, 0.68, 0.008, 0.78, mat_idx=0, bevel_w=0.002)
        add_box(bm, 0.52, side, 0.60, 0.68, 0.008, 0.68, mat_idx=0, bevel_w=0.002)
    # Brass handle & backplate (both sides)
    for s in (-1.0, 1.0):
        add_box(bm, 0.94, s * 0.028, 1.04, 0.045, 0.010, 0.19, mat_idx=1)
        add_cyl(bm, 0.94, s * 0.052, 1.06, 0.010, 0.045, segs=12, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
        add_box(bm, 0.89, s * 0.072, 1.06, 0.12, 0.016, 0.018, mat_idx=1)
    # Brass peephole ring at eye height (1.56m)
    for s in (-1.0, 1.0):
        add_cyl(bm, 0.52, s * 0.026, 1.56, 0.016, 0.012, segs=16, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_DoorPanel", bm, ["M_WoodDoor", "M_Brass"], uv_scale=0.5)


def build_door_frame():
    bm = bmesh.new()
    # Left jamb, right jamb, top lintel (opening 1.06m wide x 2.24m high)
    add_box(bm, -0.56, 0.0, 1.14, 0.08, 0.22, 2.28, mat_idx=0, bevel_w=0.004)
    add_box(bm,  0.56, 0.0, 1.14, 0.08, 0.22, 2.28, mat_idx=0, bevel_w=0.004)
    add_box(bm,  0.00, 0.0, 2.26, 1.20, 0.22, 0.08, mat_idx=0, bevel_w=0.004)
    export_fbx("SM_DoorFrame", bm, ["M_WoodDoor"], uv_scale=0.5)


def build_wall_clock():
    bm = bmesh.new()
    # Outer dark ring + inner dial
    add_cyl(bm, 0, 0, 0, 0.17, 0.04, segs=32, mat_idx=0, rot_euler=(math.pi/2, 0, 0))
    add_cyl(bm, 0, 0.015, 0, 0.145, 0.015, segs=32, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    assign_planar_uv(bm, (-0.15, -0.05, -0.15), (0.15, 0.05, 0.15), axis="xz")
    export_fbx("SM_WallClock", bm, ["M_DarkMetal", "M_ClockFace"], smooth=True, custom_uv=True)


def build_nazar():
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0, 0.065, 0.018, segs=28, mat_idx=0, rot_euler=(math.pi/2, 0, 0))
    add_cyl(bm, 0, 0, 0.095, 0.004, 0.07, segs=8, mat_idx=1)
    assign_planar_uv(bm, (-0.065, -0.02, -0.065), (0.065, 0.02, 0.065), axis="xz")
    export_fbx("SM_Nazar", bm, ["M_Nazar", "M_DarkMetal"], smooth=True, custom_uv=True)


def build_intercom():
    bm = bmesh.new()
    # White plastic body
    add_box(bm, 0, 0.02, 0, 0.18, 0.04, 0.25, mat_idx=0, bevel_w=0.005)
    # Screen quad on front (+Y)
    add_box(bm, 0, 0.041, 0.045, 0.13, 0.004, 0.10, mat_idx=1)
    # Two buttons below screen
    add_box(bm, -0.035, 0.041, -0.065, 0.04, 0.008, 0.028, mat_idx=2)
    add_box(bm,  0.035, 0.041, -0.065, 0.04, 0.008, 0.028, mat_idx=3)
    assign_planar_uv(bm, (-0.065, 0, -0.005), (0.065, 0.05, 0.095), axis="xz")
    export_fbx("SM_Intercom", bm, ["M_WhitePlastic", "M_IntercomScreen", "M_DarkMetal", "M_Brass"], custom_uv=True)


def build_radiator():
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.30, 1.05, 0.06, 0.56, mat_idx=0, bevel_w=0.004)
    for i in range(14):
        x = -0.455 + i * 0.07
        add_box(bm, x, 0.032, 0.30, 0.035, 0.02, 0.52, mat_idx=0, bevel_w=0.002)
    add_cyl(bm, -0.54, 0, 0.12, 0.015, 0.24, segs=10, mat_idx=1)
    export_fbx("SM_Radiator", bm, ["M_WhitePlastic", "M_DarkMetal"], uv_scale=1.0)


def build_kombi():
    bm = bmesh.new()
    add_box(bm, 0, 0.15, 0.36, 0.42, 0.30, 0.72, mat_idx=0, bevel_w=0.008)
    add_box(bm, 0, 0.302, 0.22, 0.22, 0.006, 0.10, mat_idx=1)
    for i, x in enumerate((-0.12, -0.04, 0.04, 0.12)):
        add_cyl(bm, x, 0.15, -0.10, 0.012, 0.22, segs=10, mat_idx=2)
    export_fbx("SM_Kombi", bm, ["M_WhitePlastic", "M_DarkMetal", "M_Brass"], uv_scale=1.0)


def build_ceiling_lamp():
    bm = bmesh.new()
    add_cyl(bm, 0, 0, -0.02, 0.16, 0.04, segs=24, mat_idx=0)
    add_cyl(bm, 0, 0, -0.06, 0.13, 0.05, segs=24, mat_idx=1)
    export_fbx("SM_CeilingLamp", bm, ["M_DarkMetal", "M_GlassLit"], smooth=True)


# ------------------------------------------------------------------ 2. Furniture & Props
def build_coat_rack():
    # Empty wooden hook bar (no coat until player presses E)
    bm = bmesh.new()
    add_box(bm, 0, 0.015, 1.65, 0.65, 0.03, 0.12, mat_idx=0, bevel_w=0.004)
    for x in (-0.22, -0.07, 0.08, 0.23):
        add_cyl(bm, x, 0.05, 1.64, 0.008, 0.06, segs=10, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_CoatRack", bm, ["M_WoodDoor", "M_DarkMetal"], smooth=True)


def build_hanging_coat():
    # Separate coat mesh that hangs cleanly on hook #1 (+Z 0.85..1.65, protruding along -Y in UE local space)
    bm = bmesh.new()
    # Main dark wool coat body + flared hem
    add_box(bm, -0.18, 0.09, 1.22, 0.38, 0.11, 0.80, mat_idx=0, bevel_w=0.02)
    # Left & right sleeves
    add_box(bm, -0.36, 0.09, 1.25, 0.11, 0.09, 0.64, mat_idx=0, bevel_w=0.015)
    add_box(bm,  0.00, 0.09, 1.25, 0.11, 0.09, 0.64, mat_idx=0, bevel_w=0.015)
    # Collar & brass buttons so it reads unmistakably as a real coat even in dim light
    add_box(bm, -0.18, 0.12, 1.60, 0.18, 0.08, 0.09, mat_idx=0, bevel_w=0.01)
    for bz in (1.42, 1.28, 1.14):
        add_cyl(bm, -0.18, 0.148, bz, 0.011, 0.012, segs=10, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_HangingCoat", bm, ["M_FabricDark", "M_Brass"], smooth=True)


def build_drawer_and_key():
    # Chest of drawers cabinet (open top front cavity so SM_DrawerTop slides out!)
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.02, 0.84, 0.46, 0.04, mat_idx=0)           # bottom
    add_box(bm, 0, 0, 0.76, 0.86, 0.48, 0.04, mat_idx=0, bevel_w=0.004)  # top
    add_box(bm, -0.405, 0, 0.39, 0.03, 0.46, 0.74, mat_idx=0)       # left
    add_box(bm,  0.405, 0, 0.39, 0.03, 0.46, 0.74, mat_idx=0)       # right
    add_box(bm, 0, -0.215, 0.39, 0.82, 0.03, 0.74, mat_idx=0)       # back
    # Lower 2 fixed drawers
    add_box(bm, 0, 0.02, 0.17, 0.76, 0.42, 0.22, mat_idx=0, bevel_w=0.004)
    add_box(bm, 0, 0.02, 0.41, 0.76, 0.42, 0.22, mat_idx=0, bevel_w=0.004)
    for hz in (0.17, 0.41):
        add_cyl(bm, 0, 0.24, hz, 0.014, 0.024, segs=12, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_DrawerUnit", bm, ["M_WoodDoor", "M_Brass"], uv_scale=0.8)

    # Sliding top drawer (Z = 0.54..0.72)
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.55, 0.74, 0.40, 0.02, mat_idx=0)             # drawer floor
    add_box(bm, 0, 0.20, 0.63, 0.76, 0.025, 0.18, mat_idx=0, bevel_w=0.003)  # front face
    add_box(bm, -0.36, 0, 0.62, 0.02, 0.38, 0.14, mat_idx=0)
    add_box(bm,  0.36, 0, 0.62, 0.02, 0.38, 0.14, mat_idx=0)
    add_box(bm, 0, -0.19, 0.62, 0.72, 0.02, 0.14, mat_idx=0)
    add_cyl(bm, 0, 0.225, 0.63, 0.014, 0.024, segs=12, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_DrawerTop", bm, ["M_WoodDoor", "M_Brass"], uv_scale=0.8)

    # Brass key (16 cm readable scale)
    bm = bmesh.new()
    add_cyl(bm, 0, -0.05, 0.01, 0.032, 0.014, segs=16, mat_idx=0)
    add_box(bm, 0, 0.025, 0.01, 0.014, 0.11, 0.010, mat_idx=0)
    add_box(bm, 0.014, 0.065, 0.01, 0.022, 0.014, 0.010, mat_idx=0)
    add_box(bm, 0.012, 0.042, 0.01, 0.018, 0.012, 0.010, mat_idx=0)
    export_fbx("SM_Key", bm, ["M_Brass"], smooth=True)


def build_lived_in_home_props():
    # Doormat
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.008, 0.72, 0.46, 0.016, mat_idx=0, bevel_w=0.003)
    export_fbx("SM_Doormat", bm, ["M_FabricDark"])

    # Slippers pair
    bm = bmesh.new()
    for sx in (-0.07, 0.07):
        add_box(bm, sx, 0, 0.015, 0.09, 0.24, 0.025, mat_idx=0, bevel_w=0.008)
        add_box(bm, sx, 0.04, 0.038, 0.085, 0.11, 0.025, mat_idx=0, bevel_w=0.008)
    export_fbx("SM_Slippers", bm, ["M_Fabric"], smooth=True)

    # Turkish Teacup + Saucer
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.006, 0.06, 0.01, segs=20, mat_idx=0)
    add_cyl(bm, 0, 0, 0.045, 0.028, 0.075, segs=18, mat_idx=1)
    export_fbx("SM_Teacup", bm, ["M_CeramicTile", "M_GlassDark"], smooth=True)

    # TV Remote
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.01, 0.05, 0.19, 0.02, mat_idx=0, bevel_w=0.003)
    export_fbx("SM_Remote", bm, ["M_DarkMetal"])

    # Water Bottle
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.11, 0.042, 0.22, segs=16, mat_idx=0)
    add_cyl(bm, 0, 0, 0.235, 0.016, 0.03, segs=12, mat_idx=1)
    export_fbx("SM_WaterBottle", bm, ["M_GlassDark", "M_WhitePlastic"], smooth=True)

    # Hanging Bathroom Towel
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0, 0.012, 0.48, segs=10, mat_idx=0, rot_euler=(0, math.pi/2, 0))
    add_box(bm, 0, 0.02, -0.26, 0.36, 0.03, 0.52, mat_idx=1, bevel_w=0.008)
    export_fbx("SM_Towel", bm, ["M_DarkMetal", "M_Fabric"], smooth=True)

    # Bedside Table Lamp
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.015, 0.075, 0.03, segs=18, mat_idx=0)
    add_cyl(bm, 0, 0, 0.12,  0.014, 0.20, segs=12, mat_idx=0)
    add_cyl(bm, 0, 0, 0.27,  0.11,  0.16, segs=20, mat_idx=1)
    export_fbx("SM_TableLamp", bm, ["M_Brass", "M_GlassLit"], smooth=True)

    # Tall Gaunt Shadow Figure (~182cm) for peripheral / exterior / kitchen silhouettes
    bm = bmesh.new()
    # Legs
    for lx in (-0.11, 0.11):
        add_cyl(bm, lx, 0, 0.44, 0.065, 0.88, segs=12, mat_idx=0)
    # Torso & hunched shoulders
    add_box(bm, 0, 0, 1.18, 0.42, 0.22, 0.62, mat_idx=0, bevel_w=0.04)
    # Long hanging arms
    for ax in (-0.25, 0.25):
        add_cyl(bm, ax, 0.02, 1.08, 0.048, 0.68, segs=10, mat_idx=0)
    # Neck & head
    add_cyl(bm, 0, 0.02, 1.54, 0.055, 0.12, segs=12, mat_idx=0)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.115, matrix=Matrix.Translation((0, 0.03, 1.70)) @ Matrix.Diagonal((0.9, 1.0, 1.2, 1.0)))
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = 0
            f.smooth = True
    export_fbx("SM_ShadowFigure", bm, ["M_FabricDark"], smooth=True)


def build_pot():
    # Tencere (cooking pot with lid & two side handles)
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.07, 0.12, 0.14, segs=24, mat_idx=0)
    add_cyl(bm, 0, 0, 0.145, 0.125, 0.014, segs=24, mat_idx=0)
    add_cyl(bm, 0, 0, 0.165, 0.022, 0.025, segs=12, mat_idx=1)
    for sx in (-0.135, 0.135):
        add_box(bm, sx, 0, 0.11, 0.04, 0.045, 0.014, mat_idx=1, bevel_w=0.002)
    export_fbx("SM_Pot", bm, ["M_DarkMetal", "M_Brass"], smooth=True)


def build_realistic_home_details():
    # Skirting baseboard (1m segment)
    bm = bmesh.new()
    add_box(bm, 0, 0.012, 0.055, 1.0, 0.024, 0.11, mat_idx=0, bevel_w=0.004)
    export_fbx("SM_Baseboard", bm, ["M_WoodDoor"], uv_scale=0.5)

    # Wall light switch
    bm = bmesh.new()
    add_box(bm, 0, 0.008, 0, 0.085, 0.016, 0.085, mat_idx=0, bevel_w=0.002)
    add_box(bm, 0, 0.017, 0, 0.05, 0.008, 0.05, mat_idx=0, bevel_w=0.001)
    export_fbx("SM_WallSwitch", bm, ["M_WhitePlastic"])

    # Night Window + Curtains (1.8m wide x 1.6m tall)
    bm = bmesh.new()
    add_box(bm, 0, 0.01, 0, 1.80, 0.06, 1.60, mat_idx=0)  # dark night glass
    add_box(bm, -0.92, 0.03, 0, 0.06, 0.08, 1.68, mat_idx=1)
    add_box(bm,  0.92, 0.03, 0, 0.06, 0.08, 1.68, mat_idx=1)
    add_box(bm,  0.00, 0.03, 0.81, 1.90, 0.08, 0.06, mat_idx=1)
    add_box(bm,  0.00, 0.03, -0.81, 1.90, 0.08, 0.06, mat_idx=1)
    add_box(bm,  0.00, 0.03, 0, 0.05, 0.06, 1.56, mat_idx=1)
    # Curtain rod + side drapes
    add_cyl(bm, 0, 0.12, 0.96, 0.014, 2.30, segs=12, mat_idx=2, rot_euler=(0, math.pi/2, 0))
    add_box(bm, -0.95, 0.12, -0.15, 0.36, 0.10, 2.20, mat_idx=3, bevel_w=0.02)
    add_box(bm,  0.95, 0.12, -0.15, 0.36, 0.10, 2.20, mat_idx=3, bevel_w=0.02)
    export_fbx("SM_CurtainWindow", bm, ["M_GlassDark", "M_WhitePlastic", "M_DarkMetal", "M_Fabric"], smooth=True)

    # Kitchen Upper Cabinets
    bm = bmesh.new()
    add_box(bm, 0, 0.18, 0.36, 2.10, 0.36, 0.72, mat_idx=0, bevel_w=0.005)
    for i in range(4):
        x = -0.78 + i * 0.52
        add_box(bm, x, 0.365, 0.36, 0.48, 0.015, 0.66, mat_idx=1, bevel_w=0.003)
    export_fbx("SM_UpperCabinet", bm, ["M_WhitePlastic", "M_WoodDoor"])

    # Kitchen Fridge
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.92, 0.72, 0.70, 1.84, mat_idx=0, bevel_w=0.015)
    add_box(bm, 0, 0.355, 1.48, 0.68, 0.02, 0.62, mat_idx=0, bevel_w=0.006)
    add_box(bm, 0, 0.355, 0.58, 0.68, 0.02, 1.12, mat_idx=0, bevel_w=0.006)
    add_box(bm, -0.28, 0.375, 1.38, 0.02, 0.025, 0.25, mat_idx=1)
    add_box(bm, -0.28, 0.375, 0.85, 0.02, 0.025, 0.32, mat_idx=1)
    export_fbx("SM_Fridge", bm, ["M_WhitePlastic", "M_DarkMetal"], smooth=True)

    # Kitchen Table + 2 Chairs
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.75, 1.15, 0.75, 0.04, mat_idx=0, bevel_w=0.005)
    for x in (-0.50, 0.50):
        for y in (-0.30, 0.30):
            add_box(bm, x, y, 0.37, 0.05, 0.05, 0.74, mat_idx=0)
    for sx in (-0.75, 0.75):
        add_box(bm, sx, 0, 0.45, 0.42, 0.42, 0.04, mat_idx=0, bevel_w=0.004)
        add_box(bm, sx + (0.19 if sx > 0 else -0.19), 0, 0.70, 0.04, 0.42, 0.50, mat_idx=0, bevel_w=0.004)
        for lx in (-0.17, 0.17):
            for ly in (-0.17, 0.17):
                add_box(bm, sx + lx, ly, 0.22, 0.04, 0.04, 0.44, mat_idx=0)
    export_fbx("SM_DiningTable", bm, ["M_WoodDoor"])

    # Salon TV Unit + TV Screen
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.25, 1.65, 0.44, 0.50, mat_idx=0, bevel_w=0.005)
    add_box(bm, 0, 0.04, 0.58, 0.32, 0.18, 0.03, mat_idx=1)
    add_box(bm, 0, 0.04, 0.66, 0.06, 0.04, 0.16, mat_idx=1)
    add_box(bm, 0, 0.05, 1.02, 1.25, 0.05, 0.72, mat_idx=1, bevel_w=0.004)
    add_box(bm, 0, 0.078, 1.02, 1.19, 0.006, 0.66, mat_idx=2)
    export_fbx("SM_TVUnit", bm, ["M_WoodDoor", "M_DarkMetal", "M_GlassDark"])

    # Bookshelf (3 shelves)
    bm = bmesh.new()
    add_box(bm, 0, -0.16, 0.90, 0.96, 0.03, 1.80, mat_idx=0)
    add_box(bm, -0.465, 0, 0.90, 0.03, 0.34, 1.80, mat_idx=0)
    add_box(bm,  0.465, 0, 0.90, 0.03, 0.34, 1.80, mat_idx=0)
    for z in (0.04, 0.56, 1.08, 1.60, 1.78):
        add_box(bm, 0, 0, z, 0.92, 0.32, 0.03, mat_idx=0)
    export_fbx("SM_Bookshelf", bm, ["M_WoodDoor"])

    # Bedroom Nightstand
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.27, 0.48, 0.42, 0.54, mat_idx=0, bevel_w=0.005)
    add_box(bm, 0, 0.215, 0.36, 0.42, 0.015, 0.20, mat_idx=0, bevel_w=0.003)
    add_cyl(bm, 0, 0.23, 0.36, 0.01, 0.02, segs=10, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_Nightstand", bm, ["M_WoodDoor", "M_Brass"])

    # Ceramic Plate (3rd kitchen item)
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.012, 0.135, 0.022, segs=24, mat_idx=0)
    export_fbx("SM_Plate", bm, ["M_CeramicTile"], smooth=True)

    # Framed Painting
    bm = bmesh.new()
    add_box(bm, 0, 0.015, 0, 0.62, 0.03, 0.78, mat_idx=0, bevel_w=0.004)
    add_box(bm, 0, 0.028, 0, 0.52, 0.008, 0.68, mat_idx=1)
    export_fbx("SM_Painting", bm, ["M_WoodDoor", "M_FabricDark"])

    # 3-arm Salon Chandelier
    bm = bmesh.new()
    add_cyl(bm, 0, 0, -0.18, 0.018, 0.36, segs=10, mat_idx=0)
    for ang in (0.0, 2.094, 4.188):
        px, py = math.cos(ang) * 0.26, math.sin(ang) * 0.26
        add_box(bm, px * 0.5, py * 0.5, -0.34, 0.26, 0.02, 0.02, mat_idx=0)
        add_cyl(bm, px, py, -0.36, 0.075, 0.09, segs=16, mat_idx=1)
    export_fbx("SM_Chandelier", bm, ["M_Brass", "M_GlassLit"], smooth=True)


def build_shoe_rack():
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.43, 1.05, 0.36, 0.86, mat_idx=0, bevel_w=0.006)
    for x in (-0.25, 0.25):
        for z in (0.24, 0.62):
            add_box(bm, x, 0.185, z, 0.46, 0.018, 0.34, mat_idx=0, bevel_w=0.003)
            add_cyl(bm, x, 0.20, z + 0.08, 0.012, 0.02, segs=10, mat_idx=1, rot_euler=(math.pi/2, 0, 0))
    export_fbx("SM_ShoeRack", bm, ["M_WoodDoor", "M_Brass"], uv_scale=0.8)


def build_kitchen_counter():
    bm = bmesh.new()
    # Base cabinet + marble/stone top + recessed sink + faucet
    add_box(bm, 0, 0, 0.43, 2.20, 0.65, 0.86, mat_idx=0, bevel_w=0.005)
    add_box(bm, 0, 0.01, 0.89, 2.24, 0.68, 0.05, mat_idx=1, bevel_w=0.004)
    # Cabinet door grooves
    for i in range(4):
        x = -0.81 + i * 0.54
        add_box(bm, x, 0.33, 0.43, 0.50, 0.015, 0.76, mat_idx=0, bevel_w=0.003)
    # Sink rim & faucet
    add_box(bm, -0.55, 0.0, 0.92, 0.58, 0.44, 0.02, mat_idx=2, bevel_w=0.003)
    add_cyl(bm, -0.55, -0.22, 1.04, 0.014, 0.22, segs=10, mat_idx=2)
    add_box(bm, -0.55, -0.14, 1.15, 0.024, 0.16, 0.024, mat_idx=2)
    export_fbx("SM_KitchenCounter", bm, ["M_WhitePlastic", "M_Concrete", "M_DarkMetal"], uv_scale=0.6)


def build_pan():
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.025, 0.14, 0.05, segs=24, mat_idx=0)
    add_box(bm, 0.23, 0, 0.04, 0.22, 0.028, 0.016, mat_idx=1, bevel_w=0.003)
    export_fbx("SM_Pan", bm, ["M_DarkMetal", "M_WoodDoor"], smooth=True)


def build_sofa():
    bm = bmesh.new()
    # Base, seat cushions, back cushions, armrests, legs
    add_box(bm, 0, 0, 0.18, 2.25, 0.88, 0.24, mat_idx=0, bevel_w=0.015)
    for x in (-0.66, 0.0, 0.66):
        add_box(bm, x, 0.05, 0.36, 0.64, 0.74, 0.16, mat_idx=0, bevel_w=0.025)
        add_box(bm, x, -0.28, 0.62, 0.64, 0.22, 0.44, mat_idx=0, bevel_w=0.025)
    for x in (-1.04, 1.04):
        add_box(bm, x, 0.0, 0.42, 0.18, 0.88, 0.50, mat_idx=0, bevel_w=0.02)
    for x in (-1.0, 1.0):
        for y in (-0.36, 0.36):
            add_cyl(bm, x, y, 0.04, 0.025, 0.08, segs=10, mat_idx=1)
    export_fbx("SM_Sofa", bm, ["M_Fabric", "M_WoodDoor"], smooth=True, uv_scale=1.2)


def build_coffee_table():
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.42, 1.25, 0.65, 0.04, mat_idx=0, bevel_w=0.005)
    for x in (-0.54, 0.54):
        for y in (-0.25, 0.25):
            add_box(bm, x, y, 0.20, 0.05, 0.05, 0.40, mat_idx=0, bevel_w=0.003)
    export_fbx("SM_CoffeeTable", bm, ["M_WoodDoor"], uv_scale=0.8)


def build_kilim_rug():
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.006, 2.40, 1.60, 0.012, mat_idx=0, bevel_w=0.003)
    assign_planar_uv(bm, (-1.20, -0.80, 0), (1.20, 0.80, 0.02), axis="xy")
    export_fbx("SM_KilimRug", bm, ["M_Kilim"], custom_uv=True)


def build_bed():
    bm = bmesh.new()
    # Frame + headboard + mattress + 2 pillows + blanket
    add_box(bm, 0, 0, 0.16, 1.56, 2.08, 0.24, mat_idx=0, bevel_w=0.006)
    add_box(bm, 0, -0.99, 0.58, 1.56, 0.08, 0.98, mat_idx=0, bevel_w=0.008)
    add_box(bm, 0, 0.03, 0.36, 1.48, 1.96, 0.22, mat_idx=1, bevel_w=0.025)
    add_box(bm, 0, 0.34, 0.40, 1.50, 1.32, 0.18, mat_idx=2, bevel_w=0.025)
    for x in (-0.36, 0.36):
        add_box(bm, x, -0.72, 0.52, 0.58, 0.36, 0.12, mat_idx=1, bevel_w=0.02)
    export_fbx("SM_Bed", bm, ["M_WoodDoor", "M_WhitePlastic", "M_Fabric"], smooth=True)


def build_wardrobe():
    bm = bmesh.new()
    add_box(bm, 0, 0, 1.08, 1.30, 0.60, 2.16, mat_idx=0, bevel_w=0.006)
    for x in (-0.32, 0.32):
        add_box(bm, x, 0.305, 1.08, 0.61, 0.018, 2.04, mat_idx=0, bevel_w=0.003)
    for x in (-0.05, 0.05):
        add_box(bm, x, 0.32, 1.08, 0.018, 0.022, 0.18, mat_idx=1)
    export_fbx("SM_Wardrobe", bm, ["M_WoodDoor", "M_Brass"], uv_scale=0.6)


def build_bathroom_sink():
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.41, 0.85, 0.48, 0.82, mat_idx=0, bevel_w=0.005)
    add_box(bm, 0, 0, 0.85, 0.88, 0.50, 0.06, mat_idx=1, bevel_w=0.008)
    add_cyl(bm, 0, -0.18, 0.96, 0.014, 0.16, segs=10, mat_idx=2)
    export_fbx("SM_BathroomSink", bm, ["M_WhitePlastic", "M_CeramicTile", "M_DarkMetal"])


def build_toilet():
    bm = bmesh.new()
    add_cyl(bm, 0, 0.08, 0.21, 0.19, 0.42, segs=20, mat_idx=0)
    add_box(bm, 0, -0.18, 0.48, 0.38, 0.18, 0.46, mat_idx=0, bevel_w=0.01)
    export_fbx("SM_Toilet", bm, ["M_CeramicTile"], smooth=True)


def build_mirror():
    bm = bmesh.new()
    add_box(bm, 0, 0.015, 0, 0.90, 0.03, 1.06, mat_idx=0, bevel_w=0.004)
    add_box(bm, 0, 0.031, 0, 0.80, 0.005, 0.96, mat_idx=1)
    export_fbx("SM_MirrorFrame", bm, ["M_WoodDoor", "M_Mirror"])


# ------------------------------------------------------------------ 3. Severed Head Scare, Props, Stairwell, Exterior
def build_severed_head():
    """Sculpted realistic-silhouette head + neck + hair cap for the bathroom scare."""
    bm = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.115)
    for v in ret["verts"]:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Elongate skull vertically, narrow slightly at jaw
        z *= 1.24
        y *= 1.08
        if z < 0:
            t = min(1.0, -z / 0.14)
            x *= (1.0 - 0.32 * t)
            if y > 0:
                y *= (1.0 - 0.15 * t)
        # Eye sockets (depress front-upper)
        for ex in (-0.038, 0.038):
            d_eye = math.hypot(x - ex, z - 0.025)
            if y > 0.03 and d_eye < 0.028:
                y -= 0.024 * (1.0 - d_eye / 0.028)
        # Nose bridge
        if y > 0.04 and abs(x) < 0.022 and -0.025 < z < 0.035:
            ny = (1.0 - abs(x) / 0.022) * math.sin(max(0.0, (0.035 - z) / 0.06) * math.pi * 0.65)
            y += 0.034 * ny
        # Mouth slit
        if y > 0.04 and abs(x) < 0.032 and abs(z + 0.055) < 0.012:
            y -= 0.014 * (1.0 - abs(z + 0.055) / 0.012)
        v.co = Vector((x, y, z))

    for f in bm.faces:
        f.material_index = 0
        f.smooth = True

    # Severed neck stump
    add_cyl(bm, 0, -0.01, -0.15, 0.052, 0.09, segs=18, mat_idx=0)
    # Dark tangled hair cap over top/back of skull
    ret_h = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.122)
    for v in ret_h["verts"]:
        v.co.z *= 1.26
        v.co.y *= 1.12
        # Push hair slightly backward & down on back of skull
        if v.co.y > 0.03 and v.co.z < 0.08:
            v.co.y -= 0.035
        v.co += Vector((0, -0.008, 0.012))
    for v in ret_h["verts"]:
        for f in v.link_faces:
            f.material_index = 1
            f.smooth = True

    export_fbx("SM_SeveredHead", bm, ["M_Skin", "M_Hair"], smooth=True, uv_scale=3.0)


def build_scatter_props():
    # Cup
    bm = bmesh.new()
    add_cyl(bm, 0, 0, 0.05, 0.042, 0.10, segs=16, mat_idx=0)
    export_fbx("SM_Cup", bm, ["M_CeramicTile"], smooth=True)

    # Book
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.018, 0.24, 0.17, 0.036, mat_idx=0, bevel_w=0.003)
    export_fbx("SM_Book", bm, ["M_FabricDark"])

    # Newspaper
    bm = bmesh.new()
    add_box(bm, 0, 0, 0.005, 0.34, 0.46, 0.01, mat_idx=0)
    assign_planar_uv(bm, (-0.17, -0.23, 0), (0.17, 0.23, 0.02), axis="xy")
    export_fbx("SM_Newspaper", bm, ["M_Newspaper"], custom_uv=True)

    # Police tape strip (1.3m long)
    bm = bmesh.new()
    add_box(bm, 0, 0, 0, 1.30, 0.004, 0.075, mat_idx=0)
    assign_planar_uv(bm, (-0.65, -0.01, -0.038), (0.65, 0.01, 0.038), axis="xz")
    export_fbx("SM_PoliceTape", bm, ["M_PoliceTape"], custom_uv=True)

    # Brass number plate
    bm = bmesh.new()
    add_box(bm, 0, 0, 0, 0.10, 0.008, 0.065, mat_idx=0)
    assign_planar_uv(bm, (-0.05, -0.01, -0.032), (0.05, 0.01, 0.032), axis="xz")
    export_fbx("SM_DoorPlate8", bm, ["M_DoorPlate8"], custom_uv=True)


def build_stair_flight():
    bm = bmesh.new()
    # 8 concrete steps climbing +X, +Z (each step 0.28m deep, 0.18m high, 1.30m wide)
    for i in range(8):
        x = i * 0.28 + 0.14
        z = i * 0.18 + 0.09
        add_box(bm, x, 0, z, 0.28, 1.30, 0.18, mat_idx=0, bevel_w=0.004)
    # Railing along -Y side
    for i in range(0, 8, 2):
        x = i * 0.28 + 0.14
        z = i * 0.18 + 0.56
        add_cyl(bm, x, -0.60, z, 0.012, 0.85, segs=8, mat_idx=1)
    # Sloped handrail
    hand_len = math.hypot(8 * 0.28, 8 * 0.18)
    slope = math.atan2(8 * 0.18, 8 * 0.28)
    add_cyl(bm, 4 * 0.28, -0.60, 4 * 0.18 + 0.96, 0.022, hand_len, segs=12, mat_idx=2, rot_euler=(0, math.pi/2 - slope, 0))
    export_fbx("SM_StairFlight", bm, ["M_Concrete", "M_DarkMetal", "M_WoodDoor"], uv_scale=0.6)


def build_police_car():
    bm = bmesh.new()
    # Main body + cabin + 4 wheels + red/blue lightbar
    add_box(bm, 0, 0, 0.52, 4.40, 1.85, 0.62, mat_idx=0, bevel_w=0.05)
    add_box(bm, -0.15, 0, 1.05, 2.25, 1.62, 0.52, mat_idx=1, bevel_w=0.04)
    # Side stripe
    add_box(bm, 0, 0, 0.56, 4.42, 1.87, 0.14, mat_idx=2)
    # Wheels
    for x in (-1.35, 1.35):
        for y in (-0.92, 0.92):
            add_cyl(bm, x, y, 0.34, 0.34, 0.22, segs=20, mat_idx=3, rot_euler=(math.pi/2, 0, 0))
    # Roof lightbar (red left, blue right)
    add_box(bm, -0.15, -0.30, 1.36, 0.26, 0.55, 0.11, mat_idx=4, bevel_w=0.01)
    add_box(bm, -0.15,  0.30, 1.36, 0.26, 0.55, 0.11, mat_idx=5, bevel_w=0.01)
    export_fbx("SM_PoliceCar", bm, ["M_WhitePlastic", "M_GlassDark", "M_Nazar", "M_DarkMetal", "M_PoliceRed", "M_PoliceBlue"], smooth=True)


def build_exterior_building():
    # Apartment facade block (14m wide x 12m tall x 0.4m thick) with recessed windows & balconies
    bm = bmesh.new()
    add_box(bm, 0, 0, 6.0, 14.0, 0.40, 12.0, mat_idx=0)
    # Entrance canopy & glowing glass door
    add_box(bm, 0, 0.85, 2.75, 3.20, 1.50, 0.16, mat_idx=1)
    add_box(bm, 0, 0.25, 1.25, 2.10, 0.12, 2.50, mat_idx=2)
    # Windows & balconies (3 rows x 4 cols)
    for row_z in (2.0, 5.2, 8.4):
        for col_x in (-4.8, -1.7, 1.7, 4.8):
            if row_z == 2.0 and abs(col_x) < 2.0:
                continue
            mat_win = 2 if (row_z == 5.2 and col_x == -1.7) else 3
            add_box(bm, col_x, 0.21, row_z, 1.50, 0.06, 1.65, mat_idx=mat_win)
            if col_x > 0 and row_z >= 5.0:
                add_box(bm, col_x, 0.70, row_z - 0.85, 2.10, 1.00, 0.14, mat_idx=1)
                add_box(bm, col_x, 1.16, row_z - 0.35, 2.10, 0.04, 0.86, mat_idx=4)
    export_fbx("SM_ExteriorBuilding", bm, ["M_Facade", "M_Concrete", "M_GlassLit", "M_GlassDark", "M_DarkMetal"], uv_scale=0.35)


if __name__ == "__main__":
    clear_scene()
    build_door_panel()
    build_door_frame()
    build_wall_clock()
    build_nazar()
    build_intercom()
    build_radiator()
    build_kombi()
    build_ceiling_lamp()
    build_coat_rack()
    build_hanging_coat()
    build_drawer_and_key()
    build_lived_in_home_props()
    # SM_TableLamp is built inside build_lived_in_home_props()
    build_pot()
    build_realistic_home_details()
    build_shoe_rack()
    build_kitchen_counter()
    build_pan()
    build_sofa()
    build_coffee_table()
    build_kilim_rug()
    build_bed()
    build_wardrobe()
    build_bathroom_sink()
    build_toilet()
    build_mirror()
    build_severed_head()
    build_scatter_props()
    build_stair_flight()
    build_police_car()
    build_exterior_building()
    print("ALL_BLENDER_MESHES_DONE")
