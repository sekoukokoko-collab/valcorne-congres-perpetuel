extends SceneTree

const CLIPS = ["Idle", "Walk", "Run", "Talk"]

func _initialize() -> void:
    call_deferred("_check")

func _check() -> void:
    var standard := []
    var files := ["archiviste", "correcteur", "gardien", "general", "ministre", "directeur", "vigile", "boulanger", "claire_moreau", "medecin", "epicier", "voyageuse", "leo_marchand", "etudiant", "base"]
    for id in files:
        var scene := load("res://assets/models/characters/%s.glb" % id) as PackedScene
        var model := scene.instantiate()
        root.add_child(model)
        var anim := model.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
        var rig := model.find_children("*","Skeleton3D",true,false)[0] as Skeleton3D
        assert(rig.get_bone_count()==20)
        print(id," ",anim.get_animation_list())
        var signature := []
        for i in rig.get_bone_count():
            signature.append([rig.get_bone_name(i), rig.get_bone_parent(i), rig.get_bone_rest(i)])
        if standard.is_empty():
            standard=signature
        assert(standard==signature, id)
        for obj in model.find_children("*","MeshInstance3D",true,false):
            var mesh := obj as MeshInstance3D
            assert(mesh.skin and mesh.skin.get_bind_count()==20)
            var mat := mesh.get_active_material(0) as BaseMaterial3D
            assert(mat and mat.vertex_color_use_as_albedo)
            assert(mesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR].size()>0)
        for clip in CLIPS:
            assert(anim.has_animation(clip))
            assert(anim.get_animation(clip).loop_mode==Animation.LOOP_LINEAR)
            anim.play(clip)
            var duration := anim.get_animation(clip).length
            var poses := []
            for frame in 25:
                anim.seek(frame * duration/24.0, true)
                var pose := []
                for i in rig.get_bone_count():
                    var transform := rig.get_bone_global_pose(i)
                    assert(transform.is_finite())
                    pose.append(transform)
                poses.append(pose)
            var diff := 0.0
            var moving := 0
            for i in rig.get_bone_count():
                var start : Transform3D = poses[0][i]
                var end : Transform3D = poses[-1][i]
                diff=maxf(diff,start.origin.distance_to(end.origin))
                assert(start.basis.is_equal_approx(end.basis),id+" "+clip+" "+str(i))
                if not start.is_equal_approx(poses[7][i]): moving+=1
            assert(diff<0.0001 and moving>10,id+" "+clip+" "+str(diff)+" "+str(moving))
        model.free()
    print("OK • ",files.size()," modèles, ",files.size()*4," cycles, 25 poses par cycle")
    quit()

