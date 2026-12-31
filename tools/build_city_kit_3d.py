import bpy
import bmesh
import math
import os
from mathutils import Vector

KIT_BLEND_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/blender/ville_kit_modulaire_3d.blend"
KIT_GLB_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/city_kit"
PREVIEW_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/previews"


def clear_scene_safely():
    """Vide la scène sans appeler read_factory_settings (préserve l'add-on MCP)."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def get_col(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def pbr(name, rgba, roughness=0.80, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_palette():
    """Palette cohérente avec quartier_du_pouvoir.blend."""
    return {
        "asphalt": pbr("City_Asphalt", (0.28, 0.29, 0.32, 1.0), 0.90),
        "sidewalk": pbr("City_Sidewalk", (0.76, 0.74, 0.70, 1.0), 0.85),
        "curb": pbr("City_Curb", (0.64, 0.62, 0.59, 1.0), 0.86),
        "stripe": pbr("City_Stripe", (0.92, 0.91, 0.88, 1.0), 0.82),
        "plaza": pbr("City_Plaza", (0.72, 0.70, 0.65, 1.0), 0.86),
        "cream": pbr("City_Cream", (0.87, 0.83, 0.74, 1.0), 0.84),
        "stone": pbr("City_Stone", (0.79, 0.77, 0.72, 1.0), 0.82),
        "stone_dark": pbr("City_StoneDark", (0.52, 0.51, 0.49, 1.0), 0.84),
        "brick": pbr("City_Brick", (0.72, 0.44, 0.36, 1.0), 0.86),
        "brick_dark": pbr("City_BrickDark", (0.54, 0.30, 0.24, 1.0), 0.86),
        "roof_terra": pbr("City_RoofTerra", (0.70, 0.42, 0.33, 1.0), 0.85),
        "roof_tar": pbr("City_RoofTar", (0.32, 0.34, 0.37, 1.0), 0.88),
        "window": pbr("City_Window", (0.38, 0.47, 0.54, 1.0), 0.22),
        "window_warm": pbr("City_WindowWarm", (0.96, 0.80, 0.44, 1.0), 0.25, emission=(0.98, 0.78, 0.38, 1.0), emission_strength=1.4),
        "metal": pbr("City_Metal", (0.24, 0.26, 0.29, 1.0), 0.48, 0.55),
        "metro_green": pbr("City_MetroGreen", (0.18, 0.42, 0.34, 1.0), 0.65),
        "awning_red": pbr("City_AwningRed", (0.74, 0.24, 0.22, 1.0), 0.78),
        "awning_green": pbr("City_AwningGreen", (0.24, 0.48, 0.36, 1.0), 0.78),
        "wood": pbr("City_Wood", (0.48, 0.33, 0.21, 1.0), 0.78),
        "gold": pbr("City_Gold", (0.86, 0.70, 0.25, 1.0), 0.35, 0.65),
        "foliage": pbr("City_Foliage", (0.42, 0.60, 0.32, 1.0), 0.84),
        "anomaly_grey": pbr("City_AnomalyGrey", (0.58, 0.59, 0.60, 1.0), 0.90),
        "tile_white": pbr("City_TileWhite", (0.88, 0.89, 0.86, 1.0), 0.40),
        "rail": pbr("City_Rail", (0.42, 0.44, 0.46, 1.0), 0.35, 0.80),
        "train_blue": pbr("City_TrainBlue", (0.24, 0.38, 0.54, 1.0), 0.42),
        "yellow_line": pbr("City_YellowLine", (0.90, 0.74, 0.18, 1.0), 0.75),
        "poster_red": pbr("City_PosterRed", (0.72, 0.26, 0.24, 1.0), 0.70),
    }


def make_empty(name, col, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.5
    e.location = loc
    link_only(e, col)
    return e


def add_box(name, col, parent, loc, size, mat, bevel=0.015, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts[:])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    obj.parent = parent
    link_only(obj, col)
    return obj


def add_cyl(name, col, parent, loc, r1, r2, depth, mat, segs=10, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    obj.parent = parent
    link_only(obj, col)
    return obj


def add_ico(name, col, parent, loc, radius, mat, subdiv=2, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    obj.parent = parent
    link_only(obj, col)
    return obj


def add_window_grid(prefix, col, parent, face_w, floors, y_pos, z_start, floor_h, mat_win, mat_warm=None, warm_coords=(), side='S'):
    """Ajoute une grille régulière de fenêtres (avec possibilité d'allumer 1 fenêtre précise)."""
    cols_n = max(2, int(face_w // 2.1))
    spacing = (face_w - 1.6) / max(1, cols_n - 1) if cols_n > 1 else 0.0
    x0 = -(face_w - 1.6) / 2.0
    for fl in range(floors):
        z = z_start + fl * floor_h
        for ci in range(cols_n):
            x = x0 + ci * spacing
            m = mat_warm if (mat_warm and (fl, ci) in warm_coords) else mat_win
            if side in ('S', 'N'):
                add_box(f"{prefix}_W_{side}_{fl}_{ci}", col, parent, (x, y_pos, z), (1.05, 0.08, 1.35), m, bevel=0.01)
            else:
                add_box(f"{prefix}_W_{side}_{fl}_{ci}", col, parent, (y_pos, x, z), (0.08, 1.05, 1.35), m, bevel=0.01)


def add_enterable_door_cue(prefix, col, parent, x, y, z, pal, plaque=True):
    """Repère visuel discret de porte entrable : paillasson, applique chaude, plaque dorée."""
    add_box(f"{prefix}_Door", col, parent, (x, y, z + 1.15), (1.35, 0.14, 2.30), pal["wood"], bevel=0.015)
    add_box(f"{prefix}_DoorGlass", col, parent, (x, y - 0.06, z + 1.65), (0.85, 0.05, 0.85), pal["window_warm"], bevel=0.008)
    add_box(f"{prefix}_Mat", col, parent, (x, y - 0.50, z + 0.03), (1.25, 0.65, 0.05), pal["brick_dark"], bevel=0.008)
    add_box(f"{prefix}_Lamp", col, parent, (x + 0.90, y - 0.12, z + 2.10), (0.18, 0.18, 0.28), pal["window_warm"], bevel=0.01)
    if plaque:
        add_box(f"{prefix}_Plaque", col, parent, (x - 0.92, y - 0.09, z + 1.55), (0.36, 0.04, 0.24), pal["gold"], bevel=0.006)


def add_water_tower(prefix, col, parent, x, y, z, pal):
    """Château d'eau de toit emblématique de Valcorne."""
    for lx in (-0.55, 0.55):
        for ly in (-0.55, 0.55):
            add_cyl(f"{prefix}_WTLeg_{lx}_{ly}", col, parent, (x + lx, y + ly, z + 0.75), 0.06, 0.06, 1.5, pal["metal"], segs=6)
    add_cyl(f"{prefix}_WTTank", col, parent, (x, y, z + 2.15), 0.88, 0.88, 1.45, pal["wood"], segs=10)
    add_cyl(f"{prefix}_WTCap", col, parent, (x, y, z + 3.20), 0.98, 0.05, 0.65, pal["window"], segs=10)


# ==============================================================================
# PARTIE 1 : 6 TUILES MODULAIRES DE RUES & PLACES (grille 8m x 8m)
# ==============================================================================
def build_road_straight(pal):
    col = get_col("Kit_Road_Straight_8m")
    root = make_empty("Road_Straight_8m", col)
    add_box("RS_Asphalt", col, root, (0, 0, -0.10), (8.0, 8.0, 0.20), pal["asphalt"], bevel=0.0)
    add_box("RS_WalkN", col, root, (0, 3.25, 0.08), (8.0, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    add_box("RS_WalkS", col, root, (0, -3.25, 0.08), (8.0, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    for dx in (-2.0, 2.0):
        add_box(f"RS_Dash_{dx}", col, root, (dx, 0, 0.01), (1.8, 0.16, 0.02), pal["stripe"], bevel=0.0)
    return root


def build_road_corner(pal):
    col = get_col("Kit_Road_Corner_8m")
    root = make_empty("Road_Corner_8m", col)
    add_box("RC_Asphalt", col, root, (0, 0, -0.10), (8.0, 8.0, 0.20), pal["asphalt"], bevel=0.0)
    add_box("RC_WalkN", col, root, (0, 3.25, 0.08), (8.0, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    add_box("RC_WalkW", col, root, (-3.25, -0.75, 0.08), (1.50, 6.50, 0.16), pal["sidewalk"], bevel=0.015)
    add_box("RC_CornerSE", col, root, (3.25, -3.25, 0.08), (1.50, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    return root


def build_road_intersection(pal):
    col = get_col("Kit_Road_Intersection_8m")
    root = make_empty("Road_Intersection_8m", col)
    add_box("RI_Asphalt", col, root, (0, 0, -0.10), (8.0, 8.0, 0.20), pal["asphalt"], bevel=0.0)
    for sx in (-3.25, 3.25):
        for sy in (-3.25, 3.25):
            add_box(f"RI_Corner_{sx}_{sy}", col, root, (sx, sy, 0.08), (1.50, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    # Passages piétons sur les 4 côtés
    for i in range(-2, 3):
        off = i * 0.85
        add_box(f"RI_CW_N_{i}", col, root, (off, 3.1, 0.01), (0.42, 1.35, 0.02), pal["stripe"], bevel=0.0)
        add_box(f"RI_CW_S_{i}", col, root, (off, -3.1, 0.01), (0.42, 1.35, 0.02), pal["stripe"], bevel=0.0)
        add_box(f"RI_CW_E_{i}", col, root, (3.1, off, 0.01), (1.35, 0.42, 0.02), pal["stripe"], bevel=0.0)
        add_box(f"RI_CW_W_{i}", col, root, (-3.1, off, 0.01), (1.35, 0.42, 0.02), pal["stripe"], bevel=0.0)
    return root


def build_road_t_junction(pal):
    col = get_col("Kit_Road_T_Junction_8m")
    root = make_empty("Road_T_Junction_8m", col)
    add_box("RT_Asphalt", col, root, (0, 0, -0.10), (8.0, 8.0, 0.20), pal["asphalt"], bevel=0.0)
    add_box("RT_WalkN", col, root, (0, 3.25, 0.08), (8.0, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    add_box("RT_CornerSW", col, root, (-3.25, -3.25, 0.08), (1.50, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    add_box("RT_CornerSE", col, root, (3.25, -3.25, 0.08), (1.50, 1.50, 0.16), pal["sidewalk"], bevel=0.015)
    for i in range(-2, 3):
        add_box(f"RT_CW_S_{i}", col, root, (i * 0.85, -3.1, 0.01), (0.42, 1.35, 0.02), pal["stripe"], bevel=0.0)
    return root


def build_plaza_tile(pal):
    col = get_col("Kit_Plaza_Tile_8m")
    root = make_empty("Plaza_Tile_8m", col)
    add_box("PL_Base", col, root, (0, 0, 0.0), (8.0, 8.0, 0.32), pal["plaza"], bevel=0.02)
    add_box("PL_Inlay", col, root, (0, 0, 0.165), (6.4, 6.4, 0.02), pal["sidewalk"], bevel=0.005)
    return root


def build_alley_tile(pal):
    col = get_col("Kit_Alley_Tile_8m")
    root = make_empty("Alley_Tile_8m", col)
    add_box("AL_Base", col, root, (0, 0, -0.04), (8.0, 8.0, 0.24), pal["asphalt"], bevel=0.0)
    add_box("AL_CurbN", col, root, (0, 3.2, 0.11), (8.0, 1.6, 0.14), pal["curb"], bevel=0.015)
    add_box("AL_CurbS", col, root, (0, -3.2, 0.11), (8.0, 1.6, 0.14), pal["curb"], bevel=0.015)
    add_cyl("AL_Manhole", col, root, (0.6, 0.0, 0.09), 0.45, 0.45, 0.04, pal["metal"], segs=12)
    return root


# ==============================================================================
# PARTIE 2 : 6 BÂTIMENTS CLÉS & LIEUX ORDINAIRES DE VALCORNE
# ==============================================================================
def build_bldg_archives(pal):
    """Les Archives Nationales : architecture officielle néoclassique austère."""
    col = get_col("Kit_Bldg_Archives")
    root = make_empty("Bldg_Archives_Nationales", col)
    # Socle + escalier monumental
    add_box("Arc_Plinth", col, root, (0, 0, 0.6), (14.5, 10.5, 1.2), pal["stone_dark"], bevel=0.02)
    for st in range(3):
        add_box(f"Arc_Step_{st}", col, root, (0, -5.6 - st * 0.45, 0.9 - st * 0.35), (6.4, 0.50, 0.35), pal["stone"], bevel=0.01)
    # Corps principal
    add_box("Arc_Body", col, root, (0, 0.4, 5.4), (13.6, 9.2, 8.4), pal["stone"], bevel=0.02)
    add_box("Arc_Cornice", col, root, (0, 0.4, 9.8), (14.2, 9.8, 0.55), pal["stone_dark"], bevel=0.02)
    add_box("Arc_Roof", col, root, (0, 0.4, 10.25), (12.8, 8.4, 0.4), pal["roof_tar"], bevel=0.01)
    # Portique à 6 colonnes
    for cx in (-4.5, -2.7, -0.9, 0.9, 2.7, 4.5):
        add_cyl(f"Arc_Col_{cx}", col, root, (cx, -4.65, 5.1), 0.34, 0.30, 7.8, pal["cream"], segs=10)
    add_box("Arc_Entablature", col, root, (0, -4.65, 9.25), (10.4, 1.4, 0.85), pal["cream"], bevel=0.02)
    add_box("Arc_Fronton", col, root, (0, -4.65, 10.25), (8.2, 1.2, 1.15), pal["stone_dark"], bevel=0.02)
    add_box("Arc_Plaque", col, root, (0, -5.36, 9.25), (4.6, 0.08, 0.42), pal["gold"], bevel=0.01)
    # Porte centrale + guérite du Vigile
    add_enterable_door_cue("Arc", col, root, 0.0, -4.22, 1.2, pal, plaque=False)
    add_box("Arc_GuardBooth", col, root, (5.4, -4.6, 2.2), (1.35, 1.35, 2.3), pal["metro_green"], bevel=0.02)
    add_box("Arc_GuardWin", col, root, (5.4, -5.28, 2.45), (0.95, 0.06, 0.85), pal["window_warm"], bevel=0.01)
    # Fenêtres latérales
    add_window_grid("Arc", col, root, 8.4, 3, -6.82, 3.0, 2.4, pal["window"], side='W')
    add_window_grid("Arc", col, root, 8.4, 3, 6.82, 3.0, 2.4, pal["window"], side='E')
    return root


def build_bldg_immeuble_journaliste(pal):
    """Immeuble B : studio de la Journaliste au 3e étage (fenêtre chaude allumée) + porte entrable."""
    col = get_col("Kit_Bldg_Immeuble_Journaliste")
    root = make_empty("Bldg_Immeuble_Journaliste", col)
    add_box("Jrn_Body", col, root, (0, 0, 6.2), (9.6, 9.2, 12.4), pal["brick"], bevel=0.02)
    add_box("Jrn_Base", col, root, (0, 0, 1.4), (9.8, 9.4, 2.8), pal["cream"], bevel=0.02)
    add_box("Jrn_Cornice", col, root, (0, 0, 12.55), (10.1, 9.7, 0.42), pal["cream"], bevel=0.02)
    add_box("Jrn_Roof", col, root, (0, 0, 12.90), (8.9, 8.5, 0.35), pal["roof_tar"], bevel=0.01)
    add_water_tower("Jrn", col, root, 2.5, 2.0, 13.0, pal)
    # Escalier de secours métallique en façade
    for z in (4.2, 6.8, 9.4):
        add_box(f"Jrn_FireEsc_{z}", col, root, (-2.2, -4.85, z), (2.4, 0.65, 0.14), pal["metal"], bevel=0.01)
        add_box(f"Jrn_Rail_{z}", col, root, (-2.2, -5.15, z + 0.45), (2.4, 0.06, 0.80), pal["metal"], bevel=0.006)
    # Fenêtres avec le 3e étage (fl=2, ci=2) allumé en lumière chaude !
    add_window_grid("Jrn", col, root, 8.4, 3, -4.62, 4.2, 2.6, pal["window"], mat_warm=pal["window_warm"], warm_coords=[(2, 2), (2, 3)], side='S')
    add_enterable_door_cue("Jrn", col, root, 0.0, -4.72, 0.0, pal, plaque=True)
    return root


def build_bldg_cabinet_medecin(pal):
    """Immeuble résidentiel avec Cabinet du Vieux Médecin au RDC (plaque dorée + vitrine)."""
    col = get_col("Kit_Bldg_Cabinet_Medecin")
    root = make_empty("Bldg_Cabinet_Medecin", col)
    add_box("Med_Body", col, root, (0, 0, 5.4), (9.6, 9.2, 10.8), pal["cream"], bevel=0.02)
    add_box("Med_Cornice", col, root, (0, 0, 10.95), (10.1, 9.7, 0.42), pal["stone_dark"], bevel=0.02)
    add_box("Med_Roof", col, root, (0, 0, 11.30), (8.9, 8.5, 0.35), pal["roof_terra"], bevel=0.01)
    add_box("Med_Awning", col, root, (0, -4.95, 2.85), (7.6, 0.95, 0.28), pal["awning_green"], bevel=0.015, rot=(0.25, 0, 0))
    add_box("Med_VitrineL", col, root, (-2.6, -4.64, 1.45), (2.4, 0.10, 1.75), pal["window_warm"], bevel=0.01)
    add_box("Med_VitrineR", col, root, (2.6, -4.64, 1.45), (2.4, 0.10, 1.75), pal["window"], bevel=0.01)
    add_window_grid("Med", col, root, 8.4, 3, -4.62, 4.1, 2.3, pal["window"], side='S')
    add_enterable_door_cue("Med", col, root, 0.0, -4.64, 0.0, pal, plaque=True)
    return root


def build_bldg_anomalie(pal):
    """Immeuble banal abritant l'Appartement Vide (Anomalie gris désaturé + porte entrouverte)."""
    col = get_col("Kit_Bldg_Immeuble_Anomalie")
    root = make_empty("Bldg_Immeuble_Anomalie", col)
    add_box("Ano_Body", col, root, (0, 0, 5.2), (9.2, 9.0, 10.4), pal["anomaly_grey"], bevel=0.02)
    add_box("Ano_Cornice", col, root, (0, 0, 10.55), (9.6, 9.4, 0.38), pal["stone_dark"], bevel=0.02)
    add_box("Ano_Roof", col, root, (0, 0, 10.85), (8.6, 8.4, 0.30), pal["roof_tar"], bevel=0.01)
    add_window_grid("Ano", col, root, 8.0, 3, -4.52, 3.8, 2.2, pal["window"], side='S')
    # Porte légèrement entrouverte vers l'intérieur + seuil sobre
    add_box("Ano_DoorFrame", col, root, (0.0, -4.54, 1.2), (1.45, 0.16, 2.40), pal["metal"], bevel=0.01)
    add_box("Ano_DoorOpen", col, root, (-0.25, -4.20, 1.15), (1.25, 0.10, 2.25), pal["stone_dark"], bevel=0.01, rot=(0, 0, 0.55))
    add_box("Ano_Mat", col, root, (0.0, -4.95, 0.03), (1.20, 0.58, 0.04), pal["anomaly_grey"], bevel=0.006)
    return root


def build_bldg_imprimerie(pal):
    """L'Imprimerie : bâtiment industriel en brique rouge, verrière en dents de scie et cheminée."""
    col = get_col("Kit_Bldg_Imprimerie")
    root = make_empty("Bldg_Imprimerie", col)
    add_box("Imp_Body", col, root, (0, 0, 3.6), (12.0, 9.2, 7.2), pal["brick_dark"], bevel=0.02)
    add_box("Imp_Cornice", col, root, (0, 0, 7.35), (12.4, 9.6, 0.35), pal["stone_dark"], bevel=0.015)
    # 3 sheds / verrières industrielles sur le toit
    for sx in (-3.6, 0.0, 3.6):
        add_box(f"Imp_Shed_{sx}", col, root, (sx, 0, 8.2), (3.1, 8.4, 1.4), pal["roof_tar"], bevel=0.02, rot=(0, 0.25, 0))
        add_box(f"Imp_Glass_{sx}", col, root, (sx - 1.3, 0, 8.2), (0.14, 8.0, 1.1), pal["window"], bevel=0.01)
    # Haute cheminée en brique
    add_cyl("Imp_Chimney", col, root, (4.4, 3.0, 10.2), 0.72, 0.52, 6.2, pal["brick"], segs=8)
    add_cyl("Imp_ChimCap", col, root, (4.4, 3.0, 13.3), 0.62, 0.62, 0.25, pal["metal"], segs=8)
    # Grandes verrières d'atelier en façade
    add_window_grid("Imp", col, root, 10.5, 2, -4.62, 2.2, 2.6, pal["window"], mat_warm=pal["window_warm"], warm_coords=[(0, 1), (0, 2)], side='S')
    # Porte de service latérale donnant sur la Ruelle de l'Imprimerie (côté Ouest)
    add_box("Imp_SideDoor", col, root, (-6.04, -1.5, 1.15), (0.14, 1.35, 2.30), pal["metal"], bevel=0.012)
    add_box("Imp_SideLamp", col, root, (-6.12, -1.5, 2.45), (0.20, 0.22, 0.22), pal["window_warm"], bevel=0.01)
    return root


def build_bldg_commerce_angle(pal):
    """Immeuble d'angle avec boutique + auvent rayé rouge/crème + château d'eau."""
    col = get_col("Kit_Bldg_Commerce_Angle")
    root = make_empty("Bldg_Commerce_Angle", col)
    add_box("Com_Body", col, root, (0, 0, 6.0), (9.6, 9.6, 12.0), pal["cream"], bevel=0.02)
    add_box("Com_Cornice", col, root, (0, 0, 12.15), (10.1, 10.1, 0.42), pal["stone_dark"], bevel=0.02)
    add_box("Com_Roof", col, root, (0, 0, 12.45), (9.0, 9.0, 0.30), pal["roof_tar"], bevel=0.01)
    add_water_tower("Com", col, root, -2.4, 2.2, 12.6, pal)
    for idx in range(7):
        ax = -3.0 + idx * 1.0
        m = pal["awning_red"] if idx % 2 == 0 else pal["cream"]
        add_box(f"Com_Awn_{idx}", col, root, (ax, -5.15, 2.85), (0.98, 1.05, 0.22), m, bevel=0.01, rot=(0.30, 0, 0))
    add_window_grid("Com", col, root, 8.4, 3, -4.82, 4.3, 2.4, pal["window"], side='S')
    add_window_grid("Com", col, root, 8.4, 3, 4.82, 4.3, 2.4, pal["window"], side='E')
    add_enterable_door_cue("Com", col, root, 0.0, -4.82, 0.0, pal, plaque=False)
    return root


# ==============================================================================
# PARTIE 3 : QUAI DE MÉTRO « STATION RÉPUBLIQUE » + INFRASTRUCTURES
# ==============================================================================
def build_metro_station_republique(pal):
    """Hub souterrain complet en coupe 3D : quai, rails, rame rétro, horloge, affiches."""
    col = get_col("Kit_Metro_Station_Republique")
    root = make_empty("Metro_Station_Republique", col)

    # Sol des voies + quai surélevé + bande jaune de sécurité
    add_box("Met_TrackBed", col, root, (0, -2.6, -0.35), (18.0, 4.4, 0.30), pal["asphalt"], bevel=0.0)
    add_box("Met_Platform", col, root, (0, 2.2, 0.25), (18.0, 5.2, 0.90), pal["sidewalk"], bevel=0.02)
    add_box("Met_YellowLine", col, root, (0, -0.15, 0.71), (18.0, 0.28, 0.03), pal["yellow_line"], bevel=0.0)

    # Rails métalliques
    for ry in (-1.75, -3.15):
        add_box(f"Met_Rail_{ry}", col, root, (0, ry, -0.14), (18.0, 0.10, 0.12), pal["rail"], bevel=0.004)
    for tx in range(-8, 9, 2):
        add_box(f"Met_Tie_{tx}", col, root, (tx, -2.45, -0.19), (0.28, 2.1, 0.06), pal["wood"], bevel=0.005)

    # Mur carrelé du fond + pilastres
    add_box("Met_BackWall", col, root, (0, 4.65, 2.6), (18.0, 0.40, 4.6), pal["tile_white"], bevel=0.02)
    add_box("Met_TrimTop", col, root, (0, 4.42, 4.7), (18.0, 0.20, 0.38), pal["metro_green"], bevel=0.01)
    # Panneau « STATION RÉPUBLIQUE »
    add_box("Met_Sign", col, root, (0, 4.40, 3.65), (5.6, 0.12, 0.78), pal["metro_green"], bevel=0.015)
    add_box("Met_SignPlate", col, root, (0, 4.33, 3.65), (5.2, 0.05, 0.52), pal["cream"], bevel=0.006)

    # Affiches au slogan mutant sur le mur du quai
    for px in (-5.5, 5.5):
        add_box(f"Met_PosterFrame_{px}", col, root, (px, 4.40, 2.25), (2.2, 0.08, 1.55), pal["metal"], bevel=0.01)
        add_box(f"Met_Poster_{px}", col, root, (px, 4.35, 2.25), (2.0, 0.04, 1.35), pal["poster_red"], bevel=0.005)

    # Horloge de quai suspendue (qui perd 15 secondes au passage des Correcteurs)
    add_cyl("Met_ClockBody", col, root, (0, 1.2, 3.7), 0.55, 0.55, 0.22, pal["metal"], segs=12, rot=(math.radians(90), 0, 0))
    add_cyl("Met_ClockFace", col, root, (0, 1.08, 3.7), 0.46, 0.46, 0.04, pal["window_warm"], segs=12, rot=(math.radians(90), 0, 0))
    add_cyl("Met_ClockPole", col, root, (0, 1.2, 4.55), 0.06, 0.06, 1.15, pal["metal"], segs=8)

    # Bancs de quai + escalier de sortie
    for bx in (-4.8, 4.8):
        add_box(f"Met_BenchSeat_{bx}", col, root, (bx, 3.4, 1.15), (2.2, 0.55, 0.10), pal["wood"], bevel=0.012)
        add_box(f"Met_BenchBack_{bx}", col, root, (bx, 3.68, 1.52), (2.2, 0.08, 0.42), pal["wood"], bevel=0.012)

    # Rame de métro rétro à quai
    add_box("Met_TrainBody", col, root, (-1.8, -2.45, 1.55), (12.8, 2.55, 2.95), pal["train_blue"], bevel=0.08)
    add_box("Met_TrainStripe", col, root, (-1.8, -1.16, 1.35), (12.85, 0.06, 0.35), pal["cream"], bevel=0.005)
    for wx in (-6.2, -4.0, -1.8, 0.4, 2.6):
        add_box(f"Met_TrainWin_{wx}", col, root, (wx, -1.16, 2.05), (1.45, 0.06, 0.95), pal["window_warm"], bevel=0.01)
    return root


def build_street_metro_entrance(pal):
    col = get_col("Kit_Street_Metro_Entrance")
    root = make_empty("Street_Metro_Entrance", col)
    add_box("ME_Base", col, root, (0, 0, 0.06), (2.4, 5.2, 0.14), pal["curb"], bevel=0.015)
    add_box("ME_WallL", col, root, (-1.10, 0.2, 0.72), (0.18, 4.6, 1.20), pal["metro_green"], bevel=0.015)
    add_box("ME_WallR", col, root, (1.10, 0.2, 0.72), (0.18, 4.6, 1.20), pal["metro_green"], bevel=0.015)
    add_box("ME_WallB", col, root, (0.0, 2.42, 0.72), (2.38, 0.18, 1.20), pal["metro_green"], bevel=0.015)
    add_box("ME_StairsDark", col, root, (0.0, 0.4, 0.12), (2.0, 3.8, 0.08), pal["asphalt"], bevel=0.0)
    # Arche + panneau lumineux MÉTRO
    for sx in (-1.10, 1.10):
        add_cyl(f"ME_Post_{sx}", col, root, (sx, -1.95, 1.65), 0.07, 0.07, 3.1, pal["metro_green"], segs=8)
    add_box("ME_Sign", col, root, (0.0, -1.95, 3.05), (2.5, 0.22, 0.55), pal["metro_green"], bevel=0.02)
    add_box("ME_SignGlow", col, root, (0.0, -2.07, 3.05), (2.1, 0.04, 0.32), pal["window_warm"], bevel=0.008)
    return root


def build_street_furniture_pack(pal):
    """Cabine téléphonique rétro, lampadaire, arbre facetté et feu tricolore."""
    col = get_col("Kit_Street_Furniture")
    root = make_empty("Street_Furniture_Pack", col)
    # Cabine téléphonique
    add_box("SF_Booth", col, root, (-2.8, 0, 1.18), (1.05, 1.05, 2.35), pal["metro_green"], bevel=0.02)
    add_box("SF_BoothWin", col, root, (-2.8, -0.53, 1.28), (0.76, 0.05, 1.55), pal["window_warm"], bevel=0.01)
    # Lampadaire
    add_cyl("SF_LampPole", col, root, (-0.8, 0, 2.2), 0.08, 0.055, 4.4, pal["metal"], segs=8)
    add_box("SF_LampArm", col, root, (-0.35, 0, 4.35), (0.95, 0.12, 0.12), pal["metal"], bevel=0.01)
    add_box("SF_LampGlow", col, root, (0.05, 0, 4.24), (0.34, 0.20, 0.12), pal["window_warm"], bevel=0.01)
    # Arbre low-poly facetté (même style que quartier_du_pouvoir)
    add_cyl("SF_TreeTrunk", col, root, (1.6, 0, 1.05), 0.22, 0.16, 2.1, pal["wood"], segs=7)
    add_ico("SF_TreeCrown", col, root, (1.6, 0, 2.85), 1.25, pal["foliage"], subdiv=2, scale=(1.0, 1.0, 1.08))
    # Feu tricolore
    add_cyl("SF_TrafficPole", col, root, (3.6, 0, 1.9), 0.07, 0.06, 3.8, pal["metal"], segs=8)
    add_box("SF_TrafficBox", col, root, (3.6, -0.14, 3.35), (0.32, 0.24, 0.85), pal["metal"], bevel=0.015)
    add_box("SF_TrafficRed", col, root, (3.6, -0.27, 3.60), (0.16, 0.04, 0.16), pal["awning_red"], bevel=0.006)
    add_box("SF_TrafficYel", col, root, (3.6, -0.27, 3.35), (0.16, 0.04, 0.16), pal["yellow_line"], bevel=0.006)
    add_box("SF_TrafficGrn", col, root, (3.6, -0.27, 3.10), (0.16, 0.04, 0.16), pal["awning_green"], bevel=0.006)
    return root


def export_col_glb(col_name, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.collections[col_name].objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=filepath, export_format='GLB', use_selection=True, export_apply=True)
    return filepath


def render_kit_preview():
    scene = bpy.context.scene
    available_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in available_engines else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'

    world = bpy.data.worlds.get("KitWorld") or bpy.data.worlds.new("KitWorld")
    scene.world = world
    world.use_nodes = True
    for n in world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value = (0.82, 0.85, 0.89, 1.0)
            n.inputs[1].default_value = 0.85

    cam_data = bpy.data.cameras.new("KitCam")
    cam_data.lens = 34.0
    cam_obj = bpy.data.objects.new("KitCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (6.0, -56.0, 38.0)
    direction = Vector((6.0, 2.0, 2.0)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    k = bpy.data.lights.new("KitSun", type='SUN')
    k.energy = 2.8
    ko = bpy.data.objects.new("KitSun", k)
    ko.rotation_euler = (math.radians(46), math.radians(18), math.radians(-38))
    scene.collection.objects.link(ko)

    preview = os.path.join(PREVIEW_DIR, "ville_kit_modulaire_3d.png")
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    scene.render.filepath = preview
    bpy.ops.render.render(write_still=True)
    return preview


def build_and_export_kit():
    clear_scene_safely()
    pal = make_palette()

    modules = [
        ("Kit_Road_Straight_8m", "road_straight_8m.glb", build_road_straight(pal)),
        ("Kit_Road_Corner_8m", "road_corner_8m.glb", build_road_corner(pal)),
        ("Kit_Road_Intersection_8m", "road_intersection_8m.glb", build_road_intersection(pal)),
        ("Kit_Road_T_Junction_8m", "road_t_junction_8m.glb", build_road_t_junction(pal)),
        ("Kit_Plaza_Tile_8m", "plaza_tile_8m.glb", build_plaza_tile(pal)),
        ("Kit_Alley_Tile_8m", "alley_tile_8m.glb", build_alley_tile(pal)),
        ("Kit_Bldg_Archives", "bldg_archives_nationales.glb", build_bldg_archives(pal)),
        ("Kit_Bldg_Immeuble_Journaliste", "bldg_immeuble_journaliste.glb", build_bldg_immeuble_journaliste(pal)),
        ("Kit_Bldg_Cabinet_Medecin", "bldg_cabinet_medecin.glb", build_bldg_cabinet_medecin(pal)),
        ("Kit_Bldg_Immeuble_Anomalie", "bldg_immeuble_anomalie.glb", build_bldg_anomalie(pal)),
        ("Kit_Bldg_Imprimerie", "bldg_imprimerie.glb", build_bldg_imprimerie(pal)),
        ("Kit_Bldg_Commerce_Angle", "bldg_commerce_angle.glb", build_bldg_commerce_angle(pal)),
        ("Kit_Metro_Station_Republique", "metro_station_republique_quai.glb", build_metro_station_republique(pal)),
        ("Kit_Street_Metro_Entrance", "street_metro_entrance.glb", build_street_metro_entrance(pal)),
        ("Kit_Street_Furniture", "street_furniture_pack.glb", build_street_furniture_pack(pal)),
    ]

    exported = []
    for col_name, fname, root in modules:
        root.location = (0, 0, 0)
        bpy.context.view_layer.update()
        exported.append(export_col_glb(col_name, os.path.join(KIT_GLB_DIR, fname)))

    # Disposition en catalogue propre dans le .blend
    # Rangée 1 (routes) : y = -16
    for idx in range(6):
        modules[idx][2].location = ((idx - 2.5) * 10.5, -16.0, 0.0)
    # Rangée 2 (6 bâtiments clés) : y = 2
    bldg_xs = [-26.0, -13.0, -1.5, 9.5, 22.0, 35.0]
    for idx in range(6):
        modules[6 + idx][2].location = (bldg_xs[idx], 2.0, 0.0)
    # Rangée 3 (Quai Métro République + Bouche + Mobilier) : y = 18
    modules[12][2].location = (-8.0, 18.0, 0.0)
    modules[13][2].location = (10.0, 18.0, 0.0)
    modules[14][2].location = (22.0, 18.0, 0.0)

    preview = render_kit_preview()
    os.makedirs(os.path.dirname(KIT_BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=KIT_BLEND_OUT)
    return {"exported_glb": exported, "preview": preview}


if __name__ == "__main__":
    build_and_export_kit()
