extends Control
class_name ValcorneHUD
## HUD principal : Horloge discrète, Boucle #, Quartier, Palier d'anomalie,
## boutons rapides (Carnet [Tab], Métro [M], Attendre +30m) et toast de notifications.

signal notebook_requested
signal metro_requested

var clock_label: Label
var loop_label: Label
var district_label: Label
var anomaly_label: Label
var toast_box: VBoxContainer


func _ready() -> void:
	_build_ui()
	if TimeManager:
		TimeManager.time_changed.connect(func(_m, _s): _refresh())
	if GameState:
		GameState.state_changed.connect(_refresh)
		GameState.notification_requested.connect(_show_toast)
	if PuzzleGraph:
		PuzzleGraph.graph_updated.connect(_refresh)
	_refresh()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	# Barre supérieure
	var top_bar := PanelContainer.new()
	top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_bar.offset_bottom = 54
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.06, 0.10, 0.88)
	style.border_color = Color(0.75, 0.68, 0.45, 0.8)
	style.border_width_bottom = 2
	style.set_content_margin_all(10)
	top_bar.add_theme_stylebox_override("panel", style)
	add_child(top_bar)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 16)
	top_bar.add_child(hbox)

	clock_label = Label.new()
	clock_label.add_theme_font_size_override("font_size", 20)
	clock_label.modulate = Color(0.98, 0.88, 0.55)
	hbox.add_child(clock_label)

	loop_label = Label.new()
	loop_label.add_theme_font_size_override("font_size", 15)
	loop_label.modulate = Color(0.75, 0.85, 1.0)
	hbox.add_child(loop_label)

	district_label = Label.new()
	district_label.add_theme_font_size_override("font_size", 15)
	district_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hbox.add_child(district_label)

	anomaly_label = Label.new()
	anomaly_label.add_theme_font_size_override("font_size", 13)
	anomaly_label.modulate = Color(0.80, 0.62, 1.0)
	hbox.add_child(anomaly_label)

	var btn_wait := Button.new()
	btn_wait.text = "+30 min"
	btn_wait.pressed.connect(func(): TimeManager.wait_minutes(30))
	hbox.add_child(btn_wait)

	var btn_metro := Button.new()
	btn_metro.text = "Métro [M]"
	btn_metro.pressed.connect(func(): metro_requested.emit())
	hbox.add_child(btn_metro)

	var btn_carnet := Button.new()
	btn_carnet.text = "Carnet [Tab]"
	btn_carnet.pressed.connect(func(): notebook_requested.emit())
	hbox.add_child(btn_carnet)

	var btn_audio := Button.new()
	btn_audio.text = "🔊"
	btn_audio.tooltip_text = "Activer/Couper l'ambiance sonore"
	btn_audio.pressed.connect(func():
		if AudioManager:
			AudioManager.toggle_mute()
			btn_audio.text = "🔇" if AudioManager.muted else "🔊"
	)
	hbox.add_child(btn_audio)

	# Zone de notifications (toasts en haut à droite)
	toast_box = VBoxContainer.new()
	toast_box.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	toast_box.offset_left = -420
	toast_box.offset_right = -16
	toast_box.offset_top = 64
	toast_box.offset_bottom = 320
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toast_box.add_theme_constant_override("separation", 6)
	add_child(toast_box)

	# Aide commandes en bas à gauche
	var hint := Label.new()
	hint.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	hint.offset_left = 14
	hint.offset_top = -28
	hint.text = "ZQSD/Flèches : Déplacer  |  E / Espace : Interagir  |  Tab : Carnet & 84 Énigmes  |  M : Métro"
	hint.add_theme_font_size_override("font_size", 12)
	hint.modulate = Color(0.85, 0.85, 0.9, 0.75)
	add_child(hint)


func _refresh() -> void:
	if not TimeManager or not GameState:
		return
	clock_label.text = "%s  (%s)" % [TimeManager.get_time_string(), TimeManager.get_period_label()]
	var stats := PuzzleGraph.get_stats() if PuzzleGraph else {"solved": 0, "total": 84}
	loop_label.text = "BOUCLE %d  |  Énigmes %d/%d" % [GameState.loop_number, stats["solved"], stats["total"]]

	var d := DialogueManager.get_district(GameState.current_district) if DialogueManager else {}
	district_label.text = "📍 " + str(d.get("name", GameState.current_district))
	anomaly_label.text = "Anomalie %d/4" % GameState.anomaly_tier


func _show_toast(message: String, color: Color) -> void:
	var panel := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.06, 0.08, 0.12, 0.92)
	s.border_color = color
	s.border_width_left = 4
	s.set_content_margin_all(8)
	panel.add_theme_stylebox_override("panel", s)

	var lbl := Label.new()
	lbl.text = message
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.add_theme_font_size_override("font_size", 13)
	lbl.modulate = color
	panel.add_child(lbl)

	toast_box.add_child(panel)
	var tw := create_tween()
	tw.tween_interval(4.2)
	tw.tween_property(panel, "modulate:a", 0.0, 0.5)
	tw.tween_callback(panel.queue_free)
