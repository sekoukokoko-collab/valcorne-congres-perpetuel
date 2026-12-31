import bpy
import math
import os
import sys
from mathutils import Vector

TOOLS_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/tools"
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import importlib
import build_city_kit_3d as kit
importlib.reload(kit)

CITY_BLEND_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/blender/ville_valcorne_3d.blend"
CITY_GLB_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/ville_valcorne.glb"
PREVIEW_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/previews"


def place_module(root, loc=(0, 0, 0), rot_deg=0.0):
    root.location = loc
    root.rotation_euler = (0.0, 0.0, math.radians(rot_deg))
    return root


def add_filler_apartment(name, col, loc, w, d, h, wall_mat, roof_mat, pal, water_tower=False, rot_deg=0.0):
    """Immeuble résidentiel de remplissage pour donner la densité d'une métropole."""
    root = kit.make_empty(name, col, loc)
    root.rotation_euler = (0, 0, math.radians(rot_deg))
    kit.add_box(f"{name}_Body", col, root, (0, 0, h / 2), (w, d, h), wall_mat, bevel=0.02)
    kit.add_box(f"{name}_Cornice", col, root, (0, 0, h + 0.18), (w + 0.45, d + 0.45, 0.36), pal["stone_dark"], bevel=0.02)
    kit.add_box(f"{name}_Roof", col, root, (0, 0, h + 0.42), (w - 0.6, d - 0.6, 0.25), roof_mat, bevel=0.01)
    kit.add_box(f"{name}_HVAC", col, root, (-w * 0.22, d * 0.18, h + 0.95), (1.8, 1.5, 0.9), pal["stone_dark"], bevel=0.015)
    floors = max(2, int((h - 2.6) // 2.5))
    kit.add_window_grid(name, col, root, w - 1.0, floors, -d / 2 - 0.02, 3.2, 2.45, pal["window"], side='S')
    kit.add_window_grid(name, col, root, w - 1.0, floors, d / 2 + 0.02, 3.2, 2.45, pal["window"], side='N')
    kit.add_window_grid(name, col, root, d - 1.0, floors, w / 2 + 0.02, 3.2, 2.45, pal["window"], side='E')
    kit.add_window_grid(name, col, root, d - 1.0, floors, -w / 2 - 0.02, 3.2, 2.45, pal["window"], side='W')
    # Porte décorative sombre (non entrable : pas de lumière chaude ni paillasson)
    kit.add_box(f"{name}_ClosedDoor", col, root, (0, -d / 2 - 0.04, 1.1), (1.2, 0.10, 2.2), pal["metal"], bevel=0.01)
    if water_tower:
        kit.add_water_tower(name, col, root, w * 0.24, -d * 0.18, h + 0.55, pal)
    return root


def add_street_tree(name, col, loc, pal):
    root = kit.make_empty(name, col, loc)
    kit.add_cyl(f"{name}_Trunk", col, root, (0, 0, 1.05), 0.22, 0.16, 2.1, pal["wood"], segs=7)
    kit.add_ico(f"{name}_Crown", col, root, (0, 0, 2.85), 1.30, pal["foliage"], subdiv=2, scale=(1.0, 1.0, 1.08))
    return root


def add_street_lamp(name, col, loc, rot_deg, pal):
    root = kit.make_empty(name, col, loc)
    root.rotation_euler = (0, 0, math.radians(rot_deg))
    kit.add_cyl(f"{name}_Pole", col, root, (0, 0, 2.2), 0.08, 0.055, 4.4, pal["metal"], segs=8)
    kit.add_box(f"{name}_Arm", col, root, (0.45, 0, 4.35), (0.95, 0.12, 0.12), pal["metal"], bevel=0.01)
    kit.add_box(f"{name}_Glow", col, root, (0.85, 0, 4.24), (0.34, 0.20, 0.12), pal["window_warm"], bevel=0.01)
    return root


def add_car(name, col, loc, rot_deg, body_mat, pal):
    root = kit.make_empty(name, col, loc)
    root.rotation_euler = (0, 0, math.radians(rot_deg))
    kit.add_box(f"{name}_Body", col, root, (0, 0, 0.58), (3.8, 1.65, 0.72), body_mat, bevel=0.06)
    kit.add_box(f"{name}_Cabin", col, root, (-0.15, 0, 1.15), (2.0, 1.45, 0.58), pal["window"], bevel=0.05)
    kit.add_box(f"{name}_Roof", col, root, (-0.15, 0, 1.44), (1.85, 1.42, 0.08), body_mat, bevel=0.02)
    for wx in (-1.15, 1.15):
        for wy in (-0.82, 0.82):
            kit.add_cyl(f"{name}_Wh_{wx}_{wy}", col, root, (wx, wy, 0.30), 0.30, 0.30, 0.22, pal["metal"], segs=10, rot=(math.radians(90), 0, 0))
    return root


def add_bus(name, col, loc, rot_deg, pal):
    root = kit.make_empty(name, col, loc)
    root.rotation_euler = (0, 0, math.radians(rot_deg))
    kit.add_box(f"{name}_Body", col, root, (0, 0, 1.42), (7.6, 2.25, 2.35), pal["cream"], bevel=0.08)
    kit.add_box(f"{name}_Stripe", col, root, (0, 0, 1.05), (7.65, 2.28, 0.42), pal["metro_green"], bevel=0.01)
    kit.add_box(f"{name}_Win", col, root, (0.2, 0, 1.85), (6.9, 2.29, 0.78), pal["window"], bevel=0.02)
    for wx in (-2.4, 2.4):
        for wy in (-1.08, 1.08):
            kit.add_cyl(f"{name}_Wh_{wx}_{wy}", col, root, (wx, wy, 0.42), 0.42, 0.42, 0.26, pal["metal"], segs=10, rot=(math.radians(90), 0, 0))
    return root


def add_kiosk_street(name, col, loc, rot_deg, pal):
    root = kit.make_empty(name, col, loc)
    root.rotation_euler = (0, 0, math.radians(rot_deg))
    kit.add_box(f"{name}_Base", col, root, (0, 0, 1.05), (3.0, 1.65, 2.10), pal["metro_green"], bevel=0.025)
    kit.add_box(f"{name}_Win", col, root, (0, -0.80, 1.48), (2.35, 0.14, 0.92), pal["metal"], bevel=0.015)
    kit.add_box(f"{name}_Counter", col, root, (0, -0.96, 0.96), (2.60, 0.40, 0.10), pal["cream"], bevel=0.015)
    kit.add_box(f"{name}_Roof", col, root, (0, 0, 2.26), (3.32, 1.98, 0.32), pal["metro_green"], bevel=0.03)
    for idx in range(7):
        ax = -1.14 + idx * 0.38
        m = pal["awning_red"] if idx % 2 == 0 else pal["cream"]
        kit.add_box(f"{name}_Awn_{idx}", col, root, (ax, -1.10, 2.02), (0.37, 0.62, 0.09), m, bevel=0.01, rot=(0.35, 0, 0))
    return root


def build_valcorne_city():
    kit.clear_scene_safely()
    pal = kit.make_palette()

    col_ground = kit.get_col("01_City_Roads_And_Plazas")
    col_heroes = kit.get_col("02_City_Key_Locations")
    col_blocks = kit.get_col("03_City_Residential_Blocks")
    col_props = kit.get_col("04_City_Street_Life")

    # Socle urbain continu (104m x 88m)
    base_root = kit.make_empty("City_Base", col_ground)
    kit.add_box("City_GroundSlab", col_ground, base_root, (0, 0, -0.45), (104.0, 88.0, 0.70), pal["sidewalk"], bevel=0.05)

    # 1. RÉSEAU ROUTIER MODULAIRE (grille 8m)
    # Boulevard de la République (Est-Ouest à Y = 0)
    for gx in range(-48, 49, 8):
        if gx in (-8, 24):
            r = kit.build_road_intersection(pal)
        else:
            r = kit.build_road_straight(pal)
        place_module(r, (gx, 0.0, 0.0))

    # Avenue des Archives (Nord-Sud à X = -8) & Rue de l'Imprimerie (Nord-Sud à X = 24)
    for gy in range(-32, 33, 8):
        if gy == 0:
            continue
        r1 = kit.build_road_straight(pal)
        place_module(r1, (-8.0, gy, 0.0), rot_deg=90.0)
        r2 = kit.build_road_straight(pal)
        place_module(r2, (24.0, gy, 0.0), rot_deg=90.0)

    # Place de la République (parvis pavé central entre X=0..16, Y=8..16)
    for px in (0.0, 8.0, 16.0):
        for py in (8.0, 16.0):
            p = kit.build_plaza_tile(pal)
            place_module(p, (px, py, 0.0))

    # Ruelle de l'Imprimerie (passage étroit entre l'Imprimerie et l'immeuble voisin, X=32, Y=8..24)
    for ay in (8.0, 16.0):
        al = kit.build_alley_tile(pal)
        place_module(al, (32.0, ay, 0.0), rot_deg=90.0)

    # 2. LIEUX CLÉS D'ENQUÊTE
    # Archives Nationales (donne sur la Place de la République au Nord)
    place_module(kit.build_bldg_archives(pal), (8.0, 26.5, 0.0), rot_deg=0.0)

    # L'Imprimerie (brique rouge industrielle, juste à l'Est de sa Ruelle)
    place_module(kit.build_bldg_imprimerie(pal), (42.0, 14.0, 0.0), rot_deg=0.0)

    # L'Immeuble B de la Journaliste (Sud-Ouest, 3e étage éclairé chaud, face au Boulevard)
    place_module(kit.build_bldg_immeuble_journaliste(pal), (-20.0, -10.5, 0.0), rot_deg=180.0)

    # Le Cabinet du Vieux Médecin (Sud centre, face au Boulevard)
    place_module(kit.build_bldg_cabinet_medecin(pal), (3.0, -10.5, 0.0), rot_deg=180.0)

    # Le Commerce d'Angle / Café (carrefour Boulevard & Rue de l'Imprimerie)
    place_module(kit.build_bldg_commerce_angle(pal), (14.5, -10.5, 0.0), rot_deg=180.0)

    # L'Immeuble Anomalie (rue résidentielle calme au Sud-Est, porte entrouverte)
    place_module(kit.build_bldg_anomalie(pal), (35.5, -10.5, 0.0), rot_deg=180.0)

    # Bouche de Métro « Station République » sur la Place de la République
    place_module(kit.build_street_metro_entrance(pal), (4.0, 10.5, 0.16), rot_deg=0.0)

    # 3. IMMEUBLES RÉSIDENTIELS & OFFICIELS DE DENSITÉ MÉTROPOLITAINE
    fillers = [
        # Bloc Nord-Ouest (derrière Boulevard)
        ("Apt_NW_01", (-20.0, 10.5, 0), 10.0, 9.6, 14.5, pal["cream"], pal["roof_tar"], True, 0),
        ("Apt_NW_02", (-32.0, 10.5, 0), 10.4, 9.6, 12.2, pal["brick"], pal["roof_terra"], False, 0),
        ("Apt_NW_03", (-43.5, 10.5, 0), 10.0, 9.6, 15.8, pal["stone"], pal["roof_tar"], True, 0),
        ("Apt_NW_04", (-20.0, 23.0, 0), 10.2, 10.0, 16.2, pal["brick"], pal["roof_terra"], True, 0),
        ("Apt_NW_05", (-32.0, 23.0, 0), 10.4, 10.0, 13.5, pal["cream"], pal["roof_tar"], False, 0),
        ("Apt_NW_06", (-43.5, 23.0, 0), 10.0, 10.0, 17.5, pal["stone"], pal["roof_tar"], True, 0),
        # Bloc Nord-Est (derrière Imprimerie)
        ("Apt_NE_01", (36.5, 28.0, 0), 11.0, 9.5, 13.8, pal["cream"], pal["roof_tar"], True, 0),
        ("Apt_NE_02", (47.0, 28.0, 0), 9.6, 9.5, 15.2, pal["brick"], pal["roof_terra"], False, 0),
        # Bloc Sud-Ouest
        ("Apt_SW_01", (-32.0, -10.5, 0), 10.4, 9.6, 13.0, pal["stone"], pal["roof_tar"], False, 180),
        ("Apt_SW_02", (-43.5, -10.5, 0), 10.0, 9.6, 15.0, pal["brick"], pal["roof_terra"], True, 180),
        ("Apt_SW_03", (-20.0, -24.0, 0), 10.4, 10.0, 14.2, pal["cream"], pal["roof_tar"], True, 180),
        ("Apt_SW_04", (-32.0, -24.0, 0), 10.4, 10.0, 16.0, pal["brick"], pal["roof_terra"], False, 180),
        # Bloc Sud-Centre & Sud-Est
        ("Apt_SC_01", (4.0, -24.0, 0), 11.0, 10.0, 13.6, pal["stone"], pal["roof_tar"], False, 180),
        ("Apt_SC_02", (15.5, -24.0, 0), 9.6, 10.0, 15.4, pal["brick"], pal["roof_terra"], True, 180),
        ("Apt_SE_01", (46.5, -10.5, 0), 9.8, 9.6, 12.8, pal["cream"], pal["roof_tar"], False, 180),
        ("Apt_SE_02", (36.5, -24.0, 0), 10.4, 10.0, 14.8, pal["cream"], pal["roof_tar"], True, 180),
    ]
    for f in fillers:
        add_filler_apartment(f[0], col_blocks, f[1], f[2], f[3], f[4], f[5], f[6], pal, water_tower=f[7], rot_deg=f[8])

    # 4. VIE DE RUE : KIOSQUES, ARBRES, LAMPADAIRES, VÉHICULES
    # Kiosque à journaux sur la Place + Kiosque au débouché de la Ruelle de l'Imprimerie
    add_kiosk_street("Kiosk_PlaceRepublique", col_props, (13.5, 10.5, 0.16), 0.0, pal)
    add_kiosk_street("Kiosk_RuelleImprimerie", col_props, (30.0, 5.2, 0.16), 0.0, pal)

    # Arbres le long du Boulevard & sur la Place
    tree_coords = [
        (-36, 4.6), (-24, 4.6), (-14, 4.6), (0.5, 6.2), (17.5, 6.2), (17.5, 15.5),
        (-36, -4.6), (-14, -4.6), (9.0, -4.6), (31.5, -4.6), (42.0, -4.6),
    ]
    for idx, (tx, ty) in enumerate(tree_coords):
        add_street_tree(f"Tree_{idx}", col_props, (tx, ty, 0.16), pal)

    # Lampadaires
    lamp_coords = [
        (-40, 3.6, -90), (-28, 3.6, -90), (-16, 3.6, -90), (0, 3.6, -90), (16, 3.6, -90), (36, 3.6, -90),
        (-28, -3.6, 90), (-12, -3.6, 90), (8, -3.6, 90), (32, -3.6, 90),
    ]
    for idx, (lx, ly, lr) in enumerate(lamp_coords):
        add_street_lamp(f"Lamp_{idx}", col_props, (lx, ly, 0.16), lr, pal)

    # Véhicules (bus rétro + voitures années 80)
    add_bus("Bus_Republique_01", col_props, (-26.0, -1.6, 0.0), 0.0, pal)
    add_bus("Bus_Republique_02", col_props, (10.0, 1.6, 0.0), 180.0, pal)
    add_car("Car_01", col_props, (-16.0, 1.6, 0.0), 180.0, pal["yellow_line"], pal)
    add_car("Car_02", col_props, (34.0, -1.6, 0.0), 0.0, pal["train_blue"], pal)
    add_car("Car_03", col_props, (-6.4, -18.0, 0.0), 90.0, pal["awning_red"], pal)
    add_car("Car_04", col_props, (22.4, 14.0, 0.0), -90.0, pal["stone_dark"], pal)

    # Export GLB complet de la ville pour Godot 4
    bpy.ops.object.select_all(action='SELECT')
    os.makedirs(os.path.dirname(CITY_GLB_OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=CITY_GLB_OUT, export_format='GLB', use_selection=True, export_apply=True)

    # Rendus de vérification (Aérien + Niveau rue Place de la République)
    scene = bpy.context.scene
    available_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in available_engines else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'

    world = bpy.data.worlds.get("CityWorld") or bpy.data.worlds.new("CityWorld")
    scene.world = world
    world.use_nodes = True
    for n in world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value = (0.76, 0.82, 0.88, 1.0)
            n.inputs[1].default_value = 0.85

    k = bpy.data.lights.new("CitySunKey", type='SUN')
    k.energy = 2.8
    ko = bpy.data.objects.new("CitySunKey", k)
    ko.rotation_euler = (math.radians(45), math.radians(20), math.radians(-38))
    scene.collection.objects.link(ko)

    cam_data = bpy.data.cameras.new("CityCam")
    cam_data.lens = 35.0
    cam_obj = bpy.data.objects.new("CityCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    os.makedirs(PREVIEW_DIR, exist_ok=True)

    # Vue 1 : Aérienne 3/4 isométrique de la ville entière
    cam_obj.location = (58.0, -72.0, 56.0)
    cam_obj.rotation_euler = (Vector((4.0, 2.0, 4.0)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    aerial_path = os.path.join(PREVIEW_DIR, "ville_valcorne_aerial.png")
    scene.render.filepath = aerial_path
    bpy.ops.render.render(write_still=True)

    # Vue 2 : Niveau rue sur le Boulevard de la République (face à la Place, Archives, Métro & Kiosque)
    cam_obj.location = (-10.0, -2.2, 5.2)
    cam_obj.rotation_euler = (Vector((10.0, 18.0, 4.5)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    street_path = os.path.join(PREVIEW_DIR, "ville_valcorne_street.png")
    scene.render.filepath = street_path
    bpy.ops.render.render(write_still=True)

    os.makedirs(os.path.dirname(CITY_BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=CITY_BLEND_OUT)
    return {"blend": CITY_BLEND_OUT, "glb": CITY_GLB_OUT, "aerial": aerial_path, "street": street_path}


if __name__ == "__main__":
    build_valcorne_city()
