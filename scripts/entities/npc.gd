extends StaticBody2D
class_name ValcorneNPC
## PNJ interactif avec spritesheet 4x4 (64x64/frame), horaire dynamique,
## Mémoire Résiduelle et anomalie visuelle des Correcteurs (pas d'ombre, désaturé).

@export var npc_id: String = "boulanger"
@export var district_id: String = "esplanade_centrale"
@export var always_visible_in_slice: bool = false
@export var facing_row: int = 0 # 0=down, 1=right, 2=up, 3=left

@onready var sprite: Sprite2D = $Sprite2D
@onready var shadow: Polygon2D = $Shadow
@onready var name_label: Label = $NameLabel

var npc_data: Dictionary = {}
var idle_timer: float = 0.0


func _ready() -> void:
	_setup_npc()
	if TimeManager:
		TimeManager.time_changed.connect(_on_time_changed)
	if GameState:
		GameState.state_changed.connect(_refresh_visibility)
	_refresh_visibility()


func _setup_npc() -> void:
	if not DialogueManager:
		return
	npc_data = DialogueManager.get_npc(npc_id)
	if npc_data.is_empty():
		return

	var spath: String = npc_data.get("sprite_path", "")
	if spath != "" and ResourceLoader.exists(spath):
		sprite.texture = load(spath)
		if npc_data.get("is_single_sprite", false):
			sprite.hframes = 1
			sprite.vframes = 1
			sprite.frame = 0
		else:
			sprite.hframes = 4
			sprite.vframes = 4
			sprite.frame = facing_row * 4

	if name_label:
		name_label.text = npc_data.get("name", npc_id)
		name_label.modulate = Color(npc_data.get("accent_color", "#ffffff"))

	# GDD 2.2 : Les Correcteurs n'ont aucune ombre au sol et restent désaturés
	if npc_id == "correcteur_vermeer":
		if shadow:
			shadow.visible = false
		if sprite:
			sprite.modulate = Color(0.82, 0.82, 0.86, 1.0)


func _process(delta: float) -> void:
	if not visible or npc_id == "correcteur_vermeer":
		return
	# Légère respiration / animation subtile sur la spritesheet
	if sprite and sprite.hframes == 4:
		idle_timer += delta
		var frame_offset := int(idle_timer * 2.0) % 2
		sprite.frame = facing_row * 4 + frame_offset


func _on_time_changed(_mins: int, _str: String) -> void:
	_refresh_visibility()


func _refresh_visibility() -> void:
	if always_visible_in_slice:
		var min_l := int(npc_data.get("min_loop", 1))
		var ok := (not GameState) or (GameState.loop_number >= min_l)
		visible = ok
		$CollisionShape2D.disabled = not ok
		return

	if not DialogueManager or not TimeManager:
		return
	var check := DialogueManager.is_npc_present(npc_id, district_id, TimeManager.current_minutes)
	visible = check["present"]
	$CollisionShape2D.disabled = not check["present"]


func get_prompt_text() -> String:
	var n: String = npc_data.get("name", npc_id)
	return "Parler à %s" % n


func interact(_player: Node) -> void:
	if not DialogueManager:
		return
	var payload := DialogueManager.build_npc_dialogue(npc_id)
	if not payload.is_empty():
		DialogueManager.start_dialogue(payload)
