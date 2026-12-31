extends Control
class_name PauseMenuUI
## Menu Pause de Valcorne — Reprendre, Sauvegarder, Paramètres (Audio / Plein écran / Commandes),
## Crédits et Retour à l'Écran Titre.

signal return_to_title_requested

var main_panel: PanelContainer
var settings_panel: PanelContainer
var credits_panel: PanelContainer
var status_lbl: Label


func _ready() -> void:
	visible = false
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)

	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.02, 0.03, 0.06, 0.78)
	add_child(dim)

	main_panel = _make_card(440, 440)
	add_child(main_panel)
	_populate_main()

	settings_panel = _make_card(540, 460)
	settings_panel.visible = false
	add_child(settings_panel)
	_populate_settings()

	credits_panel = _make_card(560, 420)
	credits_panel.visible = false
	add_child(credits_panel)
	_populate_credits()


func _make_card(w: float, h: float) -> PanelContainer:
	var p := PanelContainer.new()
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.offset_left = -w * 0.5
	p.offset_right = w * 0.5
	p.offset_top = -h * 0.5
	p.offset_bottom = h * 0.5
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.06, 0.07, 0.11, 0.98)
	s.border_color = Color(0.88, 0.78, 0.50)
	s.set_border_width_all(3)
	s.set_corner_radius_all(8)
	s.set_content_margin_all(22)
	p.add_theme_stylebox_override("panel", s)
	return p


func _populate_main() -> void:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	main_panel.add_child(v)

	var t := Label.new()
	t.text = "PAUSE — VALCORNE"
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 24)
	t.modulate = Color(0.96, 0.85, 0.50)
	v.add_child(t)

	status_lbl = Label.new()
	status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_lbl.add_theme_font_size_override("font_size", 13)
	status_lbl.modulate = Color(0.68, 0.88, 0.98)
	v.add_child(status_lbl)

	_add_btn(v, "▶ Reprendre l'enquête [Échap]", func(): close())
	_add_btn(v, "💾 Sauvegarder maintenant", func():
		if GameState:
			GameState.save_game()
			status_lbl.text = "✔ Sauvegardé dans l'emplacement %d !" % GameState.active_slot
	)
	_add_btn(v, "⚙ Paramètres (Audio / Affichage / Commandes)", func(): _show_sub(settings_panel))
	_add_btn(v, "★ Crédits", func(): _show_sub(credits_panel))
	_add_btn(v, "↩ Retour à l'Écran Titre", func():
		if GameState:
			GameState.save_game()
		close()
		return_to_title_requested.emit()
	)
	_add_btn(v, "✕ Quitter Valcorne", func():
		if GameState:
			GameState.save_game()
		get_tree().quit()
	)


func _populate_settings() -> void:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	settings_panel.add_child(v)

	var t := Label.new()
	t.text = "PARAMÈTRES"
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 22)
	t.modulate = Color(0.96, 0.85, 0.50)
	v.add_child(t)

	var master_sl := _add_slider(v, "Volume général", AudioManager.master_volume if AudioManager else 0.85)
	var music_sl := _add_slider(v, "Musique", AudioManager.music_volume if AudioManager else 0.70)
	var sfx_sl := _add_slider(v, "Bruitages & Horloge", AudioManager.sfx_volume if AudioManager else 0.85)

	var apply_audio := func(_val: float):
		if AudioManager:
			AudioManager.set_volumes(master_sl.value, music_sl.value, sfx_sl.value)
	master_sl.value_changed.connect(apply_audio)
	music_sl.value_changed.connect(apply_audio)
	sfx_sl.value_changed.connect(apply_audio)

	var fs_btn := CheckButton.new()
	fs_btn.text = "Mode Plein Écran"
	fs_btn.button_pressed = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	fs_btn.toggled.connect(func(on: bool):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if on else DisplayServer.WINDOW_MODE_WINDOWED)
	)
	v.add_child(fs_btn)

	var ctrl := Label.new()
	ctrl.text = "Commandes :\n• ZQSD / Flèches : Déplacer l'Archiviste\n• E / Espace : Interagir & Parler\n• Tab : Carnet de Persistance (84 Énigmes)\n• M : Plan du Métro  |  Échap : Pause / Fermer"
	ctrl.add_theme_font_size_override("font_size", 13)
	ctrl.modulate = Color(0.78, 0.84, 0.92)
	v.add_child(ctrl)

	_add_btn(v, "← Retour", func(): _show_sub(main_panel))


func _populate_credits() -> void:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	credits_panel.add_child(v)

	var t := Label.new()
	t.text = "CRÉDITS — VALCORNE"
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 22)
	t.modulate = Color(0.96, 0.85, 0.50)
	v.add_child(t)

	var body := RichTextLabel.new()
	body.bbcode_enabled = true
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.text = """[center]
[b]VALCORNE — LE CONGRÈS PERPÉTUEL[/b]
RPG d'Enquête Systémique à Boucle Temporelle

[color=#ffd166]Conception, Univers & Direction Artistique[/color]
Projet Valcorne

[color=#ffd166]Architecture Narrative & 84 Énigmes[/color]
Graphe de Corrélation • 3 Verrous à double chemin • 5 Duels Rhétoriques

[color=#ffd166]Moteur & Outils[/color]
Godot Engine 4 • Blender 3D • Synthèse Audio Procédurale

[i]« L'histoire est une boucle. Allez-vous avoir le courage d'aller dans l'inconnu ? »[/i]
[/center]"""
	v.add_child(body)

	_add_btn(v, "← Retour", func(): _show_sub(main_panel))


func _add_btn(parent: Control, label: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = label
	b.custom_minimum_size = Vector2(0, 42)
	b.pressed.connect(func():
		if AudioManager and AudioManager.has_method("play_sfx"):
			AudioManager.play_sfx("ui_click")
		cb.call()
	)
	parent.add_child(b)
	return b


func _add_slider(parent: Control, title: String, init_val: float) -> HSlider:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var lbl := Label.new()
	lbl.text = title
	lbl.custom_minimum_size = Vector2(180, 0)
	row.add_child(lbl)
	var sl := HSlider.new()
	sl.min_value = 0.0
	sl.max_value = 1.0
	sl.step = 0.05
	sl.value = init_val
	sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(sl)
	return sl


func _show_sub(target: PanelContainer) -> void:
	main_panel.visible = (target == main_panel)
	settings_panel.visible = (target == settings_panel)
	credits_panel.visible = (target == credits_panel)


func open() -> void:
	visible = true
	_show_sub(main_panel)
	if GameState:
		status_lbl.text = "Emplacement %d • Boucle %d • %s" % [
			GameState.active_slot,
			GameState.loop_number,
			TimeManager.get_time_string() if TimeManager else "08h00"
		]


func close() -> void:
	visible = false


func toggle() -> void:
	if visible:
		close()
	else:
		open()
