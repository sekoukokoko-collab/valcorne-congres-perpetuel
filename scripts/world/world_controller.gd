extends Node2D
class_name WorldController
## Orchestrateur principal (scène main.tscn) :
## Gère l'Écran Titre (3 slots), les 7 quartiers jouables, la teinte horaire dynamique,
## le HUD, les Dialogues multi-pages, les Mini-Jeux d'Énigmes (PuzzleModalUI),
## le Carnet de Persistance, le Métro, les 5 Duels Rhétoriques, la Pause et le Reset / Double Bilan.

@onready var district_container: Node2D = $DistrictContainer
@onready var ambient_tint: CanvasModulate = $AmbientTint
@onready var ui_layer: CanvasLayer = $UILayer

var hud: ValcorneHUD
var dialogue_box: DialogueBoxUI
var puzzle_modal: PuzzleModalUI
var notebook_ui: NotebookUI
var metro_map_ui: MetroMapUI
var duel_arena: DuelArenaUI
var reset_overlay: LoopResetOverlay
var pause_menu: PauseMenuUI
var title_screen: TitleScreenUI
var fade_rect: ColorRect
var fade_label: Label
var is_transitioning: bool = false

var active_district_node: Node = null


func _ready() -> void:
	_setup_ui()
	_connect_signals()
	_load_district(GameState.current_district if GameState else "esplanade_centrale")
	_update_ambient_tint()


func _setup_ui() -> void:
	hud = ValcorneHUD.new()
	ui_layer.add_child(hud)

	dialogue_box = DialogueBoxUI.new()
	ui_layer.add_child(dialogue_box)

	puzzle_modal = PuzzleModalUI.new()
	ui_layer.add_child(puzzle_modal)

	notebook_ui = NotebookUI.new()
	ui_layer.add_child(notebook_ui)

	metro_map_ui = MetroMapUI.new()
	ui_layer.add_child(metro_map_ui)

	duel_arena = DuelArenaUI.new()
	ui_layer.add_child(duel_arena)

	reset_overlay = LoopResetOverlay.new()
	ui_layer.add_child(reset_overlay)

	pause_menu = PauseMenuUI.new()
	ui_layer.add_child(pause_menu)

	title_screen = TitleScreenUI.new()
	ui_layer.add_child(title_screen)

	fade_rect = ColorRect.new()
	fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	fade_rect.color = Color(0.02, 0.02, 0.05, 0.0)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_layer.add_child(fade_rect)

	fade_label = Label.new()
	fade_label.set_anchors_preset(Control.PRESET_CENTER)
	fade_label.offset_left = -340
	fade_label.offset_right = 340
	fade_label.offset_top = -24
	fade_label.offset_bottom = 24
	fade_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	fade_label.add_theme_font_size_override("font_size", 24)
	fade_label.modulate = Color(0.96, 0.85, 0.50, 0.0)
	fade_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_layer.add_child(fade_label)

	hud.notebook_requested.connect(func():
		if not is_modal_open():
			notebook_ui.toggle()
	)
	hud.metro_requested.connect(func():
		if not is_modal_open():
			metro_map_ui.toggle()
	)
	duel_arena.ending_chosen.connect(func(choice_break: bool):
		if AudioManager:
			AudioManager.clear_forced_music()
		reset_overlay.show_double_bilan(choice_break)
	)
	duel_arena.visibility_changed.connect(func():
		if not duel_arena.visible and AudioManager:
			AudioManager.clear_forced_music()
	)
	reset_overlay.reset_sequence_completed.connect(func():
		_load_district("esplanade_centrale")
		_update_ambient_tint()
		if StoryManager and GameState:
			StoryManager.play_loop_intro(GameState.loop_number)
	)
	pause_menu.return_to_title_requested.connect(func():
		title_screen.refresh_slots()
		title_screen.visible = true
	)
	title_screen.start_game_requested.connect(_on_start_game)


func _connect_signals() -> void:
	if TimeManager:
		TimeManager.time_changed.connect(func(_m, _s): _update_ambient_tint())
		TimeManager.midnight_reached.connect(_on_midnight_reached)
	if DialogueManager:
		DialogueManager.duel_requested.connect(_on_duel_requested)
		DialogueManager.district_change_requested.connect(_on_district_change_requested)
	if StoryManager:
		StoryManager.puzzle_modal_requested.connect(_on_puzzle_modal_requested)


func _on_start_game(is_new_game: bool) -> void:
	if is_new_game and GameState:
		GameState.reset_full_save(true)
	_load_district(GameState.current_district if GameState else "esplanade_centrale")
	_update_ambient_tint()
	if AudioManager:
		AudioManager.refresh_context_music()
	if StoryManager and GameState:
		StoryManager.play_loop_intro(GameState.loop_number)


func is_modal_open() -> bool:
	return title_screen.visible or pause_menu.visible or duel_arena.visible or reset_overlay.visible or puzzle_modal.visible


func _load_district(district_id: String) -> void:
	if active_district_node:
		active_district_node.queue_free()
		active_district_node = null

	var d := DialogueManager.get_district(district_id) if DialogueManager else {}
	var scene_path: String = d.get("scene_path", "res://scenes/districts/esplanade_centrale.tscn")
	if not ResourceLoader.exists(scene_path):
		scene_path = "res://scenes/districts/esplanade_centrale.tscn"

	var packed: PackedScene = load(scene_path)
	if packed:
		active_district_node = packed.instantiate()
		district_container.add_child(active_district_node)
		if GameState:
			GameState.current_district = district_id
			GameState.state_changed.emit()
		if AudioManager:
			AudioManager.refresh_context_music()


func _update_ambient_tint() -> void:
	if ambient_tint and TimeManager:
		ambient_tint.color = TimeManager.get_ambient_tint()


func _on_midnight_reached() -> void:
	if AudioManager:
		AudioManager.play_sfx("midnight_slam")
	TimeManager.reset_to_morning()
	GameState.trigger_loop_reset()
	reset_overlay.play_midnight_reset(GameState.loop_number)


func _on_duel_requested(duel_config: Dictionary) -> void:
	if AudioManager:
		AudioManager.set_forced_music("duel")
	duel_arena.start_duel(duel_config)


func _on_puzzle_modal_requested(puzzle_id: String, challenge_config: Dictionary) -> void:
	puzzle_modal.open_puzzle(puzzle_id, challenge_config)


func _on_district_change_requested(district_id: String) -> void:
	if is_transitioning:
		return
	is_transitioning = true
	if AudioManager:
		AudioManager.play_sfx("metro")
	var d := DialogueManager.get_district(district_id) if DialogueManager else {}
	fade_label.text = "%s  —  %s" % [str(d.get("name", district_id)).to_upper(), TimeManager.get_time_string() if TimeManager else "08h00"]
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(fade_rect, "color:a", 1.0, 0.25)
	tw.tween_property(fade_label, "modulate:a", 1.0, 0.22)
	await tw.finished
	_load_district(district_id)
	await get_tree().create_timer(0.18).timeout
	var tw_out := create_tween()
	tw_out.set_parallel(true)
	tw_out.tween_property(fade_rect, "color:a", 0.0, 0.35)
	tw_out.tween_property(fade_label, "modulate:a", 0.0, 0.30)
	await tw_out.finished
	is_transitioning = false


func open_metro_map() -> void:
	metro_map_ui.toggle()


func _unhandled_input(event: InputEvent) -> void:
	if title_screen.visible or duel_arena.visible or reset_overlay.visible or puzzle_modal.visible:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if pause_menu.visible:
				pause_menu.close()
			elif notebook_ui.visible:
				notebook_ui.visible = false
			elif metro_map_ui.visible:
				metro_map_ui.visible = false
			else:
				pause_menu.open()
			get_viewport().set_input_as_handled()
		elif pause_menu.visible:
			return
		elif event.keycode == KEY_TAB:
			metro_map_ui.visible = false
			notebook_ui.toggle()
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_M and not DialogueManager.is_dialogue_active:
			notebook_ui.visible = false
			metro_map_ui.toggle()
			get_viewport().set_input_as_handled()
