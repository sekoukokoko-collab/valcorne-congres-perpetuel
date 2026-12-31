extends StaticBody2D
class_name ValcorneNPC
## PNJ interactif avec spritesheet 4x4 (64x64/frame), horaire dynamique,
## indicateurs flottants ([!], ⚔, ♥), pop-up de Mémoire Résiduelle
## et anomalie visuelle des Correcteurs (pas d'ombre, désaturé).

@export var npc_id: String = "boulanger"
@export var district_id: String = "esplanade_centrale"
@export var always_visible_in_slice: bool = false
@export var facing_row: int = 0 # 0=down, 1=right, 2=up, 3=left

@onready var sprite: Sprite2D = $Sprite2D
@onready var shadow: Polygon2D = $Shadow
@onready var name_label: Label = $NameLabel

var npc_data: Dictionary = {}
var idle_timer: float = 0.0
var status_badge: Label
var badge_base_y: float = -78.0

const HUMAN_MOMENT_BY_NPC := {
	"boulanger": "moment_henri_1m14",
	"directeur": "moment_directeur_tampon",
	"vigile": "moment_kael_croises",
	"claire_moreau": "moment_claire_une",
	"leo_marchand": "moment_leo_pulls",
	"general_vane": "moment_vane_oies"
}


func _ready() -> void:
	_setup_npc()
	_create_status_badge()
	if TimeManager:
		TimeManager.time_changed.connect(_on_time_changed)
	if GameState:
		GameState.state_changed.connect(_refresh_visibility)
		GameState.residual_memory_changed.connect(_on_residual_memory_changed)
	if PuzzleGraph:
		PuzzleGraph.graph_updated.connect(_refresh_status_badge)
	_refresh_visibility()


func _create_status_badge() -> void:
	status_badge = Label.new()
	status_badge.position = Vector2(-50, badge_base_y)
	status_badge.size = Vector2(100, 22)
	status_badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_badge.add_theme_font_size_override("font_size", 12)
	status_badge.add_theme_color_override("font_outline_color", Color(0.03, 0.03, 0.07, 1.0))
	status_badge.add_theme_constant_override("outline_size", 4)
	status_badge.visible = false
	add_child(status_badge)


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
	if not visible:
		return
	idle_timer += delta
	if status_badge and status_badge.visible:
		status_badge.position.y = badge_base_y + sin(idle_timer * 4.5) * 3.0
	if npc_id == "correcteur_vermeer":
		return
	if sprite and sprite.hframes == 4:
		var frame_offset := int(idle_timer * 2.0) % 2
		sprite.frame = facing_row * 4 + frame_offset


func _on_time_changed(_mins: int, _str: String) -> void:
	_refresh_visibility()


func _on_residual_memory_changed(changed_npc: String, new_level: int) -> void:
	if changed_npc != npc_id or not visible:
		return
	_spawn_memory_popup("✦ Mémoire Niv.%d" % new_level)
	_refresh_status_badge()


func _spawn_memory_popup(txt: String) -> void:
	var pop := Label.new()
	pop.text = txt
	pop.position = Vector2(-70, -96)
	pop.size = Vector2(140, 22)
	pop.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pop.modulate = Color(1.0, 0.78, 0.35)
	pop.add_theme_font_size_override("font_size", 12)
	pop.add_theme_color_override("font_outline_color", Color(0.03, 0.03, 0.07))
	pop.add_theme_constant_override("outline_size", 4)
	add_child(pop)
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(pop, "position:y", -132.0, 1.4)
	tw.tween_property(pop, "modulate:a", 0.0, 1.4)
	tw.chain().tween_callback(pop.queue_free)


func _refresh_visibility() -> void:
	if always_visible_in_slice:
		var min_l := int(npc_data.get("min_loop", 1))
		var ok := (not GameState) or (GameState.loop_number >= min_l)
		visible = ok
		$CollisionShape2D.disabled = not ok
		_refresh_status_badge()
		return

	if not DialogueManager or not TimeManager:
		return
	var check := DialogueManager.is_npc_present(npc_id, district_id, TimeManager.current_minutes)
	visible = check["present"]
	$CollisionShape2D.disabled = not check["present"]
	_refresh_status_badge()


func _refresh_status_badge() -> void:
	if not status_badge or not visible:
		return
	var tag := ""
	var col := Color(1.0, 0.90, 0.45)

	if PuzzleGraph:
		for p in PuzzleGraph.get_puzzles_for_target("duel", npc_id):
			if not PuzzleGraph.is_solved(p["id"]) and PuzzleGraph.can_solve(p["id"], false)["ok"]:
				tag = "⚔ DUEL"
				col = Color(1.0, 0.45, 0.45)
				break
		if tag == "":
			for p in PuzzleGraph.get_puzzles_for_target("npc", npc_id):
				if not PuzzleGraph.is_solved(p["id"]) and PuzzleGraph.can_solve(p["id"], false)["ok"]:
					tag = "[!]"
					col = Color(1.0, 0.88, 0.42)
					break

	if tag == "" and GameState and HUMAN_MOMENT_BY_NPC.has(npc_id):
		var mid: String = HUMAN_MOMENT_BY_NPC[npc_id]
		var can_show := (npc_id != "general_vane") or GameState.get_residual_memory("general_vane") >= 2 or (PuzzleGraph and PuzzleGraph.is_solved("B04"))
		if can_show and not GameState.has_human_moment(mid):
			tag = "♥"
			col = Color(0.55, 0.96, 0.72)

	if tag == "" and GameState:
		var mem := GameState.get_residual_memory(npc_id)
		if mem >= 1:
			tag = "✦ %d/5" % mem
			col = Color(0.86, 0.72, 1.0)

	status_badge.visible = tag != ""
	status_badge.text = tag
	status_badge.modulate = col


func get_prompt_text() -> String:
	var n: String = npc_data.get("name", npc_id)
	return "Parler à %s" % n


func interact(_player: Node) -> void:
	if not DialogueManager:
		return
	var payload := DialogueManager.build_npc_dialogue(npc_id)
	if not payload.is_empty():
		DialogueManager.start_dialogue(payload)
