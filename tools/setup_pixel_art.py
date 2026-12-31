import bpy
import math
import os

# ==============================================================================
# CONFIGURATION GLOBALE — VALCORNE (LE CONGRÈS PERPÉTUEL)
# ==============================================================================
PIXELS_PER_UNIT = 64       # 64 px/m -> persos 64x64, Café 256x256, Palais 320x256
TILES_WIDTH = 1
TILES_HEIGHT = 1
CAMERA_TILT_DEG = 58.0     # Vue RPG 3/4 (montre bien visages & façades)
OUTPUT_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/sprites"


def setup_pixel_art_scene(tiles_w=1, tiles_h=1, ppu=PIXELS_PER_UNIT, cam_target=(0.0, 0.0, 0.0), tilt_deg=CAMERA_TILT_DEG, enable_outline=True, line_thickness=1.2):
    scene = bpy.context.scene

    # 1. Moteur EEVEE
    available_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    if 'BLENDER_EEVEE_NEXT' in available_engines:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    else:
        scene.render.engine = 'BLENDER_EEVEE'

    # 2. Résolution exacte & transparence
    scene.render.resolution_x = int(tiles_w * ppu)
    scene.render.resolution_y = int(tiles_h * ppu)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    # 3. Anti-aliasing minimal pour pixels nets
    scene.render.filter_size = 0.01
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 1
    if hasattr(scene.eevee, "taa_samples"):
        scene.eevee.taa_samples = 1

    # 4. Color Management Standard
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    # 5. Contours noirs nets via Freestyle
    scene.render.use_freestyle = enable_outline
    if enable_outline:
        scene.render.line_thickness_mode = 'ABSOLUTE'
        scene.render.line_thickness = line_thickness
        view_layer = bpy.context.view_layer
        view_layer.use_freestyle = True
        fs = view_layer.freestyle_settings
        fs.crease_angle = math.radians(125.0)
        if not fs.linesets:
            ls = fs.linesets.new("PixelOutline")
        else:
            ls = fs.linesets[0]
        ls.select_silhouette = True
        ls.select_border = True
        ls.select_crease = True
        ls.select_contour = True
        ls.select_external_contour = True
        ls.linestyle.color = (0.04, 0.03, 0.04)
        ls.linestyle.thickness = line_thickness
        ls.linestyle.alpha = 1.0

    # 6. Caméra Orthographique
    cam_data = bpy.data.cameras.get("PixelCam") or bpy.data.cameras.new("PixelCam")
    cam_obj = bpy.data.objects.get("PixelCam")
    if not cam_obj:
        cam_obj = bpy.data.objects.new("PixelCam", cam_data)
        scene.collection.objects.link(cam_obj)

    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(tiles_w, tiles_h)
    tx, ty, tz = cam_target
    dist = 12.0
    tilt_rad = math.radians(tilt_deg)
    cam_obj.location = (tx, ty - dist * math.sin(tilt_rad), tz + dist * math.cos(tilt_rad))
    cam_obj.rotation_euler = (tilt_rad, 0.0, 0.0)
    scene.camera = cam_obj

    # 7. Lumière Soleil nette calibrée pour le Toon 3 tons
    light_data = bpy.data.lights.get("PixelSun") or bpy.data.lights.new("PixelSun", type='SUN')
    light_obj = bpy.data.objects.get("PixelSun")
    if not light_obj:
        light_obj = bpy.data.objects.new("PixelSun", light_data)
        scene.collection.objects.link(light_obj)

    light_data.energy = 1.65
    light_data.angle = 0.0
    light_obj.rotation_euler = (math.radians(52), math.radians(18), math.radians(-38))

    print(f"[OK] Scène configurée : {int(tiles_w*ppu)}x{int(tiles_h*ppu)}px (ortho_scale={cam_data.ortho_scale}, outline={enable_outline})")


def create_pixel_toon_material(name, base_color=(0.35, 0.65, 0.3, 1.0), shadow_factor=0.62, highlight_factor=1.18):
    """Crée un matériau Toon 3 tons (ombre, ton moyen, lumière) fidèle au style low-poly facetté."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (650, 0)

    diffuse = nodes.new('ShaderNodeBsdfDiffuse')
    diffuse.location = (-220, 0)
    diffuse.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)

    s2rgb = nodes.new('ShaderNodeShaderToRGB')
    s2rgb.location = (0, 0)

    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (220, 0)
    ramp.color_ramp.interpolation = 'CONSTANT'

    r, g, b, a = base_color
    # Ombre
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (r * shadow_factor, g * shadow_factor, b * shadow_factor, a)

    # Ton moyen
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = (r, g, b, a)

    # Lumière
    hi = ramp.color_ramp.elements.new(0.64)
    hi.color = (min(1.0, r * highlight_factor), min(1.0, g * highlight_factor), min(1.0, b * highlight_factor), a)

    emission = nodes.new('ShaderNodeEmission')
    emission.location = (470, 0)

    links.new(diffuse.outputs['BSDF'], s2rgb.inputs['Shader'])
    links.new(s2rgb.outputs['Color'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], emission.inputs['Color'])
    links.new(emission.outputs['Emission'], out.inputs['Surface'])

    return mat


def render_4_directions(target_obj_name, prefix="hero", tiles_w=1, tiles_h=1, ppu=PIXELS_PER_UNIT, cam_target=(0.0, 0.0, 0.52), out_dir=OUTPUT_DIR, tilt_deg=CAMERA_TILT_DEG, line_thickness=1.1):
    """Fait tourner un objet/personnage sur 4 angles (Bas, Droite, Haut, Gauche) et exporte les PNG."""
    obj = bpy.data.objects.get(target_obj_name)
    if not obj:
        print(f"[ERREUR] Objet '{target_obj_name}' introuvable.")
        return []

    setup_pixel_art_scene(tiles_w=tiles_w, tiles_h=tiles_h, ppu=ppu, cam_target=cam_target, tilt_deg=tilt_deg, enable_outline=True, line_thickness=line_thickness)
    out_path = bpy.path.abspath(out_dir) if out_dir.startswith("//") else out_dir
    os.makedirs(out_path, exist_ok=True)

    directions = [("down", 0), ("right", 90), ("up", 180), ("left", 270)]
    orig_rot_z = obj.rotation_euler.z
    rendered = []

    for label, angle in directions:
        obj.rotation_euler.z = math.radians(angle)
        filepath = os.path.join(out_path, f"{prefix}_{label}.png")
        bpy.context.scene.render.filepath = filepath
        bpy.ops.render.render(write_still=True)
        rendered.append(filepath)

    obj.rotation_euler.z = orig_rot_z
    print(f"[OK] 4 directions exportées dans : {out_path}")
    return rendered


def render_spritesheet(
    target_obj_name,
    prefix="hero",
    frame_start=1,
    frame_end=4,
    tiles_w=1,
    tiles_h=1,
    ppu=PIXELS_PER_UNIT,
    cam_target=(0.0, 0.0, 0.52),
    out_dir=OUTPUT_DIR,
    tilt_deg=CAMERA_TILT_DEG,
    line_thickness=1.1,
):
    """
    Rend une animation sur 4 directions (4 lignes x N colonnes) et assemble
    automatiquement une Spritesheet PNG prête pour AnimatedSprite2D dans Godot.
    Ordre des lignes (de haut en bas) : down, right, up, left.
    """
    obj = bpy.data.objects.get(target_obj_name)
    if not obj:
        print(f"[ERREUR] Objet '{target_obj_name}' introuvable.")
        return None

    scene = bpy.context.scene
    setup_pixel_art_scene(
        tiles_w=tiles_w,
        tiles_h=tiles_h,
        ppu=ppu,
        cam_target=cam_target,
        tilt_deg=tilt_deg,
        enable_outline=True,
        line_thickness=line_thickness,
    )

    frame_w = scene.render.resolution_x
    frame_h = scene.render.resolution_y
    frames = list(range(frame_start, frame_end + 1))
    directions = [("down", 0), ("right", 90), ("up", 180), ("left", 270)]

    num_cols = len(frames)
    num_rows = len(directions)
    sheet_w = frame_w * num_cols
    sheet_h = frame_h * num_rows

    out_path = bpy.path.abspath(out_dir) if out_dir.startswith("//") else out_dir
    os.makedirs(out_path, exist_ok=True)
    tmp_file = os.path.join(out_path, "_tmp_frame.png")

    # Buffer RGBA plat (Blender stocke les pixels de bas en haut)
    sheet_pixels = [0.0] * (sheet_w * sheet_h * 4)
    orig_rot_z = obj.rotation_euler.z
    orig_frame = scene.frame_current

    for row_idx, (label, angle) in enumerate(directions):
        obj.rotation_euler.z = math.radians(angle)
        # Inverser l'index vertical pour que row_idx=0 (down) soit tout en haut
        dst_y_base = (num_rows - 1 - row_idx) * frame_h

        for col_idx, f in enumerate(frames):
            scene.frame_set(f)
            scene.render.filepath = tmp_file
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(tmp_file)
            src_pixels = list(img.pixels)
            dst_x_base = col_idx * frame_w

            for y in range(frame_h):
                src_start = y * frame_w * 4
                src_end = src_start + frame_w * 4
                dst_start = ((dst_y_base + y) * sheet_w + dst_x_base) * 4
                sheet_pixels[dst_start:dst_start + frame_w * 4] = src_pixels[src_start:src_end]

            bpy.data.images.remove(img)

    # Restauration de la scène
    obj.rotation_euler.z = orig_rot_z
    scene.frame_set(orig_frame)
    if os.path.exists(tmp_file):
        os.remove(tmp_file)

    # Création et sauvegarde de la Spritesheet finale
    sheet_name = f"{prefix}_spritesheet.png"
    sheet_file = os.path.join(out_path, sheet_name)
    sheet_img = bpy.data.images.new(sheet_name, width=sheet_w, height=sheet_h, alpha=True)
    sheet_img.pixels[:] = sheet_pixels
    sheet_img.filepath_raw = sheet_file
    sheet_img.file_format = 'PNG'
    sheet_img.save()
    bpy.data.images.remove(sheet_img)

    print(f"[OK] Spritesheet générée : {sheet_file} ({sheet_w}x{sheet_h}px, {num_cols} cols x {num_rows} rows)")
    return sheet_file
