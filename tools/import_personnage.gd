@tool
extends EditorScenePostImport

# Les GLB utilisent une palette par sommet. Conserver les couleurs en réimportation.
func _post_import(scene: Node) -> Object:
    for obj in scene.find_children("*","MeshInstance3D",true,false):
        var mesh := obj as MeshInstance3D
        for index in mesh.mesh.get_surface_count():
            var mat := mesh.mesh.surface_get_material(index) as BaseMaterial3D
            if mat:
                mat.vertex_color_use_as_albedo = true
                mat.vertex_color_is_srgb = false
    for obj in scene.find_children("*","AnimationPlayer",true,false):
        var player := obj as AnimationPlayer
        for clip in ["Idle","Walk","Run","Talk"]:
            if player.has_animation(clip):
                player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
    return scene

