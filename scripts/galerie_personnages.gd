extends Node3D
## Atelier autonome. Lancer cette scène avec F6.
const ROLES = [
    ["archiviste", "L’Archiviste"],["correcteur", "M. Vermeer"],["gardien", "Le Veilleur"],
    ["general", "Général Vane"],["ministre", "Armand Delcour"],["directeur", "Directeur du protocole"],
    ["vigile", "Sébastien Kael"],["boulanger", "Henri"],["claire_moreau", "Claire Moreau"],
    ["medecin", "Le médecin"],["epicier", "L’épicier"],["voyageuse", "La voyageuse"],
    ["leo_marchand", "Léo Marchand"],["etudiant", "L’étudiant"],["base", "Mannequin"]
]
const ACTIONS = ["Idle","Walk","Run","Talk"]
const LIBELLES = ["Repos","Marche","Course","Discussion"]
const INK = Color("282b35")
var page := 0
var action := 0
var angle := 0.0
var paused := false
var subjects: Array[Node3D] = []
var players: Array[AnimationPlayer] = []
var captions: Array[Label] = []
var buttons: Array[Button] = []
var count: Label
var pause_button: Button
var controls := CanvasLayer.new()
var camera := Camera3D.new()

func _ready() -> void:
    var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("e6e2d9")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("fff7f2")
    env.ambient_light_energy = 0.50
    get_viewport().msaa_3d = Viewport.MSAA_4X
    camera.environment = env
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.keep_aspect = Camera3D.KEEP_WIDTH
    camera.size = 4.85
    camera.position = Vector3(0,1.07,7)
    camera.rotation_degrees.x = -2.0
    add_child(camera)
    camera.current = true
    for i in 2:
        var light := DirectionalLight3D.new()
        light.rotation_degrees = Vector3(-42,-32,0) if i==0 else Vector3(-28,140,0)
        light.light_energy = 0.98 if i==0 else .6
        add_child(light)
    if DisplayServer.get_name() != "headless":
        _ink()
    add_child(controls)
    _caption("V A L C O R N E     /     PERSONNAGES",40,18,344,16,HORIZONTAL_ALIGNMENT_LEFT)
    count = _caption("",535,18,210,15)
    _button("‹  Précédents",913,14,146,_turn.bind(-1))
    _button("Suivants  ›",1071,14,160,_turn.bind(1))
    for i in 3:
        captions.append(_caption("",i*412+42,603,372,20))
    for i in 4:
        buttons.append(_button(LIBELLES[i],40+146*i,658,138,_animate.bind(i)))
    pause_button = _button("Pause",638,658,132,_pause)
    _caption("Glisser pour tourner   ·   R pour recentrer",796,661,444,15,HORIZONTAL_ALIGNMENT_RIGHT)
    _turn(0)

func _caption(text: String,x:int,y:int,w:int,size:int,align:=HORIZONTAL_ALIGNMENT_CENTER) -> Label:
    var label := Label.new()
    label.text = text
    label.horizontal_alignment = align
    label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    label.position = Vector2(x,y)
    label.size = Vector2(w,34)
    label.add_theme_font_size_override("font_size",size)
    label.add_theme_color_override("font_color",INK)
    controls.add_child(label)
    return label

func _button(text:String,x:int,y:int,w:int,event:Callable) -> Button:
    var button := Button.new()
    button.text = text
    button.position = Vector2(x,y)
    button.size = Vector2(w,40)
    button.focus_mode = Control.FOCUS_NONE
    for state in ["normal","hover","pressed","disabled"]:
        var box := StyleBoxFlat.new()
        box.bg_color = Color("963e2b") if state=="disabled" else INK if state=="normal" else Color("505264")
        box.set_corner_radius_all(5)
        button.add_theme_stylebox_override(state,box)
        button.add_theme_color_override("font_"+state+"_color",Color.WHITE)
    controls.add_child(button)
    button.pressed.connect(event)
    return button

func _turn(step:int) -> void:
    page = posmod(page+step,5)
    for subject in subjects: subject.queue_free()
    subjects.clear()
    players.clear()
    count.text = "PLANCHE    %02d    /    05" % (page+1)
    for i in 3:
        var role: Array = ROLES[3*page+i]
        var model := (load("res://assets/models/characters/"+role[0]+".glb") as PackedScene).instantiate() as Node3D
        add_child(model)
        subjects.append(model)
        model.position.x = 1.56*(i-1)
        model.rotation.y = angle
        captions[i].text = role[1]
        players.append(model.find_children("*","AnimationPlayer",true,false)[0])
        if role[0]!="correcteur":
            var shadow := MeshInstance3D.new()
            var disk := CylinderMesh.new()
            disk.top_radius = .38
            disk.bottom_radius = .38
            disk.height = .008
            var mat := StandardMaterial3D.new()
            mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
            mat.albedo_color = Color("bbb5ad")
            disk.material = mat
            shadow.mesh = disk
            model.add_child(shadow)
            shadow.position.y = -.008
    _animate(action)

func _animate(index:int) -> void:
    action = index
    for i in buttons.size(): buttons[i].disabled = i==index
    for player in players:
        player.play(ACTIONS[index],.12)
        player.speed_scale = 0 if paused else 1

func _pause() -> void:
    paused = not paused
    pause_button.text = "Reprendre" if paused else "Pause"
    for player in players: player.speed_scale = 0 if paused else 1

func _unhandled_input(event:InputEvent) -> void:
    if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
        angle += event.relative.x*.012
    if event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_LEFT: _turn(-1)
            KEY_RIGHT: _turn(1)
            KEY_SPACE: _pause()
            KEY_R: angle=0
            KEY_1,KEY_2,KEY_3,KEY_4: _animate(event.keycode-KEY_1)
    for subject in subjects: subject.rotation.y = angle


# Trait fin autour des silhouettes et des objets en relief, à partir de la profondeur.
func _ink() -> void:
    var screen := MeshInstance3D.new()
    var quad := QuadMesh.new()
    quad.size = Vector2(2,2)
    var mat := ShaderMaterial.new()
    mat.shader = Shader.new()
    mat.shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, fog_disabled;
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
void vertex() { POSITION = vec4(VERTEX.xy,1.0,1.0); }
void fragment() {
    vec2 p = vec2(1.45) / VIEWPORT_SIZE;
    float z = texture(depth, SCREEN_UV).r;
    float edge = 0.0;
    for (int i=0; i<4; i++) {
        vec2 shift = i==0 ? vec2(p.x,0.) : i==1 ? vec2(0.,p.y) : i==2 ? vec2(-p.x,0.) : vec2(0.,-p.y);
        float other = texture(depth, SCREEN_UV+shift).r;
        edge = max(edge, z-other);
    }
    ALBEDO=vec3(.044,.018,.012);
    ALPHA = z>0.0 ? smoothstep(.000009,.000052,edge)*.6 : 0.;
}
"""
    quad.material = mat
    screen.mesh = quad
    screen.extra_cull_margin = 64
    camera.add_child(screen)
    screen.position.z = -1

