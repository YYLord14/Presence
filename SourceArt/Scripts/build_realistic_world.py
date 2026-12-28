import unreal

APT_MAP = "/Game/Presence/Maps/Lvl_Apartment"
PKG_MESH = "/Game/Presence/Meshes"
PKG_MAT = "/Game/Presence/Materials"
PKG_TEX = "/Game/Presence/Textures"


def load_mesh(name):
    return unreal.EditorAssetLibrary.load_asset(f"{PKG_MESH}/{name}")


def load_mat(name):
    return unreal.EditorAssetLibrary.load_asset(f"{PKG_MAT}/{name}")


def spawn_box(eas, cube, mat, label, folder, x0, y0, z0, x1, y1, z1, tag=None, movable=False):
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = abs(x1 - x0) / 100.0, abs(y1 - y0) / 100.0, abs(z1 - z0) / 100.0
    if sx <= 0.001 or sy <= 0.001 or sz <= 0.001:
        return None
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(cx, cy, cz))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    smc = a.static_mesh_component
    smc.set_static_mesh(cube)
    smc.set_world_scale3d(unreal.Vector(sx, sy, sz))
    if mat:
        smc.set_material(0, mat)
    if movable:
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
    if tag:
        a.tags = [tag]
    return a


def spawn_mesh(eas, mesh_name, label, folder, loc, yaw=0.0, pitch=0.0, roll=0.0, scale=(1.0, 1.0, 1.0), tag=None, movable=False):
    sm = load_mesh(mesh_name)
    if not sm:
        print("MISSING_MESH", mesh_name)
        return None
    rot = unreal.Rotator()
    rot.roll = roll
    rot.pitch = pitch
    rot.yaw = yaw
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), rot)
    a.set_actor_label(label)
    a.set_folder_path(folder)
    smc = a.static_mesh_component
    smc.set_static_mesh(sm)
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    if scale != (1.0, 1.0, 1.0):
        smc.set_world_scale3d(unreal.Vector(*scale))
    if movable:
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
    if tag:
        a.tags = [tag]
    return a


def spawn_wall_x(eas, cube, mat, name, folder, x0, x1, y, t, h, door_cx, door_w=108.0, door_h=225.0):
    ht = t * 0.5
    if door_cx is None:
        spawn_box(eas, cube, mat, name, folder, x0, y - ht, 0, x1, y + ht, h)
        return
    dl, dr = door_cx - door_w * 0.5, door_cx + door_w * 0.5
    if dl > x0:
        spawn_box(eas, cube, mat, f"{name}_L", folder, x0, y - ht, 0, dl, y + ht, h)
    if dr < x1:
        spawn_box(eas, cube, mat, f"{name}_R", folder, dr, y - ht, 0, x1, y + ht, h)
    if door_h < h:
        spawn_box(eas, cube, mat, f"{name}_Top", folder, dl, y - ht, door_h, dr, y + ht, h)


def spawn_wall_y(eas, cube, mat, name, folder, x, y0, y1, t, h, door_cy, door_w=108.0, door_h=225.0):
    ht = t * 0.5
    if door_cy is None:
        spawn_box(eas, cube, mat, name, folder, x - ht, y0, 0, x + ht, y1, h)
        return
    dl, dr = door_cy - door_w * 0.5, door_cy + door_w * 0.5
    if dl > y0:
        spawn_box(eas, cube, mat, f"{name}_S", folder, x - ht, y0, 0, x + ht, dl, h)
    if dr < y1:
        spawn_box(eas, cube, mat, f"{name}_N", folder, x - ht, dr, 0, x + ht, y1, h)
    if door_h < h:
        spawn_box(eas, cube, mat, f"{name}_Top", folder, x - ht, dl, door_h, x + ht, dr, h)


def spawn_light(eas, label, folder, x, y, z, intensity, rgb, radius, tag=None):
    a = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    plc = a.point_light_component
    plc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    plc.set_editor_property("intensity", intensity)
    plc.set_editor_property("attenuation_radius", radius)
    plc.set_editor_property("source_radius", 8.0)
    plc.set_editor_property("light_color", unreal.Color(int(rgb[0]*255), int(rgb[1]*255), int(rgb[2]*255), 255))
    plc.set_editor_property("cast_shadows", True)
    plc.set_mobility(unreal.ComponentMobility.MOVABLE)
    if tag:
        a.tags = [tag]
    return a


def spawn_cam(eas, label, folder, loc, yaw, pitch=0.0, fov=75.0, tag=None):
    rot = unreal.Rotator()
    rot.roll, rot.pitch, rot.yaw = 0.0, pitch, yaw
    c = eas.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(*loc), rot)
    c.set_actor_label(label)
    c.set_folder_path(folder)
    c.camera_component.set_editor_property("field_of_view", fov)
    if tag:
        c.tags = [tag]
    return c


def build():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

    les.load_level(APT_MAP)

    to_del = []
    for a in eas.get_all_level_actors():
        cn = a.get_class().get_name()
        if cn in ("WorldSettings", "Brush", "DefaultPhysicsVolume", "WorldDataLayers", "WorldPartitionMiniMap"):
            continue
        to_del.append(a)
    if to_del:
        eas.destroy_actors(to_del)

    cube = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
    mat_wall = load_mat("M_PlasterWall")
    mat_ceil = load_mat("M_CeilingStained")
    mat_floor = load_mat("M_ParquetHerringbone")
    mat_tile_wall = load_mat("M_CeramicTile")
    mat_tile_floor = load_mat("M_CeramicFloor")
    mat_conc = load_mat("M_Concrete")
    mat_asph = load_mat("M_Asphalt")
    mat_night = load_mat("M_NightBuilding")

    H = 300.0
    T = 18.0
    DW = 108.0
    DH = 225.0

    # --- 1. World-Scale Floors & Ceilings ---
    rooms = [
        ("Entry",    0,    180,    0,  315, mat_floor),
        ("Corridor", 180, 1320,  160,  315, mat_floor),
        ("Kitchen",  195,  575, -220,  160, mat_tile_floor),
        ("Salon",    195,  815,  315,  795, mat_floor),
        ("Bedroom",  595, 1045, -240,  160, mat_floor),
        ("Bathroom", 835, 1135,  315,  635, mat_tile_floor),
    ]
    for name, x0, x1, y0, y1, fmat in rooms:
        spawn_box(eas, cube, fmat,     f"Floor_{name}", "Structure/Floors",   x0 - T, y0 - T, -12, x1 + T, y1 + T, 0)
        spawn_box(eas, cube, mat_ceil, f"Ceil_{name}",  "Structure/Ceilings", x0 - T, y0 - T, H,   x1 + T, y1 + T, H + 12)

    # --- 2. Apartment Walls ---
    spawn_wall_y(eas, cube, mat_wall, "Wall_Entry_West",     "Structure/Walls", 0,    0, 315, T, H, None)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Entry_South",    "Structure/Walls", 0,  180,   0, T, H, 90.0, DW, DH)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Entry_North",    "Structure/Walls", 0,  195, 315, T, H, None)
    spawn_wall_y(eas, cube, mat_wall, "Wall_Entry_East_Low", "Structure/Walls", 180,  0, 160, T, H, None)

    spawn_wall_x(eas, cube, mat_wall, "Wall_Corr_S_Kitchen", "Structure/Walls", 180, 585, 160, T, H, 385.0, DW, DH)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Corr_S_Bedroom", "Structure/Walls", 585, 1055, 160, T, H, 820.0, DW, DH)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Corr_S_End",     "Structure/Walls", 1055, 1320, 160, T, H, None)

    spawn_wall_x(eas, cube, mat_wall, "Wall_Corr_N_Salon",    "Structure/Walls", 180, 825, 315, T, H, 430.0, DW, DH)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Corr_N_Bathroom", "Structure/Walls", 825, 1145, 315, T, H, 985.0, DW, DH)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Corr_N_End",      "Structure/Walls", 1145, 1320, 315, T, H, None)

    spawn_wall_y(eas, cube, mat_wall, "Wall_Corr_EastEnd",  "Structure/Walls", 1320, 160, 315, T, H, 237.5, DW, DH)
    spawn_box(eas, cube, mat_wall,    "Wall_LoopEnd_Cover", "Interactive", 1309, 178, 0, 1331, 297, DH + 5, tag="LoopWallCover", movable=True)

    spawn_wall_y(eas, cube, mat_wall, "Wall_Kitchen_West",   "Structure/Walls", 195, -220, 160, T, H, None)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Kitchen_South",  "Structure/Walls", 195,  585, -220, T, H, None)
    spawn_wall_y(eas, cube, mat_wall, "Wall_Kitchen_East",   "Structure/Walls", 585, -220, 160, T, H, None)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Bedroom_South",  "Structure/Walls", 585, 1055, -240, T, H, None)
    spawn_wall_y(eas, cube, mat_wall, "Wall_Bedroom_East",   "Structure/Walls", 1055, -240, 160, T, H, None)
    spawn_wall_y(eas, cube, mat_wall, "Wall_Salon_West",     "Structure/Walls", 195, 315, 795, T, H, None)
    spawn_wall_x(eas, cube, mat_wall, "Wall_Salon_North",    "Structure/Walls", 195, 825, 795, T, H, None)
    spawn_wall_y(eas, cube, mat_wall, "Wall_Salon_East",     "Structure/Walls", 825, 315, 795, T, H, None)
    spawn_wall_x(eas, cube, mat_tile_wall, "Wall_Bath_North","Structure/Walls", 825, 1145, 635, T, H, None)
    spawn_wall_y(eas, cube, mat_tile_wall, "Wall_Bath_East", "Structure/Walls", 1145, 315, 635, T, H, None)

    # --- 3. Door Frames (open per-poly collision) & Hinged Doors ---
    door_defs = [
        ("Door_Front",    (38,   0,   0),   0.0,   (90,   0,   0),   0.0),
        ("Door_Kitchen",  (333,  160, 0),   0.0,   (385,  160, 0),   0.0),
        ("Door_Salon",    (378,  315, 0),   0.0,   (430,  315, 0),   0.0),
        ("Door_Bedroom",  (768,  160, 0),   0.0,   (820,  160, 0),   0.0),
        ("Door_Bathroom", (933,  315, 0),   0.0,   (985,  315, 0),   0.0),
        ("Door_LoopEnd",  (1320, 186, 0),   90.0,  (1320, 238, 0),   90.0),
    ]
    for tag, dloc, dyaw, floc, fyaw in door_defs:
        spawn_mesh(eas, "SM_DoorFrame", f"Frame_{tag}", "Architecture/Doors", floc, yaw=fyaw)
        spawn_mesh(eas, "SM_DoorPanel", tag, "Interactive/Doors", dloc, yaw=dyaw, tag=tag, movable=True)

    # --- 4. Architectural Realism: Baseboards, Light Switches, Paintings, Windows ---
    spawn_mesh(eas, "SM_Baseboard", "Base_Entry_W",  "Architecture/Trim", (10,  160, 0), yaw=90.0,  scale=(2.9, 1.0, 1.0))
    spawn_mesh(eas, "SM_Baseboard", "Base_Corr_N1",  "Architecture/Trim", (280, 305, 0), yaw=180.0, scale=(1.8, 1.0, 1.0))
    spawn_mesh(eas, "SM_Baseboard", "Base_Corr_N2",  "Architecture/Trim", (680, 305, 0), yaw=180.0, scale=(3.6, 1.0, 1.0))
    spawn_mesh(eas, "SM_Baseboard", "Base_Corr_S1",  "Architecture/Trim", (600, 170, 0), yaw=0.0,   scale=(2.8, 1.0, 1.0))
    spawn_mesh(eas, "SM_Baseboard", "Base_Corr_S2",  "Architecture/Trim", (1180,170, 0), yaw=0.0,   scale=(2.4, 1.0, 1.0))

    for idx, (lx, ly, lyaw) in enumerate([
        (168, 220, -90.0), (315, 170, 0.0), (495, 305, 180.0), (750, 170, 0.0), (915, 305, 180.0)
    ]):
        spawn_mesh(eas, "SM_WallSwitch", f"Switch_{idx+1}", "Architecture/Trim", (lx, ly, 122), yaw=lyaw)

    spawn_mesh(eas, "SM_Painting", "Decor_Painting1", "Props/Corridor", (580, 304, 165), yaw=180.0)
    spawn_mesh(eas, "SM_Painting", "Decor_Painting2", "Props/Corridor", (1140, 170, 165), yaw=0.0)

    # Night Windows & Curtains
    spawn_mesh(eas, "SM_CurtainWindow", "Window_Salon",   "Architecture/Windows", (505, 785, 165), yaw=180.0)
    spawn_mesh(eas, "SM_CurtainWindow", "Window_Bedroom", "Architecture/Windows", (820, -230, 165), yaw=0.0)

    # --- 5. Entry & Corridor Props ---
    spawn_mesh(eas, "SM_CoatRack",  "Interact_CoatRack", "Interactive", (10,  175, 0),   yaw=-90.0, tag="CoatRack")
    spawn_mesh(eas, "SM_ShoeRack",  "Prop_ShoeRack",     "Props/Entry", (95,  290, 0),   yaw=180.0)
    spawn_mesh(eas, "SM_Nazar",     "Prop_Nazar",        "Props/Entry", (95,  304, 175), yaw=180.0)
    spawn_mesh(eas, "SM_Intercom",  "Interact_Intercom", "Interactive", (170, 90,  148), yaw=-90.0, tag="Intercom")

    spawn_mesh(eas, "SM_WallClock", "Prop_WallClock",    "Props/Corridor", (685, 304, 210), yaw=180.0)
    spawn_mesh(eas, "SM_Radiator",  "Prop_Radiator",     "Props/Corridor", (630, 172, 12),  yaw=0.0)

    # --- 6. Kitchen: Lived-in Turkish Kitchen + 3 Drop Items (Pan, Plate, Cup) ---
    spawn_mesh(eas, "SM_KitchenCounter", "Prop_KitchenCounter", "Props/Kitchen", (385, -178, 0),   yaw=0.0)
    spawn_mesh(eas, "SM_UpperCabinet",   "Prop_UpperCabinet",   "Props/Kitchen", (385, -206, 152), yaw=0.0)
    spawn_mesh(eas, "SM_Fridge",         "Prop_Fridge",         "Props/Kitchen", (535, -172, 0),   yaw=0.0)
    spawn_mesh(eas, "SM_DiningTable",    "Prop_KitchenTable",   "Props/Kitchen", (360, -10,  0),   yaw=0.0)
    spawn_mesh(eas, "SM_Kombi",          "Prop_Kombi",          "Props/Kitchen", (215, -180, 148), yaw=90.0)

    # 3 Kitchen items that fall when leaving bedroom at 01:00!
    spawn_mesh(eas, "SM_Pan",   "KitchenItem_Pan",   "Interactive", (415, -165, 93), yaw=20.0, tag="KitchenItem", movable=True)
    spawn_mesh(eas, "SM_Plate", "KitchenItem_Plate", "Interactive", (460, -165, 93), yaw=0.0,  tag="KitchenItem", movable=True)
    spawn_mesh(eas, "SM_Cup",   "KitchenItem_Cup",   "Interactive", (380, -165, 93), yaw=0.0,  tag="KitchenItem", movable=True)
    spawn_box(eas, cube, mat_tile_floor, "Interact_CounterSpot", "Interactive", 320, -185, 92, 360, -145, 95, tag="CounterSpot")

    # --- 7. Salon (Living Room) ---
    spawn_mesh(eas, "SM_Sofa",        "Prop_Sofa",        "Props/Salon", (460, 720, 0), yaw=0.0)
    spawn_mesh(eas, "SM_CoffeeTable", "Prop_CoffeeTable", "Props/Salon", (460, 560, 0), yaw=0.0)
    spawn_mesh(eas, "SM_KilimRug",    "Prop_KilimRug",    "Props/Salon", (460, 560, 1), yaw=0.0)
    spawn_mesh(eas, "SM_TVUnit",      "Prop_TVUnit",      "Props/Salon", (795, 560, 0), yaw=-90.0)
    spawn_mesh(eas, "SM_Bookshelf",   "Prop_Bookshelf",   "Props/Salon", (222, 560, 0), yaw=90.0)
    spawn_mesh(eas, "SM_Newspaper",   "Prop_Newspaper",   "Props/Salon", (445, 555, 45), yaw=14.0)
    spawn_mesh(eas, "SM_Chandelier",  "Fixture_Salon",    "Architecture/Lights", (505, 555, 298))

    # --- 8. Bedroom ---
    spawn_mesh(eas, "SM_Bed",        "Interact_Bed",    "Interactive",   (860, -125, 0), yaw=0.0, tag="Bed")
    spawn_mesh(eas, "SM_Nightstand", "Prop_Nightstand", "Props/Bedroom", (970, -205, 0), yaw=0.0)
    spawn_mesh(eas, "SM_Wardrobe",   "Prop_Wardrobe",   "Props/Bedroom", (670, -205, 0), yaw=0.0)

    # --- 9. Bathroom & Severed Head Silhouette Scare ---
    spawn_mesh(eas, "SM_BathroomSink", "Prop_BathSink",   "Props/Bathroom", (985, 598, 0),   yaw=0.0)
    spawn_mesh(eas, "SM_Toilet",       "Prop_Toilet",     "Props/Bathroom", (1095, 540, 0),  yaw=-90.0)
    spawn_mesh(eas, "SM_MirrorFrame",  "Interact_Mirror", "Interactive",    (985, 623, 152), yaw=180.0, tag="Mirror")

    # Severed Head peeking at bathroom mirror/doorway corner + eerie rim light behind it!
    spawn_mesh(eas, "SM_SeveredHead", "Scare_SeveredHead", "Interactive", (935, 520, 158), yaw=165.0, tag="SeveredHead", movable=True)
    spawn_light(eas, "Light_ScareRim", "Lights", 935, 565, 175, 0.0, (0.55, 0.72, 1.0), 220.0, tag="ScareRimLight")

    # --- 10. Scatter Props sitting ON REAL FURNITURE (never floating!) ---
    scatter = [
        ("SM_Cup",   "Scatter_Cup1",   (435, 550, 44.5), "ScatterProp"),  # On coffee table
        ("SM_Book",  "Scatter_Book1",  (485, 565, 44.5), "ScatterProp"),  # On coffee table
        ("SM_Book",  "Loop_Book1",     (222, 550, 110.0), "LoopScatter"), # On Bookshelf shelf!
        ("SM_Cup",   "Loop_Cup1",      (360, -10,  77.5), "LoopScatter"), # On Kitchen dining table!
        ("SM_Book",  "Loop_Book2",     (970, -205, 54.5), "LoopScatter"), # On Bedroom nightstand!
        ("SM_Plate", "Loop_Plate1",    (395, -5,   77.5), "LoopScatter"), # On Kitchen dining table!
    ]
    for mname, lbl, loc, tg in scatter:
        spawn_mesh(eas, mname, lbl, "Interactive/Scatter", loc, tag=tg, movable=True)

    # --- 11. Stairwell Outside Door_Front ---
    spawn_box(eas, cube, mat_conc, "Stair_Landing_Floor", "Stairwell", -120, -280, -12, 240, 0, 0)
    spawn_box(eas, cube, mat_ceil, "Stair_Ceiling",       "Stairwell", -120, -280, 380, 240, 0, 392)
    spawn_box(eas, cube, mat_wall, "Stair_Wall_W",        "Stairwell", -130, -280, 0, -112, 0, 380)
    spawn_box(eas, cube, mat_wall, "Stair_Wall_E",        "Stairwell",  222, -280, 0,  240, 0, 380)
    spawn_box(eas, cube, mat_wall, "Stair_Wall_S",        "Stairwell", -120, -295, 0,  240, -277, 380)
    spawn_mesh(eas, "SM_StairFlight", "Stair_Flight",     "Stairwell", (-20, -210, 0), yaw=0.0)
    spawn_box(eas, cube, mat_conc, "Stair_UpperLanding",  "Stairwell", 170, -280, 132, 340, -120, 144)
    spawn_mesh(eas, "SM_DoorFrame",   "Stair_Door8Frame", "Stairwell", (222, -200, 144), yaw=90.0)
    spawn_mesh(eas, "SM_DoorPanel",   "Stair_Door8",      "Stairwell", (222, -252, 144), yaw=90.0)
    spawn_mesh(eas, "SM_DoorPlate8",  "Stair_Plate8",     "Stairwell", (218, -200, 315), yaw=-90.0)
    spawn_mesh(eas, "SM_PoliceTape",  "Stair_Tape1",      "Stairwell", (215, -200, 245), yaw=-90.0, roll=16.0)
    spawn_mesh(eas, "SM_PoliceTape",  "Stair_Tape2",      "Stairwell", (215, -200, 245), yaw=-90.0, roll=-14.0)
    spawn_light(eas, "Light_Stairwell", "Stairwell", 90, -160, 355, 16.0, (1.0, 0.72, 0.42), 550.0, tag="ExteriorLight")

    # --- 12. Exterior Night Street (Atmospheric Scattering & Aerial Perspective) ---
    EXT_X = 2500.0
    spawn_box(eas, cube, mat_asph, "Ext_Road", "Exterior", EXT_X - 1800, -1200, -12, EXT_X + 1800, 1200, 0)
    spawn_mesh(eas, "SM_ExteriorBuilding", "Ext_Apartment", "Exterior", (EXT_X, 500, 0), yaw=180.0)
    spawn_mesh(eas, "SM_PoliceCar",        "Ext_PoliceCar", "Exterior", (EXT_X + 280, -180, 0), yaw=155.0)
    spawn_box(eas, cube, mat_night, "Ext_FarBuilding1", "Exterior", EXT_X - 2400, 1800, 0, EXT_X - 1200, 2600, 1400)
    spawn_box(eas, cube, mat_night, "Ext_FarBuilding2", "Exterior", EXT_X + 1400, 2200, 0, EXT_X + 2800, 3000, 1600)

    spawn_light(eas, "Ext_PoliceRed",  "Exterior", EXT_X + 250, -210, 165, 95.0, (1.0, 0.06, 0.06), 1100.0, tag="ExteriorLight")
    spawn_light(eas, "Ext_PoliceBlue", "Exterior", EXT_X + 310, -150, 165, 95.0, (0.10, 0.30, 1.0), 1100.0, tag="ExteriorLight")
    spawn_light(eas, "Ext_LobbyGlow",  "Exterior", EXT_X,        360, 220, 45.0, (1.0, 0.80, 0.50), 800.0,  tag="ExteriorLight")

    # Night DirectionalLight (faint cold moonlight) + SkyAtmosphere + ExponentialHeightFog
    moon_rot = unreal.Rotator()
    moon_rot.roll, moon_rot.pitch, moon_rot.yaw = 0.0, -35.0, 120.0
    moon = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(EXT_X, 0, 1000), moon_rot)
    moon.set_actor_label("Atm_Moonlight")
    moon.set_folder_path("Atmosphere")
    moon.light_component.set_editor_property("intensity", 0.06)
    moon.light_component.set_editor_property("light_color", unreal.Color(110, 135, 195, 255))

    sky = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(EXT_X, 0, 0))
    sky.set_actor_label("Atm_SkyAtmosphere")
    sky.set_folder_path("Atmosphere")

    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(EXT_X, 0, 150))
    fog.set_actor_label("Atm_HeightFog")
    fog.set_folder_path("Atmosphere")
    fog.component.set_editor_property("fog_density", 0.03)
    fog.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.025, 0.035, 0.07, 1.0))

    rt = unreal.EditorAssetLibrary.load_asset(f"{PKG_TEX}/RT_Intercom")
    cap_rot = unreal.Rotator()
    cap_rot.roll, cap_rot.pitch, cap_rot.yaw = 0.0, 4.0, 72.0
    cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(EXT_X - 180, -480, 180), cap_rot)
    cap.set_actor_label("Capture_ExteriorIntercom")
    cap.set_folder_path("Exterior")
    if rt:
        cap.capture_component2d.set_editor_property("texture_target", rt)

    # --- 13. Cameras ---
    spawn_cam(eas, "Cam_Peephole", "Cameras", (90, -18, 156),  yaw=-90.0, pitch=-8.0, fov=105.0, tag="Cam_Peephole")
    spawn_cam(eas, "Cam_Intercom", "Cameras", (EXT_X - 180, -480, 180), yaw=72.0, pitch=4.0, fov=70.0, tag="Cam_Intercom")
    spawn_cam(eas, "Cam_CinExt",   "Cameras", (EXT_X - 420, -680, 210), yaw=62.0, pitch=6.0, fov=65.0, tag="Cam_CinExt")
    spawn_cam(eas, "Cam_CinStair", "Cameras", (30, -195, 195), yaw=-5.0, pitch=10.0, fov=68.0, tag="Cam_CinStair")

    # --- 14. Dim Moody Night Lighting (dark horror pools & shadows!) ---
    warm = (1.0, 0.68, 0.36)
    dim_cool = (0.65, 0.78, 0.95)
    lights = [
        ("Light_Corridor_L1", 380,  237, 298, 9.0,  warm, 380.0),
        ("Light_Corridor_L2", 740,  237, 298, 7.5,  warm, 360.0),
        ("Light_Corridor_L3", 1120, 237, 298, 6.5,  warm, 340.0),
        ("Light_Entry",       90,   160, 298, 8.5,  warm, 330.0),
        ("Light_Kitchen",     385,  -40, 298, 11.0, warm, 420.0),
        ("Light_Bedroom",     820,  -40, 298, 6.0,  warm, 380.0),
        ("Light_Bathroom",    985,  475, 298, 4.5,  dim_cool, 320.0),
    ]
    for lname, lx, ly, lz, lint, lcol, lrad in lights:
        spawn_mesh(eas, "SM_CeilingLamp", f"Fixture_{lname}", "Architecture/Lights", (lx, ly, lz))
        spawn_light(eas, lname, "Lights", lx, ly, lz - 24, lint, lcol, lrad)

    # Salon Chandelier light
    spawn_light(eas, "Light_Salon_Avize", "Lights", 505, 555, 255, 16.0, warm, 580.0)

    # Spline-animated drifting shadow/presence light
    spawn_light(eas, "Spline_DriftingPresenceLight", "Lights", 380, 237, 240, 2.5, (0.5, 0.65, 0.95), 220.0, tag="SplineFollower")

    # --- 15. Niagara Dust Motes ---
    ns_dust = unreal.EditorAssetLibrary.load_asset("/Game/Variant_Horror/Blueprints/Light/Assets/NS_DustMote")
    if ns_dust:
        for idx, loc in enumerate(((450, 237, 160), (505, 555, 160), (90, -140, 180))):
            na = eas.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(*loc))
            na.set_actor_label(f"FX_DustMotes_{idx+1}")
            na.set_folder_path("FX")
            na.niagara_component.set_asset(ns_dust)

    # --- 16. Dark Horror PostProcessVolume (locked low exposure + vignette + AO) ---
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(600, 237, 150))
    ppv.set_actor_label("PPV_Apartment_Exposure")
    ppv.set_folder_path("Lights")
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    st.set_editor_property("override_auto_exposure_method", True)
    st.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
    st.set_editor_property("override_auto_exposure_min_brightness", True)
    st.set_editor_property("auto_exposure_min_brightness", 0.22)
    st.set_editor_property("override_auto_exposure_max_brightness", True)
    st.set_editor_property("auto_exposure_max_brightness", 1.35)
    st.set_editor_property("override_auto_exposure_bias", True)
    st.set_editor_property("auto_exposure_bias", -0.35)
    st.set_editor_property("override_vignette_intensity", True)
    st.set_editor_property("vignette_intensity", 0.58)
    st.set_editor_property("override_ambient_occlusion_intensity", True)
    st.set_editor_property("ambient_occlusion_intensity", 0.85)
    st.set_editor_property("override_ambient_occlusion_radius", True)
    st.set_editor_property("ambient_occlusion_radius", 110.0)
    ppv.set_editor_property("settings", st)

    # --- 17. PlayerStart & ApartmentManager ---
    ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(90, 95, 102))
    ps.set_actor_label("PlayerStart_Entry")
    ps_rot = unreal.Rotator()
    ps_rot.roll, ps_rot.pitch, ps_rot.yaw = 0.0, 0.0, 90.0
    ps.set_actor_rotation(ps_rot, False)

    mgr_cls = unreal.load_class(None, "/Script/Presence.PresenceApartmentManager")
    if mgr_cls:
        m = eas.spawn_actor_from_class(mgr_cls, unreal.Vector(0, 0, 0))
        m.set_actor_label("PresenceApartmentManager")
        m.set_folder_path("Gameplay")

    world = ues.get_editor_world()
    if world:
        ws = world.get_world_settings()
        gm_cls = unreal.load_class(None, "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode.BP_FirstPersonGameMode_C")
        if gm_cls:
            ws.set_editor_property("default_game_mode", gm_cls)

    les.save_current_level()

    cam_rot = unreal.Rotator()
    cam_rot.roll, cam_rot.pitch, cam_rot.yaw = 0.0, -4.0, 4.0
    ues.set_level_viewport_camera_info(unreal.Vector(135, 237, 162), cam_rot)
    print("DARK_REALISTIC_APARTMENT_SAVED")


if __name__ == "__main__":
    build()
