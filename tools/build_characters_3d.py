import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

BLEND_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/blender/personnages_3d.blend"
GLB_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/characters"
PREVIEW_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/previews"


def clear_scene_safely():
    """Vide la scène courante sans appeler read_factory_settings (préserve l'add-on MCP)."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for arm in list(bpy.data.armatures):
        bpy.data.armatures.remove(arm)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)


def get_or_create_col(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_pbr_mat(name, rgba, roughness=0.78, metallic=0.0):
    """Matériau Principled BSDF propre, compatible glTF/GLB et Godot 4 Forward+."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_bmesh_obj(name, col, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, triangulate=False):
    if triangulate:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    # Flat shading pour le look low-poly facetté des planches
    for poly in mesh.polygons:
        poly.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    link_only(obj, col)
    return obj


def add_loft(name, col, mat, rings, cap_bottom=True, cap_top=True, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, triangulate=False):
    """
    Crée un mesh low-poly sculpté à partir d'une liste d'anneaux (z, rx, ry, segs, offset_y).
    Idéal pour torses cintrés, manches, pantalons, chapeaux et têtes stylisées.
    """
    bm = bmesh.new()
    segs = rings[0][3]
    vert_rings = []
    for z, rx, ry, _, oy in rings:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            x = math.cos(a) * rx
            y = math.sin(a) * ry + oy
            ring.append(bm.verts.new((x, y, z)))
        vert_rings.append(ring)

    for r_idx in range(len(vert_rings) - 1):
        r0 = vert_rings[r_idx]
        r1 = vert_rings[r_idx + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_bottom:
        bm.faces.new(list(reversed(vert_rings[0])))
    if cap_top:
        bm.faces.new(vert_rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_bmesh_obj(name, col, bm, mat, loc=loc, rot=rot, parent=parent, triangulate=triangulate)


def add_beveled_box(name, col, mat, size, bevel=0.012, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, triangulate=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts[:])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_bmesh_obj(name, col, bm, mat, loc=loc, rot=rot, parent=parent, triangulate=triangulate)


def add_faceted_sphere(name, col, mat, radius, scale=(1, 1, 1), subdiv=2, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_bmesh_obj(name, col, bm, mat, loc=loc, rot=rot, parent=parent)


def add_cyl(name, col, mat, r_bot, r_top, depth, segs=10, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=depth)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return create_bmesh_obj(name, col, bm, mat, loc=loc, rot=rot, parent=parent)


def build_sculpted_head(prefix, col, parent, m_skin, m_white, m_iris, m_brow, m_mouth, head_z=1.24, wide=1.0, brow_tilt=0.0):
    """Tête chibi low-poly facettée (menton affiné, joues, nez, oreilles, yeux expressifs, sourcils)."""
    # Crâne + mâchoire sculptés par loft triangulé
    rings = [
        (0.00, 0.08 * wide, 0.075, 10, 0.00),    # cou/menton bas
        (0.06, 0.17 * wide, 0.165, 10, -0.01),   # mâchoire
        (0.16, 0.22 * wide, 0.215, 10, -0.01),   # joues
        (0.28, 0.23 * wide, 0.225, 10, 0.00),    # front / tempes
        (0.39, 0.20 * wide, 0.205, 10, 0.01),    # haut du crâne
        (0.45, 0.11 * wide, 0.115, 10, 0.01),    # sommet
    ]
    add_loft(f"{prefix}_Head", col, m_skin, rings, loc=(0, 0, head_z - 0.18), parent=parent, triangulate=True)

    # Cou
    add_cyl(f"{prefix}_Neck", col, m_skin, 0.085, 0.08, 0.10, segs=8, loc=(0, 0, head_z - 0.21), parent=parent)

    # Oreilles low-poly
    for side, s in [("L", -1), ("R", 1)]:
        add_beveled_box(
            f"{prefix}_Ear_{side}", col, m_skin,
            (0.055, 0.065, 0.10), bevel=0.015,
            loc=(s * 0.225 * wide, 0.01, head_z + 0.005),
            rot=(0, 0, s * -0.18), parent=parent
        )

    # Nez triangulaire stylisé
    add_beveled_box(
        f"{prefix}_Nose", col, m_skin,
        (0.052, 0.065, 0.075), bevel=0.014,
        loc=(0.0, -0.22, head_z - 0.015),
        rot=(-0.22, 0, 0), parent=parent
    )

    # Yeux (blanc + pupille sombre + paupière supérieure)
    for side, s in [("L", -1), ("R", 1)]:
        ex = s * 0.082 * wide
        add_beveled_box(f"{prefix}_EyeW_{side}", col, m_white, (0.068, 0.025, 0.044), bevel=0.006, loc=(ex, -0.205, head_z + 0.025), parent=parent)
        add_beveled_box(f"{prefix}_EyeP_{side}", col, m_iris, (0.036, 0.028, 0.034), bevel=0.005, loc=(ex, -0.213, head_z + 0.022), parent=parent)
        add_beveled_box(f"{prefix}_Eyelid_{side}", col, m_iris, (0.072, 0.028, 0.014), bevel=0.003, loc=(ex, -0.212, head_z + 0.047), parent=parent)
        add_beveled_box(
            f"{prefix}_Brow_{side}", col, m_brow,
            (0.095, 0.032, 0.026), bevel=0.006,
            loc=(ex, -0.215, head_z + 0.082),
            rot=(0, s * brow_tilt, 0), parent=parent
        )

    # Bouche
    add_beveled_box(f"{prefix}_Mouth", col, m_mouth, (0.095, 0.020, 0.014), bevel=0.004, loc=(0, -0.205, head_z - 0.085), parent=parent)


def build_sculpted_hair(prefix, col, parent, m_hair, m_silver=None, head_z=1.24, wide=1.0, style="slick"):
    """Volume de cheveux low-poly facetté avec mèches et tempes argentées optionnelles."""
    # Masse principale du crâne + nuque
    add_faceted_sphere(
        f"{prefix}_HairMain", col, m_hair, 0.248,
        scale=(1.04 * wide, 1.04, 0.88), subdiv=2,
        loc=(0.0, 0.028, head_z + 0.115), parent=parent
    )
    add_beveled_box(
        f"{prefix}_HairBack", col, m_hair,
        (0.41 * wide, 0.22, 0.24), bevel=0.045,
        loc=(0.0, 0.125, head_z + 0.02), parent=parent, triangulate=True
    )
    # Volume frontal coiffé
    if style == "slick":
        add_beveled_box(f"{prefix}_HairWave", col, m_hair, (0.34 * wide, 0.22, 0.11), bevel=0.035, loc=(0.0, -0.04, head_z + 0.235), rot=(-0.15, 0, 0.08), parent=parent, triangulate=True)
    elif style == "messy":
        add_beveled_box(f"{prefix}_HairTuft1", col, m_hair, (0.20, 0.18, 0.11), bevel=0.03, loc=(-0.11, -0.06, head_z + 0.245), rot=(0.15, -0.25, 0.15), parent=parent, triangulate=True)
        add_beveled_box(f"{prefix}_HairTuft2", col, m_hair, (0.22, 0.18, 0.11), bevel=0.03, loc=(0.10, -0.05, head_z + 0.25), rot=(0.12, 0.25, -0.12), parent=parent, triangulate=True)
    elif style == "parted":
        add_beveled_box(f"{prefix}_HairPartL", col, m_hair, (0.24, 0.22, 0.10), bevel=0.03, loc=(-0.08, -0.04, head_z + 0.23), rot=(-0.10, -0.12, 0), parent=parent, triangulate=True)
        add_beveled_box(f"{prefix}_HairPartR", col, m_hair, (0.18, 0.21, 0.095), bevel=0.028, loc=(0.12, -0.03, head_z + 0.22), rot=(-0.08, 0.18, 0), parent=parent, triangulate=True)

    # Tempes argentées (Ministre / Gardien)
    if m_silver:
        for side, s in [("L", -1), ("R", 1)]:
            add_beveled_box(
                f"{prefix}_Silver_{side}", col, m_silver,
                (0.055, 0.15, 0.075), bevel=0.015,
                loc=(s * 0.228 * wide, -0.015, head_z + 0.07), parent=parent
            )


def build_leg_mesh(prefix, side, col, parent, m_pants, m_shoe, m_stripe=None, width=1.0):
    """Jambe fuselée + revers + chaussure sculptée (relative au pivot hanche à Z=0.46)."""
    rings = [
        (-0.36, 0.078 * width, 0.082, 8, 0.0),
        (-0.18, 0.088 * width, 0.092, 8, 0.0),
        (0.00, 0.096 * width, 0.098, 8, 0.0),
    ]
    add_loft(f"{prefix}_Leg_{side}", col, m_pants, rings, parent=parent, triangulate=True)
    # Revers de pantalon
    add_cyl(f"{prefix}_Hem_{side}", col, m_pants, 0.086 * width, 0.084 * width, 0.045, segs=8, loc=(0, 0, -0.35), parent=parent)
    if m_stripe:
        s = -1 if side == "L" else 1
        add_beveled_box(f"{prefix}_Stripe_{side}", col, m_stripe, (0.022, 0.042, 0.32), bevel=0.004, loc=(s * 0.085 * width, 0, -0.18), parent=parent)
    # Chaussure low-poly (talon + bout arrondi)
    add_beveled_box(f"{prefix}_Shoe_{side}", col, m_shoe, (0.145 * width, 0.23, 0.105), bevel=0.024, loc=(0.0, -0.035, -0.405), parent=parent, triangulate=True)


def build_arm_mesh(prefix, side, col, parent, m_sleeve, m_skin, m_cuff=None, short_sleeve=False, width=1.0):
    """Bras en A-pose légère avec épaule raccordée (relatif au pivot épaule à Z=0.92)."""
    s = -1 if side == "L" else 1
    ang = math.radians(24.0 * s)

    # Épaule arrondie facettée pour raccorder proprement le bras au torse
    add_faceted_sphere(f"{prefix}_ShoulderCap_{side}", col, m_sleeve, 0.084 * width, subdiv=1, loc=(0, 0, -0.01), parent=parent)

    if short_sleeve:
        add_cyl(f"{prefix}_Sleeve_{side}", col, m_sleeve, 0.072 * width, 0.084 * width, 0.21, segs=8, loc=(s * 0.04, 0, -0.085), rot=(0, -ang, 0), parent=parent)
        add_cyl(f"{prefix}_Forearm_{side}", col, m_skin, 0.056 * width, 0.064 * width, 0.22, segs=8, loc=(s * 0.125, 0, -0.25), rot=(0, -ang, 0), parent=parent)
    else:
        rings = [
            (-0.34, 0.060 * width, 0.062, 8, 0.0),
            (-0.17, 0.072 * width, 0.074, 8, 0.0),
            (0.01, 0.084 * width, 0.084, 8, 0.0),
        ]
        add_loft(f"{prefix}_Arm_{side}", col, m_sleeve, rings, loc=(s * 0.005, 0, 0.0), rot=(0, -ang, 0), parent=parent, triangulate=True)
        if m_cuff:
            add_cyl(f"{prefix}_Cuff_{side}", col, m_cuff, 0.064 * width, 0.066 * width, 0.045, segs=8, loc=(s * 0.148, 0, -0.325), rot=(0, -ang, 0), parent=parent)

    # Main stylisée + pouce
    hx, hz = s * 0.178, -0.39
    add_beveled_box(f"{prefix}_Hand_{side}", col, m_skin, (0.095, 0.085, 0.11), bevel=0.02, loc=(hx, -0.005, hz), rot=(0, -ang * 0.6, 0), parent=parent, triangulate=True)
    add_beveled_box(f"{prefix}_Thumb_{side}", col, m_skin, (0.04, 0.04, 0.065), bevel=0.01, loc=(hx - s * 0.045, -0.025, hz + 0.005), rot=(0, s * 0.45, 0), parent=parent)


def create_rig_and_animate(char_name, col, hip_x=0.135, shoulder_x=0.255, shoulder_z=0.92, hip_z=0.46):
    """Crée une hiérarchie animable propre (exportée nativement en glTF/GLB pour Godot 4)."""
    root = bpy.data.objects.new(char_name, None)
    root.empty_display_size = 0.25
    link_only(root, col)

    body = bpy.data.objects.new(f"{char_name}_Body", None)
    body.parent = root
    link_only(body, col)

    hip_l = bpy.data.objects.new(f"{char_name}_Hip_L", None)
    hip_l.location = (-hip_x, 0.0, hip_z)
    hip_l.parent = root
    link_only(hip_l, col)

    hip_r = bpy.data.objects.new(f"{char_name}_Hip_R", None)
    hip_r.location = (hip_x, 0.0, hip_z)
    hip_r.parent = root
    link_only(hip_r, col)

    sh_l = bpy.data.objects.new(f"{char_name}_Shoulder_L", None)
    sh_l.location = (-shoulder_x, 0.0, shoulder_z)
    sh_l.parent = body
    link_only(sh_l, col)

    sh_r = bpy.data.objects.new(f"{char_name}_Shoulder_R", None)
    sh_r.location = (shoulder_x, 0.0, shoulder_z)
    sh_r.parent = body
    link_only(sh_r, col)

    # Boucle de marche fluide 24 frames (exportée dans AnimationPlayer de Godot)
    leg_rad = math.radians(24.0)
    arm_rad = math.radians(18.0)
    keys = [
        (1, 0.0, 0.0, 0.0),
        (7, leg_rad, -arm_rad, 0.032),
        (13, 0.0, 0.0, 0.0),
        (19, -leg_rad, arm_rad, 0.032),
        (25, 0.0, 0.0, 0.0),
    ]
    for f, lr, ar, bz in keys:
        hip_l.rotation_euler = (lr, 0, 0)
        hip_l.keyframe_insert("rotation_euler", frame=f)
        hip_r.rotation_euler = (-lr, 0, 0)
        hip_r.keyframe_insert("rotation_euler", frame=f)
        sh_l.rotation_euler = (ar, 0, 0)
        sh_l.keyframe_insert("rotation_euler", frame=f)
        sh_r.rotation_euler = (-ar, 0, 0)
        sh_r.keyframe_insert("rotation_euler", frame=f)
        body.location = (0, 0, bz)
        body.keyframe_insert("location", frame=f)

    return {"root": root, "body": body, "hip_l": hip_l, "hip_r": hip_r, "sh_l": sh_l, "sh_r": sh_r}


# ==============================================================================
# LES 6 PERSONNAGES 3D LOW-POLY FACETTÉS
# ==============================================================================
def build_general_3d():
    col = get_or_create_col("Char_General")
    m_skin = make_pbr_mat("Gen3D_Skin", (0.86, 0.67, 0.54, 1.0))
    m_olive = make_pbr_mat("Gen3D_Olive", (0.33, 0.42, 0.23, 1.0))
    m_red = make_pbr_mat("Gen3D_Red", (0.72, 0.16, 0.15, 1.0))
    m_gold = make_pbr_mat("Gen3D_Gold", (0.90, 0.72, 0.22, 1.0), roughness=0.35, metallic=0.65)
    m_belt = make_pbr_mat("Gen3D_Belt", (0.20, 0.16, 0.14, 1.0), roughness=0.55)
    m_boot = make_pbr_mat("Gen3D_Boot", (0.14, 0.15, 0.17, 1.0), roughness=0.45)
    m_hair = make_pbr_mat("Gen3D_Hair", (0.76, 0.78, 0.80, 1.0))
    m_white = make_pbr_mat("Gen3D_White", (0.95, 0.95, 0.95, 1.0))
    m_iris = make_pbr_mat("Gen3D_Iris", (0.12, 0.11, 0.12, 1.0))
    m_blue = make_pbr_mat("Gen3D_Blue", (0.22, 0.44, 0.74, 1.0))

    rig = create_rig_and_animate("General", col, hip_x=0.165, shoulder_x=0.295, shoulder_z=0.90, hip_z=0.45)
    body = rig["body"]

    build_leg_mesh("Gen", "L", col, rig["hip_l"], m_olive, m_boot, m_stripe=m_red, width=1.18)
    build_leg_mesh("Gen", "R", col, rig["hip_r"], m_olive, m_boot, m_stripe=m_red, width=1.18)

    # Torse massif d'officier
    torso_rings = [
        (0.42, 0.30, 0.21, 10, 0.0),
        (0.56, 0.28, 0.20, 10, 0.0),
        (0.76, 0.31, 0.22, 10, -0.01),
        (0.96, 0.32, 0.21, 10, 0.0),
        (1.03, 0.18, 0.15, 10, 0.0),
    ]
    add_loft("Gen_Torso", col, m_olive, torso_rings, parent=body, triangulate=True)
    add_beveled_box("Gen_Belt", col, m_belt, (0.60, 0.43, 0.085), bevel=0.015, loc=(0, 0, 0.56), parent=body)
    add_beveled_box("Gen_Buckle", col, m_gold, (0.11, 0.05, 0.095), bevel=0.01, loc=(0, -0.21, 0.56), parent=body)
    add_cyl("Gen_Collar", col, m_red, 0.15, 0.14, 0.07, segs=10, loc=(0, 0, 1.03), parent=body)

    # Épaulettes dorées à franges
    for side, s in [("L", -1), ("R", 1)]:
        add_beveled_box(f"Gen_Ep_{side}", col, m_gold, (0.20, 0.17, 0.06), bevel=0.015, loc=(s * 0.31, 0, 0.99), rot=(0, s * 0.18, 0), parent=body)
        add_beveled_box(f"Gen_Fringe_{side}", col, m_gold, (0.07, 0.16, 0.10), bevel=0.012, loc=(s * 0.40, 0, 0.94), rot=(0, s * 0.12, 0), parent=body)

    # Médailles sur le torse
    for idx, (mx, mz, mat) in enumerate([
        (-0.18, 0.82, m_gold),
        (0.06, 0.84, m_red), (0.125, 0.84, m_blue), (0.19, 0.84, m_gold),
        (0.09, 0.72, m_gold), (0.16, 0.72, m_red),
    ]):
        add_beveled_box(f"Gen_Med_{idx}", col, mat, (0.052, 0.03, 0.072), bevel=0.006, loc=(mx, -0.215, mz), parent=body)

    build_arm_mesh("Gen", "L", col, rig["sh_l"], m_olive, m_skin, m_cuff=m_red, width=1.15)
    build_arm_mesh("Gen", "R", col, rig["sh_r"], m_olive, m_skin, m_cuff=m_red, width=1.15)

    build_sculpted_head("Gen", col, body, m_skin, m_white, m_iris, m_hair, m_iris, head_z=1.24, wide=1.08, brow_tilt=-0.16)

    # Grosse moustache grise en guidon
    for side, s in [("L", -1), ("R", 1)]:
        add_beveled_box(
            f"Gen_Mustache_{side}", col, m_hair,
            (0.16, 0.07, 0.072), bevel=0.02,
            loc=(s * 0.085, -0.23, 1.175),
            rot=(0, s * -0.18, s * 0.14), parent=body, triangulate=True
        )
    add_beveled_box("Gen_HairSides", col, m_hair, (0.48, 0.34, 0.18), bevel=0.04, loc=(0, 0.07, 1.27), parent=body, triangulate=True)

    # Casquette militaire imposante
    add_cyl("Gen_CapBand", col, m_olive, 0.24, 0.25, 0.11, segs=12, loc=(0, 0, 1.44), parent=body)
    add_cyl("Gen_CapRed", col, m_red, 0.248, 0.248, 0.032, segs=12, loc=(0, 0, 1.41), parent=body)
    add_cyl("Gen_CapCrown", col, m_olive, 0.25, 0.34, 0.16, segs=12, loc=(0, 0.02, 1.54), rot=(-0.12, 0, 0), parent=body)
    add_beveled_box("Gen_CapVisor", col, m_boot, (0.34, 0.19, 0.035), bevel=0.01, loc=(0, -0.24, 1.385), rot=(0.24, 0, 0), parent=body)
    add_beveled_box("Gen_CapBadge", col, m_gold, (0.11, 0.04, 0.10), bevel=0.012, loc=(0, -0.27, 1.50), parent=body)
    return rig["root"]


def build_ministre_3d():
    col = get_or_create_col("Char_Ministre")
    m_skin = make_pbr_mat("Min3D_Skin", (0.87, 0.69, 0.56, 1.0))
    m_suit = make_pbr_mat("Min3D_Suit", (0.24, 0.24, 0.27, 1.0))
    m_shirt = make_pbr_mat("Min3D_Shirt", (0.92, 0.92, 0.94, 1.0))
    m_tie = make_pbr_mat("Min3D_Tie", (0.56, 0.14, 0.20, 1.0))
    m_shoe = make_pbr_mat("Min3D_Shoe", (0.13, 0.13, 0.15, 1.0), roughness=0.45)
    m_hair = make_pbr_mat("Min3D_Hair", (0.27, 0.27, 0.30, 1.0))
    m_silver = make_pbr_mat("Min3D_Silver", (0.74, 0.75, 0.77, 1.0))
    m_case = make_pbr_mat("Min3D_Case", (0.46, 0.27, 0.15, 1.0), roughness=0.55)
    m_brass = make_pbr_mat("Min3D_Brass", (0.84, 0.68, 0.26, 1.0), roughness=0.35, metallic=0.6)
    m_white = make_pbr_mat("Min3D_White", (0.95, 0.95, 0.95, 1.0))
    m_iris = make_pbr_mat("Min3D_Iris", (0.12, 0.12, 0.14, 1.0))

    rig = create_rig_and_animate("Ministre", col, hip_x=0.13, shoulder_x=0.21, shoulder_z=0.92, hip_z=0.46)
    body = rig["body"]

    build_leg_mesh("Min", "L", col, rig["hip_l"], m_suit, m_shoe)
    build_leg_mesh("Min", "R", col, rig["hip_r"], m_suit, m_shoe)

    torso_rings = [
        (0.43, 0.23, 0.16, 10, 0.0),
        (0.62, 0.19, 0.145, 10, 0.0),
        (0.84, 0.24, 0.165, 10, 0.0),
        (0.98, 0.24, 0.16, 10, 0.0),
        (1.03, 0.13, 0.12, 10, 0.0),
    ]
    add_loft("Min_Torso", col, m_suit, torso_rings, parent=body, triangulate=True)
    add_beveled_box("Min_Shirt", col, m_shirt, (0.13, 0.05, 0.18), bevel=0.008, loc=(0, -0.145, 0.92), parent=body)
    add_beveled_box("Min_Tie", col, m_tie, (0.048, 0.035, 0.20), bevel=0.006, loc=(0, -0.168, 0.87), parent=body)
    add_beveled_box("Min_Lapel_L", col, m_suit, (0.055, 0.032, 0.22), bevel=0.006, loc=(-0.068, -0.162, 0.89), rot=(0, 0.22, 0), parent=body)
    add_beveled_box("Min_Lapel_R", col, m_suit, (0.055, 0.032, 0.22), bevel=0.006, loc=(0.068, -0.162, 0.89), rot=(0, -0.22, 0), parent=body)
    add_beveled_box("Min_PocketSq", col, m_tie, (0.06, 0.02, 0.032), bevel=0.004, loc=(0.11, -0.162, 0.86), parent=body)

    build_arm_mesh("Min", "L", col, rig["sh_l"], m_suit, m_skin, m_cuff=m_shirt)
    build_arm_mesh("Min", "R", col, rig["sh_r"], m_suit, m_skin, m_cuff=m_shirt)

    # Mallette en cuir dans la main droite (+X)
    add_beveled_box("Min_Case", col, m_case, (0.11, 0.30, 0.26), bevel=0.018, loc=(0.21, -0.02, -0.56), parent=rig["sh_r"], triangulate=True)
    add_beveled_box("Min_CaseHandle", col, m_case, (0.04, 0.11, 0.06), bevel=0.008, loc=(0.21, -0.02, -0.41), parent=rig["sh_r"])
    add_beveled_box("Min_CaseClasp", col, m_brass, (0.03, 0.06, 0.035), bevel=0.005, loc=(0.265, -0.02, -0.48), parent=rig["sh_r"])

    build_sculpted_head("Min", col, body, m_skin, m_white, m_iris, m_hair, m_iris, head_z=1.24, brow_tilt=-0.12)
    build_sculpted_hair("Min", col, body, m_hair, m_silver=m_silver, head_z=1.24, style="slick")
    return rig["root"]


def build_directeur_3d():
    col = get_or_create_col("Char_Directeur")
    m_skin = make_pbr_mat("Dir3D_Skin", (0.87, 0.70, 0.58, 1.0))
    m_suit = make_pbr_mat("Dir3D_Suit", (0.37, 0.27, 0.19, 1.0))
    m_vest = make_pbr_mat("Dir3D_Vest", (0.31, 0.22, 0.15, 1.0))
    m_shirt = make_pbr_mat("Dir3D_Shirt", (0.91, 0.90, 0.87, 1.0))
    m_tie = make_pbr_mat("Dir3D_Tie", (0.20, 0.14, 0.10, 1.0))
    m_shoe = make_pbr_mat("Dir3D_Shoe", (0.22, 0.15, 0.11, 1.0), roughness=0.5)
    m_hair = make_pbr_mat("Dir3D_Hair", (0.26, 0.18, 0.12, 1.0))
    m_glass = make_pbr_mat("Dir3D_Glass", (0.14, 0.12, 0.12, 1.0), roughness=0.3)
    m_dossier = make_pbr_mat("Dir3D_Dossier", (0.76, 0.68, 0.50, 1.0))
    m_pages = make_pbr_mat("Dir3D_Pages", (0.93, 0.91, 0.85, 1.0))
    m_white = make_pbr_mat("Dir3D_White", (0.95, 0.95, 0.95, 1.0))

    rig = create_rig_and_animate("Directeur", col, hip_x=0.13, shoulder_x=0.21, shoulder_z=0.92, hip_z=0.46)
    body = rig["body"]

    build_leg_mesh("Dir", "L", col, rig["hip_l"], m_suit, m_shoe)
    build_leg_mesh("Dir", "R", col, rig["hip_r"], m_suit, m_shoe)

    torso_rings = [
        (0.43, 0.23, 0.16, 10, 0.0),
        (0.62, 0.20, 0.15, 10, 0.0),
        (0.84, 0.24, 0.165, 10, 0.0),
        (0.98, 0.24, 0.16, 10, 0.0),
        (1.03, 0.13, 0.12, 10, 0.0),
    ]
    add_loft("Dir_Torso", col, m_suit, torso_rings, parent=body, triangulate=True)
    add_beveled_box("Dir_Vest", col, m_vest, (0.20, 0.045, 0.30), bevel=0.008, loc=(0, -0.148, 0.78), parent=body)
    add_beveled_box("Dir_Shirt", col, m_shirt, (0.12, 0.04, 0.14), bevel=0.006, loc=(0, -0.155, 0.94), parent=body)
    add_beveled_box("Dir_Tie", col, m_tie, (0.044, 0.03, 0.18), bevel=0.005, loc=(0, -0.172, 0.89), parent=body)
    add_beveled_box("Dir_Lapel_L", col, m_suit, (0.055, 0.032, 0.24), bevel=0.006, loc=(-0.075, -0.164, 0.88), rot=(0, 0.20, 0), parent=body)
    add_beveled_box("Dir_Lapel_R", col, m_suit, (0.055, 0.032, 0.24), bevel=0.006, loc=(0.075, -0.164, 0.88), rot=(0, -0.20, 0), parent=body)

    build_arm_mesh("Dir", "L", col, rig["sh_l"], m_suit, m_skin, m_cuff=m_shirt)
    build_arm_mesh("Dir", "R", col, rig["sh_r"], m_suit, m_skin, m_cuff=m_shirt)

    # Dossier épais sous le bras (+X)
    add_beveled_box("Dir_Dossier", col, m_dossier, (0.095, 0.28, 0.32), bevel=0.012, loc=(0.25, -0.02, 0.68), rot=(0, 0.18, 0), parent=body)
    add_beveled_box("Dir_Pages", col, m_pages, (0.072, 0.04, 0.29), bevel=0.006, loc=(0.25, -0.15, 0.68), rot=(0, 0.18, 0), parent=body)

    build_sculpted_head("Dir", col, body, m_skin, m_white, m_glass, m_hair, m_glass, head_z=1.24, brow_tilt=-0.10)
    # Monture de lunettes rectangulaires
    for side, s in [("L", -1), ("R", 1)]:
        ex = s * 0.09
        add_beveled_box(f"Dir_FrameT_{side}", col, m_glass, (0.125, 0.026, 0.016), bevel=0.003, loc=(ex, -0.232, 1.30), parent=body)
        add_beveled_box(f"Dir_FrameB_{side}", col, m_glass, (0.125, 0.026, 0.016), bevel=0.003, loc=(ex, -0.232, 1.225), parent=body)
        add_beveled_box(f"Dir_FrameO_{side}", col, m_glass, (0.016, 0.026, 0.088), bevel=0.003, loc=(ex + s * 0.056, -0.232, 1.262), parent=body)
        add_beveled_box(f"Dir_FrameI_{side}", col, m_glass, (0.016, 0.026, 0.088), bevel=0.003, loc=(ex - s * 0.056, -0.232, 1.262), parent=body)
    add_beveled_box("Dir_Bridge", col, m_glass, (0.05, 0.026, 0.016), bevel=0.003, loc=(0, -0.232, 1.275), parent=body)

    build_sculpted_hair("Dir", col, body, m_hair, head_z=1.24, style="parted")
    return rig["root"]


def build_boulanger_3d():
    col = get_or_create_col("Char_Boulanger")
    m_skin = make_pbr_mat("Boul3D_Skin", (0.89, 0.70, 0.58, 1.0))
    m_shirt = make_pbr_mat("Boul3D_Shirt", (0.82, 0.77, 0.66, 1.0))
    m_apron = make_pbr_mat("Boul3D_Apron", (0.89, 0.85, 0.75, 1.0))
    m_pants = make_pbr_mat("Boul3D_Pants", (0.37, 0.29, 0.21, 1.0))
    m_shoe = make_pbr_mat("Boul3D_Shoe", (0.28, 0.19, 0.13, 1.0), roughness=0.55)
    m_hair = make_pbr_mat("Boul3D_Hair", (0.43, 0.27, 0.17, 1.0))
    m_silver = make_pbr_mat("Boul3D_Silver", (0.64, 0.59, 0.54, 1.0))
    m_mug = make_pbr_mat("Boul3D_Mug", (0.87, 0.84, 0.77, 1.0), roughness=0.35)
    m_coffee = make_pbr_mat("Boul3D_Coffee", (0.18, 0.10, 0.06, 1.0), roughness=0.2)
    m_white = make_pbr_mat("Boul3D_White", (0.95, 0.95, 0.95, 1.0))
    m_iris = make_pbr_mat("Boul3D_Iris", (0.16, 0.11, 0.09, 1.0))

    rig = create_rig_and_animate("Boulanger", col, hip_x=0.135, shoulder_x=0.22, shoulder_z=0.92, hip_z=0.46)
    body = rig["body"]

    build_leg_mesh("Boul", "L", col, rig["hip_l"], m_pants, m_shoe, width=1.05)
    build_leg_mesh("Boul", "R", col, rig["hip_r"], m_pants, m_shoe, width=1.05)

    torso_rings = [
        (0.45, 0.24, 0.175, 10, 0.0),
        (0.68, 0.24, 0.18, 10, -0.01),
        (0.95, 0.25, 0.17, 10, 0.0),
        (1.03, 0.14, 0.13, 10, 0.0),
    ]
    add_loft("Boul_Torso", col, m_shirt, torso_rings, parent=body, triangulate=True)
    # Tablier crème + poche + nœud dans le dos
    add_beveled_box("Boul_ApronTop", col, m_apron, (0.28, 0.04, 0.26), bevel=0.01, loc=(0, -0.17, 0.84), parent=body)
    add_beveled_box("Boul_ApronSkirt", col, m_apron, (0.48, 0.36, 0.40), bevel=0.02, loc=(0, -0.03, 0.54), parent=body, triangulate=True)
    add_beveled_box("Boul_ApronPocket", col, m_apron, (0.26, 0.04, 0.14), bevel=0.008, loc=(0, -0.22, 0.54), parent=body)
    add_beveled_box("Boul_ApronBow", col, m_apron, (0.18, 0.07, 0.08), bevel=0.015, loc=(0, 0.185, 0.66), parent=body)

    build_arm_mesh("Boul", "L", col, rig["sh_l"], m_shirt, m_skin, short_sleeve=True, width=1.05)
    build_arm_mesh("Boul", "R", col, rig["sh_r"], m_shirt, m_skin, short_sleeve=True, width=1.05)

    # Tasse de café tenue dans la main gauche (-X)
    add_cyl("Boul_Mug", col, m_mug, 0.072, 0.076, 0.14, segs=10, loc=(-0.18, -0.09, -0.40), parent=rig["sh_l"])
    add_cyl("Boul_Coffee", col, m_coffee, 0.058, 0.058, 0.02, segs=10, loc=(-0.18, -0.09, -0.335), parent=rig["sh_l"])

    build_sculpted_head("Boul", col, body, m_skin, m_white, m_iris, m_hair, m_iris, head_z=1.24, wide=1.04, brow_tilt=0.10)
    add_beveled_box("Boul_Mustache", col, m_hair, (0.20, 0.065, 0.065), bevel=0.022, loc=(0, -0.228, 1.185), parent=body, triangulate=True)
    build_sculpted_hair("Boul", col, body, m_hair, m_silver=m_silver, head_z=1.24, wide=1.04, style="messy")
    return rig["root"]


def build_vigile_3d():
    col = get_or_create_col("Char_Vigile")
    m_skin = make_pbr_mat("Vig3D_Skin", (0.86, 0.69, 0.57, 1.0))
    m_shirt = make_pbr_mat("Vig3D_Shirt", (0.64, 0.76, 0.85, 1.0))
    m_navy = make_pbr_mat("Vig3D_Navy", (0.19, 0.23, 0.32, 1.0))
    m_belt = make_pbr_mat("Vig3D_Belt", (0.13, 0.14, 0.17, 1.0), roughness=0.45)
    m_gold = make_pbr_mat("Vig3D_Gold", (0.88, 0.70, 0.24, 1.0), roughness=0.35, metallic=0.65)
    m_hair = make_pbr_mat("Vig3D_Hair", (0.29, 0.24, 0.20, 1.0))
    m_paper = make_pbr_mat("Vig3D_Paper", (0.84, 0.82, 0.76, 1.0))
    m_white = make_pbr_mat("Vig3D_White", (0.95, 0.95, 0.95, 1.0))
    m_iris = make_pbr_mat("Vig3D_Iris", (0.12, 0.12, 0.14, 1.0))

    rig = create_rig_and_animate("Vigile", col, hip_x=0.13, shoulder_x=0.21, shoulder_z=0.92, hip_z=0.46)
    body = rig["body"]

    build_leg_mesh("Vig", "L", col, rig["hip_l"], m_navy, m_belt)
    build_leg_mesh("Vig", "R", col, rig["hip_r"], m_navy, m_belt)

    torso_rings = [
        (0.46, 0.21, 0.155, 10, 0.0),
        (0.68, 0.22, 0.16, 10, 0.0),
        (0.95, 0.24, 0.16, 10, 0.0),
        (1.03, 0.13, 0.12, 10, 0.0),
    ]
    add_loft("Vig_Torso", col, m_shirt, torso_rings, parent=body, triangulate=True)
    add_beveled_box("Vig_Belt", col, m_belt, (0.45, 0.34, 0.065), bevel=0.01, loc=(0, 0, 0.50), parent=body)
    add_beveled_box("Vig_Badge", col, m_gold, (0.06, 0.025, 0.075), bevel=0.008, loc=(0.11, -0.165, 0.86), parent=body)
    # Trousseau de clés (Passe-Partout) à la ceinture (-X)
    add_beveled_box("Vig_Keys", col, m_gold, (0.07, 0.045, 0.14), bevel=0.01, loc=(-0.18, -0.16, 0.40), parent=body)

    build_arm_mesh("Vig", "L", col, rig["sh_l"], m_shirt, m_skin, short_sleeve=True)
    build_arm_mesh("Vig", "R", col, rig["sh_r"], m_shirt, m_skin, short_sleeve=True)

    # Journal plié sous le bras (+X)
    add_beveled_box("Vig_Paper", col, m_paper, (0.095, 0.26, 0.24), bevel=0.01, loc=(0.25, -0.02, 0.65), rot=(0, 0.14, 0), parent=body)

    build_sculpted_head("Vig", col, body, m_skin, m_white, m_iris, m_hair, m_iris, head_z=1.24, brow_tilt=0.14)
    add_beveled_box("Vig_HairBack", col, m_hair, (0.44, 0.30, 0.18), bevel=0.04, loc=(0, 0.08, 1.27), parent=body, triangulate=True)

    # Casquette de vigile bleu marine + badge doré
    add_cyl("Vig_CapBand", col, m_navy, 0.235, 0.245, 0.10, segs=12, loc=(0, 0, 1.44), parent=body)
    add_cyl("Vig_CapCrown", col, m_navy, 0.245, 0.31, 0.14, segs=12, loc=(0, 0.015, 1.53), rot=(-0.10, 0, 0), parent=body)
    add_beveled_box("Vig_CapVisor", col, m_belt, (0.31, 0.17, 0.032), bevel=0.008, loc=(0, -0.235, 1.39), rot=(0.24, 0, 0), parent=body)
    add_beveled_box("Vig_CapBadge", col, m_gold, (0.085, 0.035, 0.095), bevel=0.01, loc=(0, -0.26, 1.49), parent=body)
    return rig["root"]


def build_gardien_3d():
    col = get_or_create_col("Char_Gardien")
    m_skin = make_pbr_mat("Gar3D_Skin", (0.85, 0.69, 0.58, 1.0))
    m_coat = make_pbr_mat("Gar3D_Coat", (0.43, 0.48, 0.50, 1.0))
    m_vest = make_pbr_mat("Gar3D_Vest", (0.46, 0.42, 0.36, 1.0))
    m_pants = make_pbr_mat("Gar3D_Pants", (0.24, 0.23, 0.23, 1.0))
    m_shirt = make_pbr_mat("Gar3D_Shirt", (0.87, 0.85, 0.78, 1.0))
    m_tie = make_pbr_mat("Gar3D_Tie", (0.18, 0.18, 0.19, 1.0))
    m_hair = make_pbr_mat("Gar3D_Hair", (0.36, 0.37, 0.39, 1.0))
    m_silver = make_pbr_mat("Gar3D_Silver", (0.72, 0.73, 0.75, 1.0))
    m_book = make_pbr_mat("Gar3D_Book", (0.48, 0.33, 0.21, 1.0))
    m_pages = make_pbr_mat("Gar3D_Pages", (0.89, 0.85, 0.74, 1.0))
    m_white = make_pbr_mat("Gar3D_White", (0.95, 0.95, 0.95, 1.0))
    m_iris = make_pbr_mat("Gar3D_Iris", (0.13, 0.12, 0.12, 1.0))

    rig = create_rig_and_animate("Gardien", col, hip_x=0.13, shoulder_x=0.215, shoulder_z=0.92, hip_z=0.46)
    body = rig["body"]

    build_leg_mesh("Gar", "L", col, rig["hip_l"], m_pants, m_tie)
    build_leg_mesh("Gar", "R", col, rig["hip_r"], m_pants, m_tie)

    # Manteau long gris ardoise évasé + gilet
    torso_rings = [
        (0.45, 0.25, 0.18, 10, 0.0),
        (0.68, 0.23, 0.165, 10, 0.0),
        (0.95, 0.25, 0.17, 10, 0.0),
        (1.03, 0.14, 0.125, 10, 0.0),
    ]
    add_loft("Gar_Torso", col, m_coat, torso_rings, parent=body, triangulate=True)
    # Pans longs du manteau
    add_beveled_box("Gar_SkirtL", col, m_coat, (0.20, 0.34, 0.34), bevel=0.02, loc=(-0.16, 0.03, 0.36), parent=body, triangulate=True)
    add_beveled_box("Gar_SkirtR", col, m_coat, (0.20, 0.34, 0.34), bevel=0.02, loc=(0.16, 0.03, 0.36), parent=body, triangulate=True)
    add_beveled_box("Gar_SkirtBack", col, m_coat, (0.48, 0.10, 0.36), bevel=0.02, loc=(0.0, 0.16, 0.36), parent=body, triangulate=True)

    add_beveled_box("Gar_Vest", col, m_vest, (0.21, 0.05, 0.34), bevel=0.008, loc=(0, -0.155, 0.77), parent=body)
    add_beveled_box("Gar_Shirt", col, m_shirt, (0.12, 0.04, 0.14), bevel=0.006, loc=(0, -0.162, 0.94), parent=body)
    add_beveled_box("Gar_Tie", col, m_tie, (0.044, 0.03, 0.18), bevel=0.005, loc=(0, -0.178, 0.89), parent=body)

    build_arm_mesh("Gar", "L", col, rig["sh_l"], m_coat, m_skin, m_cuff=m_shirt)
    build_arm_mesh("Gar", "R", col, rig["sh_r"], m_coat, m_skin, m_cuff=m_shirt)

    # Épais registre relié sous le bras (+X)
    add_beveled_box("Gar_Register", col, m_book, (0.11, 0.28, 0.34), bevel=0.015, loc=(0.26, -0.02, 0.66), rot=(0, 0.16, 0), parent=body)
    add_beveled_box("Gar_RegPages", col, m_pages, (0.085, 0.045, 0.31), bevel=0.006, loc=(0.26, -0.155, 0.66), rot=(0, 0.16, 0), parent=body)

    build_sculpted_head("Gar", col, body, m_skin, m_white, m_iris, m_hair, m_iris, head_z=1.24, brow_tilt=0.16)
    build_sculpted_hair("Gar", col, body, m_hair, m_silver=m_silver, head_z=1.24, style="slick")
    return rig["root"]


def export_collection_glb(col_name, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    col = bpy.data.collections[col_name]
    for o in col.objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=True,
        export_animations=True,
        export_apply=False,
    )
    return filepath


def setup_studio_preview():
    scene = bpy.context.scene
    available_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in available_engines else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'

    # Fond studio gris clair (compatible toutes locales Blender via node.type)
    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    for n in world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value = (0.86, 0.88, 0.91, 1.0)
            n.inputs[1].default_value = 0.85

    # Caméra studio cadrant les 6 personnages complets
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -9.8, 0.95)
    cam_obj.rotation_euler = (math.radians(88.0), 0.0, 0.0)
    scene.camera = cam_obj

    # Éclairage 3 points studio doux
    key_data = bpy.data.lights.new("KeySun", type='SUN')
    key_data.energy = 2.6
    key = bpy.data.objects.new("KeySun", key_data)
    key.rotation_euler = (math.radians(48), math.radians(15), math.radians(-35))
    scene.collection.objects.link(key)

    fill_data = bpy.data.lights.new("FillSun", type='SUN')
    fill_data.energy = 0.9
    fill = bpy.data.objects.new("FillSun", fill_data)
    fill.rotation_euler = (math.radians(60), math.radians(-20), math.radians(125))
    scene.collection.objects.link(fill)


def build_and_export_all():
    clear_scene_safely()
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 24
    bpy.context.scene.frame_set(1)

    chars = [
        ("Char_General", "general.glb", build_general_3d()),
        ("Char_Ministre", "ministre.glb", build_ministre_3d()),
        ("Char_Directeur", "directeur.glb", build_directeur_3d()),
        ("Char_Boulanger", "boulanger.glb", build_boulanger_3d()),
        ("Char_Vigile", "vigile.glb", build_vigile_3d()),
        ("Char_Gardien", "gardien.glb", build_gardien_3d()),
    ]

    # Exporter chaque personnage centré à l'origine (0, 0, 0) en .glb
    exported = []
    for col_name, fname, root in chars:
        root.location = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        out = export_collection_glb(col_name, os.path.join(GLB_DIR, fname))
        exported.append(out)

    # Disposer en ligne pour le .blend + rendu de vérification studio
    for idx, (_, _, root) in enumerate(chars):
        root.location = ((idx - 2.5) * 1.15, 0.0, 0.0)
        root.rotation_euler = (0.0, 0.0, math.radians(-12.0))

    setup_studio_preview()
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    preview_path = os.path.join(PREVIEW_DIR, "personnages_3d_lineup.png")
    bpy.context.scene.render.filepath = preview_path
    bpy.ops.render.render(write_still=True)

    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    return {"exported_glb": exported, "preview": preview_path}


if __name__ == "__main__":
    build_and_export_all()
