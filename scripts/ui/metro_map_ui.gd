extends PanelContainer
class_name MetroMapUI
## Carte du Métro de Valcorne — 7 Zones Clés reliées (-15 min par trajet)

var list_box: VBoxContainer
var info_label: Label


func _ready() -> void:
	visible = false
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_CENTER)
	custom_minimum_size = Vector2(720, 480)
	offset_left = -360
	offset_right = 360
	offset_top = -240
	offset_bottom = 240

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.08, 0.13, 0.97)
	style.border_color = Color(0.55, 0.78, 0.95)
	style.set_border_width_all(3)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(18)
	add_theme_stylebox_override("panel", style)

	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	add_child(v)

	var header := HBoxContainer.new()
	v.add_child(header)
	var title := Label.new()
	title.text = "RÉSEAU MÉTRO DE VALCORNE — 7 QUARTIERS (-15 min / trajet)"
	title.add_theme_font_size_override("font_size", 18)
	title.modulate = Color(0.68, 0.88, 1.0)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)

	var close_btn := Button.new()
	close_btn.text = "Fermer [M]"
	close_btn.pressed.connect(func(): visible = false)
	header.add_child(close_btn)

	info_label = Label.new()
	info_label.text = "Sélectionnez une station du réseau Valcorne. Chaque trajet dure 15 minutes et affiche une brève."
	info_label.modulate = Color(0.78, 0.82, 0.9)
	v.add_child(info_label)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(scroll)

	list_box = VBoxContainer.new()
	list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_box.add_theme_constant_override("separation", 8)
	scroll.add_child(list_box)


func toggle() -> void:
	visible = not visible
	if visible:
		refresh()


func refresh() -> void:
	if not DialogueManager or not GameState:
		return
	for c in list_box.get_children():
		c.queue_free()

	var order := [
		"esplanade_centrale",
		"palais_legislatif",
		"etat_major",
		"archives_nationales",
		"tour_de_presse",
		"gare_centrale",
		"salle_des_horloges"
	]
	for did in order:
		var d := DialogueManager.get_district(did)
		if d.is_empty():
			continue
		var is_here := (GameState.current_district == did)
		var is_playable := bool(d.get("playable", false))
		var locked := bool(d.get("locked_by_verrous", false)) and (not PuzzleGraph.are_all_verrous_unlocked())

		var btn := Button.new()
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.custom_minimum_size = Vector2(0, 52)
		var tag := ""
		if is_here:
			tag = " [VOUS ÊTES ICI]"
		elif locked:
			tag = " [SCELLÉ — 3 Verrous Majeurs requis]"
		else:
			var cost := int(d.get("metro_cost_minutes", 15))
			tag = " [-%d min]" % cost if cost > 0 else " [HORS-TEMPS]"

		btn.text = "%s%s\n    %s" % [d["name"], tag, d["subtitle"]]
		btn.disabled = is_here or locked
		var target_id: String = did
		btn.pressed.connect(func():
			visible = false
			var cost := int(d.get("metro_cost_minutes", 15))
			if cost > 0:
				TimeManager.advance_time(cost, "Métro vers " + d["name"])
			var briefs: Array = d.get("ambient_briefs", [])
			if briefs.size() > 0:
				GameState.notify("Ⓜ [%s] %s" % [d["name"], briefs[randi() % briefs.size()]], Color(0.72, 0.88, 1.0))
			DialogueManager.request_district_change(target_id)
		)
		list_box.add_child(btn)
