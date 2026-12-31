extends Control
class_name TitleScreenUI
## Écran Titre de Valcorne — Le Congrès Perpétuel (3 emplacements de sauvegarde)

signal start_game_requested(is_new_game: bool)

var slots_box: VBoxContainer


func _ready() -> void:
	_build_ui()
	refresh_slots()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)

	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.04, 0.05, 0.09, 0.98)
	add_child(bg)

	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.offset_left = -380
	v.offset_right = 380
	v.offset_top = -270
	v.offset_bottom = 270
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 14)
	add_child(v)

	var over := Label.new()
	over.text = "VALCORNE, MARDI 14 OCTOBRE — 08h00"
	over.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	over.add_theme_font_size_override("font_size", 14)
	over.modulate = Color(0.68, 0.80, 0.95)
	v.add_child(over)

	var title := Label.new()
	title.text = "LE CONGRÈS PERPÉTUEL"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 42)
	title.modulate = Color(0.96, 0.85, 0.50)
	v.add_child(title)

	var sub := Label.new()
	sub.text = "RPG d'Enquête Systémique • Boucle Temporelle • 84 Énigmes Interactives"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_font_size_override("font_size", 15)
	sub.modulate = Color(0.82, 0.84, 0.90)
	v.add_child(sub)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 8)
	v.add_child(spacer)

	slots_box = VBoxContainer.new()
	slots_box.add_theme_constant_override("separation", 8)
	v.add_child(slots_box)

	var quote := Label.new()
	quote.text = "« L'histoire est une boucle. Allez-vous avoir le courage d'aller dans l'inconnu ? »"
	quote.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	quote.add_theme_font_size_override("font_size", 14)
	quote.modulate = Color(0.75, 0.72, 0.62)
	v.add_child(quote)


func refresh_slots() -> void:
	if not slots_box:
		return
	for c in slots_box.get_children():
		c.queue_free()

	for slot in range(1, 4):
		var info := GameState.get_slot_summary(slot) if GameState else {"exists": false}
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_theme_constant_override("separation", 8)
		slots_box.add_child(row)

		var main_btn := Button.new()
		main_btn.custom_minimum_size = Vector2(460, 46)
		main_btn.add_theme_font_size_override("font_size", 15)
		var slot_idx: int = slot
		if info.get("exists", false):
			var mins := int(info.get("time", 480))
			var tstr := "%02dh%02d" % [(mins / 60) % 24, mins % 60]
			main_btn.text = "SLOT %d — Continuer (Boucle %d • %s • %d/84 énigmes)" % [
				slot_idx, int(info.get("loop", 1)), tstr, int(info.get("solved", 0))
			]
			main_btn.pressed.connect(func():
				if AudioManager and AudioManager.has_method("play_sfx"):
					AudioManager.play_sfx("ui_click")
				if GameState:
					GameState.switch_slot(slot_idx)
				visible = false
				start_game_requested.emit(false)
			)
			row.add_child(main_btn)

			var del_btn := Button.new()
			del_btn.text = "↺ Neuf"
			del_btn.tooltip_text = "Effacer ce slot et recommencer en Boucle 1"
			del_btn.custom_minimum_size = Vector2(88, 46)
			del_btn.pressed.connect(func():
				if GameState:
					GameState.active_slot = slot_idx
					GameState.reset_full_save(true)
				visible = false
				start_game_requested.emit(true)
			)
			row.add_child(del_btn)
		else:
			main_btn.text = "SLOT %d — Nouvelle Enquête (Boucle 1)" % slot_idx
			main_btn.pressed.connect(func():
				if AudioManager and AudioManager.has_method("play_sfx"):
					AudioManager.play_sfx("ui_click")
				if GameState:
					GameState.active_slot = slot_idx
				visible = false
				start_game_requested.emit(true)
			)
			row.add_child(main_btn)
