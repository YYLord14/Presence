import os
import glob
import unreal

TEX_SRC = r"D:\Unreal\Presence\SourceArt\Textures"
AUD_SRC = r"D:\Unreal\Presence\SourceArt\Audio"
MESH_SRC = r"D:\Unreal\Presence\SourceArt\Meshes"

PKG_TEX = "/Game/Presence/Textures"
PKG_AUD = "/Game/Presence/Audio"
PKG_MAT = "/Game/Presence/Materials"
PKG_MESH = "/Game/Presence/Meshes"


def ensure_dirs():
    for d in (PKG_TEX, PKG_AUD, PKG_MAT, PKG_MESH):
        if not unreal.EditorAssetLibrary.does_directory_exist(d):
            unreal.EditorAssetLibrary.make_directory(d)


def import_textures():
    at = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    for path in sorted(glob.glob(os.path.join(TEX_SRC, "*.png"))):
        name = os.path.splitext(os.path.basename(path))[0]
        t = unreal.AssetImportTask()
        t.filename = path
        t.destination_path = PKG_TEX
        t.destination_name = name
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
    at.import_asset_tasks(tasks)

    for path in sorted(glob.glob(os.path.join(TEX_SRC, "*.png"))):
        name = os.path.splitext(os.path.basename(path))[0]
        tex = unreal.EditorAssetLibrary.load_asset(f"{PKG_TEX}/{name}")
        if not tex:
            continue
        if name.endswith("_N"):
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
        elif name.endswith("_ORH"):
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            tex.set_editor_property("srgb", False)
        else:
            tex.set_editor_property("srgb", True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    print(f"IMPORTED_TEXTURES: {len(tasks)}")


def import_audio():
    at = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    for path in sorted(glob.glob(os.path.join(AUD_SRC, "*.wav"))):
        name = os.path.splitext(os.path.basename(path))[0]
        t = unreal.AssetImportTask()
        t.filename = path
        t.destination_path = PKG_AUD
        t.destination_name = name
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
    at.import_asset_tasks(tasks)

    loop_prefixes = ("AMB_", "MUS_", "SFX_Siren", "SFX_Heartbeat", "SFX_RopeCreak")
    for path in sorted(glob.glob(os.path.join(AUD_SRC, "*.wav"))):
        name = os.path.splitext(os.path.basename(path))[0]
        sw = unreal.EditorAssetLibrary.load_asset(f"{PKG_AUD}/{name}")
        if sw and name.startswith(loop_prefixes):
            sw.set_editor_property("looping", True)
            unreal.EditorAssetLibrary.save_loaded_asset(sw)
    print(f"IMPORTED_AUDIO: {len(tasks)}")


def get_or_create_material(name):
    pkg = f"{PKG_MAT}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(pkg):
        mat = unreal.EditorAssetLibrary.load_asset(pkg)
        unreal.MaterialEditingLibrary.delete_all_material_expressions(mat)
        return mat
    at = unreal.AssetToolsHelpers.get_asset_tools()
    return at.create_asset(name, PKG_MAT, unreal.Material, unreal.MaterialFactoryNew())


def make_pbr_material(mat_name, tex_prefix, uv_tiling=1.0, bump_height=0.008, metallic_val=0.0, enable_tess=False, world_uv_cm=0.0, vertical_world_uv=False):
    mat = get_or_create_material(mat_name)
    mel = unreal.MaterialEditingLibrary

    bc_tex = unreal.EditorAssetLibrary.load_asset(f"{PKG_TEX}/T_{tex_prefix}_BC")
    n_tex = unreal.EditorAssetLibrary.load_asset(f"{PKG_TEX}/T_{tex_prefix}_N")
    orh_tex = unreal.EditorAssetLibrary.load_asset(f"{PKG_TEX}/T_{tex_prefix}_ORH")

    if world_uv_cm > 0.0:
        wp = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1100, 0)
        div = mel.create_material_expression(mat, unreal.MaterialExpressionDivide, -920, 0)
        c_scale = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -1100, 120)
        c_scale.set_editor_property("r", world_uv_cm)
        mel.connect_material_expressions(wp, "", div, "A")
        mel.connect_material_expressions(c_scale, "", div, "B")

        if vertical_world_uv:
            mx = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -760, -80)
            mx.set_editor_property("r", True); mx.set_editor_property("g", False); mx.set_editor_property("b", False)
            my = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -760, 20)
            my.set_editor_property("r", False); my.set_editor_property("g", True); my.set_editor_property("b", False)
            mz = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -760, 120)
            mz.set_editor_property("r", False); mz.set_editor_property("g", False); mz.set_editor_property("b", True)
            add_xy = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -620, -30)
            mel.connect_material_expressions(div, "", mx, "")
            mel.connect_material_expressions(div, "", my, "")
            mel.connect_material_expressions(div, "", mz, "")
            mel.connect_material_expressions(mx, "", add_xy, "A")
            mel.connect_material_expressions(my, "", add_xy, "B")
            tc = mel.create_material_expression(mat, unreal.MaterialExpressionAppendVector, -480, 0)
            mel.connect_material_expressions(add_xy, "", tc, "A")
            mel.connect_material_expressions(mz, "", tc, "B")
        else:
            tc = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -740, 0)
            tc.set_editor_property("r", True); tc.set_editor_property("g", True); tc.set_editor_property("b", False)
            mel.connect_material_expressions(div, "", tc, "")
    else:
        tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
        tc.set_editor_property("u_tiling", uv_tiling)
        tc.set_editor_property("v_tiling", uv_tiling)

    uv_node = tc
    uv_out = ""

    if orh_tex and bump_height > 0.0 and world_uv_cm <= 0.0:
        h_samp = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -680, 320)
        h_samp.set_editor_property("texture", orh_tex)
        h_samp.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        mel.connect_material_expressions(tc, "", h_samp, "UVs")

        bump = mel.create_material_expression(mat, unreal.MaterialExpressionBumpOffset, -460, 220)
        bump.set_editor_property("height_ratio", bump_height)
        mel.connect_material_expressions(tc, "", bump, "Coordinate")
        mel.connect_material_expressions(h_samp, "B", bump, "Height")
        uv_node = bump

    if bc_tex:
        bc_samp = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -240, -240)
        bc_samp.set_editor_property("texture", bc_tex)
        mel.connect_material_expressions(uv_node, uv_out, bc_samp, "UVs")
        mel.connect_material_property(bc_samp, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    if n_tex:
        n_samp = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -240, 20)
        n_samp.set_editor_property("texture", n_tex)
        n_samp.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        mel.connect_material_expressions(uv_node, uv_out, n_samp, "UVs")
        mel.connect_material_property(n_samp, "RGB", unreal.MaterialProperty.MP_NORMAL)

    if orh_tex:
        orh_samp = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -240, 280)
        orh_samp.set_editor_property("texture", orh_tex)
        orh_samp.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        mel.connect_material_expressions(uv_node, uv_out, orh_samp, "UVs")
        mel.connect_material_property(orh_samp, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        mel.connect_material_property(orh_samp, "G", unreal.MaterialProperty.MP_ROUGHNESS)

    if metallic_val > 0.0:
        met = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -240, 520)
        met.set_editor_property("r", metallic_val)
        mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)

    if enable_tess:
        mat.set_editor_property("enable_tessellation", True)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def make_simple_material(mat_name, color, roughness=0.5, metallic=0.0, emissive=None, tex_name=None, emissive_tex=None):
    mat = get_or_create_material(mat_name)
    mel = unreal.MaterialEditingLibrary

    if tex_name:
        tex = unreal.EditorAssetLibrary.load_asset(f"{PKG_TEX}/{tex_name}")
        if tex:
            ts = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -300, -160)
            ts.set_editor_property("texture", tex)
            mel.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -160)
        col.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
        mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    met = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 40)
    met.set_editor_property("r", metallic)
    mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)

    rgh = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 140)
    rgh.set_editor_property("r", roughness)
    mel.connect_material_property(rgh, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if emissive_tex:
        etex = unreal.EditorAssetLibrary.load_asset(emissive_tex)
        if etex:
            es = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -300, 260)
            es.set_editor_property("texture", etex)
            mel.connect_material_property(es, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    elif emissive:
        em = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 260)
        em.set_editor_property("constant", unreal.LinearColor(*emissive, 1.0))
        mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def build_all_materials():
    # Create RenderTarget2D for Intercom screen
    rt_path = f"{PKG_TEX}/RT_Intercom"
    if not unreal.EditorAssetLibrary.does_asset_exist(rt_path):
        at = unreal.AssetToolsHelpers.get_asset_tools()
        rt = at.create_asset("RT_Intercom", PKG_TEX, unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
        if rt:
            rt.set_editor_property("size_x", 320)
            rt.set_editor_property("size_y", 240)
            unreal.EditorAssetLibrary.save_loaded_asset(rt)

    # Full PBR sets (World-Space real-world scale for architecture + Normal + AO + Roughness + Displacement)
    make_pbr_material("M_PlasterWall",        "PlasterWall",        world_uv_cm=260.0, vertical_world_uv=True, enable_tess=False)
    make_pbr_material("M_CeilingStained",     "CeilingStained",     world_uv_cm=300.0, vertical_world_uv=False)
    make_pbr_material("M_ParquetHerringbone", "ParquetHerringbone", world_uv_cm=115.0, vertical_world_uv=False)
    make_pbr_material("M_WoodDoor",           "WoodDoor",           uv_tiling=1.0, bump_height=0.008)
    make_pbr_material("M_Concrete",           "Concrete",           world_uv_cm=220.0, vertical_world_uv=False)
    make_pbr_material("M_CeramicTile",        "CeramicTile",        world_uv_cm=130.0, vertical_world_uv=True)
    make_pbr_material("M_CeramicFloor",       "CeramicTile",        world_uv_cm=130.0, vertical_world_uv=False)
    make_pbr_material("M_Facade",             "Facade",             uv_tiling=1.0, bump_height=0.010)
    make_pbr_material("M_Fabric",             "Fabric",             uv_tiling=2.0, bump_height=0.006)
    make_pbr_material("M_Asphalt",            "Asphalt",            world_uv_cm=350.0, vertical_world_uv=False)
    make_pbr_material("M_Skin",               "Skin",               uv_tiling=1.0, bump_height=0.006)
    make_pbr_material("M_Hair",               "Hair",               uv_tiling=1.0, bump_height=0.008)
    make_pbr_material("M_Kilim",              "Kilim",              uv_tiling=1.0, bump_height=0.010)

    # Props / Emissives / Metals
    make_simple_material("M_NightBuilding",  (0.15, 0.15, 0.16), roughness=0.85, tex_name="T_NightBuilding_BC", emissive_tex=f"{PKG_TEX}/T_NightBuilding_E")
    make_simple_material("M_PoliceTape",     (0.9, 0.1, 0.1),    roughness=0.45, tex_name="T_PoliceTape_BC")
    make_simple_material("M_DoorPlate8",     (0.8, 0.6, 0.2),    roughness=0.35, metallic=0.85, tex_name="T_DoorPlate8_BC")
    make_simple_material("M_ClockFace",      (0.9, 0.9, 0.85),   roughness=0.4,  tex_name="T_ClockFace_BC")
    make_simple_material("M_Nazar",          (0.05, 0.2, 0.7),   roughness=0.12, tex_name="T_Nazar_BC")
    make_simple_material("M_Newspaper",      (0.8, 0.78, 0.7),   roughness=0.85, tex_name="T_Newspaper_BC")
    make_simple_material("M_IntercomScreen", (0.05, 0.06, 0.07), roughness=0.15, emissive_tex=rt_path)
    make_simple_material("M_Brass",          (0.78, 0.58, 0.22), roughness=0.28, metallic=0.95)
    make_simple_material("M_DarkMetal",      (0.10, 0.10, 0.11), roughness=0.40, metallic=0.88)
    make_simple_material("M_WhitePlastic",   (0.84, 0.83, 0.80), roughness=0.35, metallic=0.05)
    make_simple_material("M_FabricDark",     (0.07, 0.07, 0.08), roughness=0.92)
    make_simple_material("M_GlassLit",       (1.0, 0.86, 0.62),  roughness=0.15, emissive=(3.2, 2.5, 1.4))
    make_simple_material("M_GlassDark",      (0.03, 0.04, 0.06), roughness=0.08, metallic=0.2)
    make_simple_material("M_Mirror",         (0.06, 0.07, 0.08), roughness=0.04, metallic=0.95)
    make_simple_material("M_PoliceRed",      (0.9, 0.05, 0.05),  roughness=0.15, emissive=(6.0, 0.2, 0.2))
    make_simple_material("M_PoliceBlue",     (0.05, 0.2, 0.95),  roughness=0.15, emissive=(0.2, 1.2, 7.0))
    print("MATERIALS_BUILT")


def import_meshes():
    at = unreal.AssetToolsHelpers.get_asset_tools()
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    tasks = []
    for path in sorted(glob.glob(os.path.join(MESH_SRC, "*.fbx"))):
        name = os.path.splitext(os.path.basename(path))[0]
        opts = unreal.FbxImportUI()
        opts.import_mesh = True
        opts.import_textures = False
        opts.import_materials = False
        opts.import_as_skeletal = False
        opts.static_mesh_import_data.combine_meshes = True
        opts.static_mesh_import_data.generate_lightmap_u_vs = True
        opts.static_mesh_import_data.auto_generate_collision = True

        t = unreal.AssetImportTask()
        t.filename = path
        t.destination_path = PKG_MESH
        t.destination_name = name
        t.replace_existing = True
        t.automated = True
        t.save = True
        t.options = opts
        tasks.append(t)

    at.import_asset_tasks(tasks)

    nanite_enable = {"SM_ExteriorBuilding", "SM_StairFlight", "SM_Sofa", "SM_Bed", "SM_SeveredHead"}
    complex_collision = {"SM_DoorFrame", "SM_StairFlight", "SM_ExteriorBuilding", "SM_CurtainWindow", "SM_Bookshelf"}
    for path in sorted(glob.glob(os.path.join(MESH_SRC, "*.fbx"))):
        name = os.path.splitext(os.path.basename(path))[0]
        sm = unreal.EditorAssetLibrary.load_asset(f"{PKG_MESH}/{name}")
        if not sm:
            continue
        # Assign materials by slot name
        static_mats = sm.get_editor_property("static_materials")
        for idx, smat in enumerate(static_mats):
            slot_name = str(smat.get_editor_property("material_slot_name"))
            mat_asset = unreal.EditorAssetLibrary.load_asset(f"{PKG_MAT}/{slot_name}")
            if mat_asset:
                sm.set_material(idx, mat_asset)
        if name in complex_collision:
            bs = sm.get_editor_property("body_setup")
            if bs:
                bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if name in nanite_enable:
            ns = smes.get_nanite_settings(sm)
            ns.enabled = True
            smes.set_nanite_settings(sm, ns)
        unreal.EditorAssetLibrary.save_loaded_asset(sm)
    print(f"IMPORTED_MESHES: {len(tasks)}")


if __name__ == "__main__":
    ensure_dirs()
    import_textures()
    import_audio()
    build_all_materials()
    import_meshes()
    print("ASSET_PIPELINE_COMPLETE")
