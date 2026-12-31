extends Control
class_name DuelArenaUI
## Duel Rhétorique façon Undertale+ (GDD 3.5 & 6.3)
## Supporte les duels politiques classiques ET le Duel Inversé face au Gardien du Temps.

signal duel_finished(victory: bool, config: Dictionary)
signal ending_chosen(choice_break: bool)

var config: Dictionary = {}
var opponent_hp: int = 3
var opponent_max_hp: int = 3
var player_composure: int = 5
var player_max_composure: int = 5
var is_inverted: bool = false
var is_time_slow_mode: bool = false
var turn_index: int = 0
var in_dodge_phase: bool = false
var dodge_timer: float = 0.0
var spawn_timer: float = 0.0
var slow_next_wave: bool = false
var cursor_slow_timer: float = 0.0

var title_label: Label
var hp_label: Label
var taunt_label: RichTextLabel
var dodge_box: Control
var player_cursor: ColorRect
var projectiles_layer: Control
var actions_bar: HBoxContainer
var btn_confront: Button
var btn_anticipate: Button
var btn_observe: Button
var btn_yield: Button
var btn_maintain: Button
var btn_break: Button

var active_projectiles: Array = [] # Array of {node: Control, vel: Vector2}
var shake_time: float = 0.0


func _ready() -> void:
	visible = false
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)

	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.04, 0.07, 0.96)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var center := VBoxContainer.new()
	center.set_anchors_preset(Control.PRESET_CENTER)
	center.offset_left = -360
	center.offset_right = 360
	center.offset_top = -270
	center.offset_bottom = 270
	center.add_theme_constant_override("separation", 12)
	add_child(center)

	title_label = Label.new()
	title_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_label.add_theme_font_size_override("font_size", 22)
	center.add_child(title_label)

	hp_label = Label.new()
	hp_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hp_label.add_theme_font_size_override("font_size", 15)
	hp_label.modulate = Color(0.85, 0.88, 0.95)
	center.add_child(hp_label)

	var taunt_panel := PanelContainer.new()
	var tstyle := StyleBoxFlat.new()
	tstyle.bg_color = Color(0.09, 0.10, 0.15)
	tstyle.border_color = Color(0.85, 0.78, 0.55)
	tstyle.set_border_width_all(2)
	tstyle.set_content_margin_all(12)
	taunt_panel.add_theme_stylebox_override("panel", tstyle)
	center.add_child(taunt_panel)

	taunt_label = RichTextLabel.new()
	taunt_label.bbcode_enabled = true
	taunt_label.custom_minimum_size = Vector2(0, 62)
	taunt_label.add_theme_font_size_override("normal_font_size", 16)
	taunt_panel.add_child(taunt_label)

	# Boîte d'esquive Undertale+
	var box_holder := CenterContainer.new()
	center.add_child(box_holder)

	dodge_box = Panel.new()
	dodge_box.custom_minimum_size = Vector2(460, 230)
	dodge_box.clip_contents = true
	var dstyle := StyleBoxFlat.new()
	dstyle.bg_color = Color(0.02, 0.02, 0.04)
	dstyle.border_color = Color(0.95, 0.95, 0.95)
	dstyle.set_border_width_all(3)
	dodge_box.add_theme_stylebox_override("panel", dstyle)
	box_holder.add_child(dodge_box)

	projectiles_layer = Control.new()
	projectiles_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	dodge_box.add_child(projectiles_layer)

	player_cursor = ColorRect.new()
	player_cursor.size = Vector2(16, 16)
	player_cursor.color = Color(0.96, 0.82, 0.35)
	player_cursor.position = Vector2(222, 107)
	dodge_box.add_child(player_cursor)

	# Barre de commandes contextuelles
	actions_bar = HBoxContainer.new()
	actions_bar.alignment = BoxContainer.ALIGNMENT_CENTER
	actions_bar.add_theme_constant_override("separation", 10)
	center.add_child(actions_bar)

	btn_confront = _make_action_btn("CONFRONTER", _on_confront)
	btn_anticipate = _make_action_btn("ANTICIPER", _on_anticipate)
	btn_observe = _make_action_btn("OBSERVER", _on_observe)
	btn_yield = _make_action_btn("CÉDER", _on_yield)

	btn_maintain = _make_action_btn("MAINTENIR LA BOUCLE", func(): _finish_guardian_choice(false))
	btn_break = _make_action_btn("BRISER LA BOUCLE", func(): _finish_guardian_choice(true))
	btn_maintain.visible = false
	btn_break.visible = false


func _make_action_btn(label: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = label
	b.custom_minimum_size = Vector2(145, 42)
	b.add_theme_font_size_override("font_size", 14)
	b.pressed.connect(cb)
	actions_bar.add_child(b)
	return b


func start_duel(duel_config: Dictionary) -> void:
	config = duel_config
	is_inverted = bool(config.get("inverted", false))
	is_time_slow_mode = bool(config.get("time_slow_mode", false))
	opponent_max_hp = int(config.get("hp", 3))
	opponent_hp = opponent_max_hp
	player_max_composure = 5
	player_composure = player_max_composure
	turn_index = 0
	slow_next_wave = false
	cursor_slow_timer = 0.0
	_clear_projectiles()

	title_label.text = str(config.get("opponent_name", "DUEL RHÉTORIQUE"))
	title_label.modulate = config.get("accent", Color.WHITE)
	visible = true

	btn_confront.visible = not is_inverted
	btn_anticipate.visible = not is_inverted
	btn_observe.visible = not is_inverted
	btn_yield.visible = not is_inverted
	btn_maintain.visible = is_inverted
	btn_break.visible = is_inverted

	if is_inverted:
		btn_maintain.custom_minimum_size = Vector2(210, 48)
		btn_break.custom_minimum_size = Vector2(150, 36)

	_enter_player_phase()


func _enter_player_phase() -> void:
	in_dodge_phase = false
	_clear_projectiles()
	_set_buttons_disabled(false)
	_update_status_labels()

	var taunts: Array = config.get("taunts", ["« Prouvez ce que vous avancez ! »"])
	var line: String = taunts[mini(turn_index, taunts.size() - 1)]
	taunt_label.text = line

	if is_inverted:
		# GDD 6.3 : Le bouton MAINTENIR grossit et brille, BRISER rétrécit/vibre
		var boost := turn_index * 24
		btn_maintain.custom_minimum_size = Vector2(220 + boost, 50 + turn_index * 6)
		btn_maintain.modulate = Color(1.0, 0.90, 0.55)
		btn_break.custom_minimum_size = Vector2(maxi(115, 155 - turn_index * 10), 34)
		btn_break.modulate = Color(0.85, 0.55, 0.55)


func _enter_dodge_phase() -> void:
	in_dodge_phase = true
	dodge_timer = 4.6 if not is_inverted else 4.2
	spawn_timer = 0.2
	player_cursor.position = dodge_box.size * 0.5 - player_cursor.size * 0.5
	_set_buttons_disabled(true)
	if is_inverted:
		taunt_label.text = "[i]Les souvenirs doux traversent la boîte... ils ralentissent votre curseur sans vous blesser.[/i]"
	elif is_time_slow_mode:
		taunt_label.text = "[i][ANOMALIE] Les projectiles de M. Vermeer figent le temps ! Esquivez vers le bas/l'arrière pour briser sa boucle ![/i]"
	else:
		taunt_label.text = "[i]Esquivez les sophismes avec ZQSD / Flèches ![/i]"


func _set_buttons_disabled(dis: bool) -> void:
	for b in [btn_confront, btn_anticipate, btn_observe, btn_yield, btn_maintain, btn_break]:
		b.disabled = dis


func _update_status_labels() -> void:
	if is_inverted:
		hp_label.text = "LE VEILLEUR (Hors-Temps) — Tour %d | Choisissez votre camp ou résistez aux souvenirs" % (turn_index + 1)
	else:
		hp_label.text = "Assurance adverse : %d / %d   |   Votre Sang-froid : %d / %d" % [opponent_hp, opponent_max_hp, player_composure, player_max_composure]


func _on_confront() -> void:
	var dmg := 1
	if InventoryManager and (InventoryManager.has_item("O07") or InventoryManager.has_item("O12")):
		dmg = 2
	opponent_hp = maxi(0, opponent_hp - dmg)
	taunt_label.text = "[color=#6ee08e]Vous brandissez une preuve du Carnet ! (-%d Assurance adverse)[/color]" % dmg
	_check_post_action()


func _on_anticipate() -> void:
	if GameState and not GameState.future_quotes_unlocked.is_empty():
		opponent_hp = maxi(0, opponent_hp - 2)
		var opp_id: String = config.get("opponent_id", "")
		if opp_id != "":
			GameState.add_residual_memory(opp_id, 1)
		taunt_label.text = "[color=#ffd166]ANTICIPATION ! Vous récitez sa propre phrase avant qu'il ne la prononce ! (-2 Assurance)[/color]"
	else:
		opponent_hp = maxi(0, opponent_hp - 1)
		taunt_label.text = "[color=#ffd166]Vous anticipez son argumentaire (-1 Assurance). Enregistrez plus de citations ![/color]"
	_check_post_action()


func _on_observe() -> void:
	slow_next_wave = true
	player_composure = mini(player_max_composure, player_composure + 1)
	taunt_label.text = "[color=#8ecae6]Vous repérez une faille dans sa posture (+1 Sang-froid, prochaine vague ralentie).[/color]"
	_check_post_action()


func _on_yield() -> void:
	visible = false
	_clear_projectiles()
	if GameState:
		GameState.notify("Vous mettez fin au débat sans confrontation.", Color(0.8, 0.8, 0.85))
	duel_finished.emit(false, config)


func _check_post_action() -> void:
	_update_status_labels()
	if opponent_hp <= 0:
		_win_duel()
		return
	turn_index += 1
	await get_tree().create_timer(0.8).timeout
	if visible:
		_enter_dodge_phase()


func _win_duel() -> void:
	_set_buttons_disabled(true)
	taunt_label.text = "[color=#6ee08e][b]DÉFENSE RHÉTORIQUE BRISÉE ![/b][/color] Votre adversaire perd son calme."
	var pid: String = config.get("puzzle_on_win", "")
	if pid != "" and PuzzleGraph:
		PuzzleGraph.solve_puzzle(pid, true)
	if GameState:
		GameState.add_diplomatic_lever()
	await get_tree().create_timer(1.2).timeout
	visible = false
	_clear_projectiles()
	duel_finished.emit(true, config)


func _finish_guardian_choice(choice_break: bool) -> void:
	if is_inverted and turn_index < 2:
		# Laisser le Veilleur exposer au moins 2 vagues de souvenirs avant le choix définitif si souhaité,
		# mais GDD 6.3 dit : "À tout moment le joueur peut valider l'un ou l'autre choix" -> on valide direct !
		pass
	visible = false
	_clear_projectiles()
	if PuzzleGraph:
		PuzzleGraph.solve_puzzle("R07", true)
		PuzzleGraph.solve_puzzle("R08", true)
	ending_chosen.emit(choice_break)


func _process(delta: float) -> void:
	if not visible:
		return

	if is_inverted and not in_dodge_phase:
		# Légère vibration sur le bouton BRISER
		shake_time += delta * 28.0
		btn_break.position.y += sin(shake_time) * 0.35

	if not in_dodge_phase:
		return

	# Déplacement du curseur dans la boîte
	var dir := Vector2(
		Input.get_axis("ui_left", "ui_right"),
		Input.get_axis("ui_up", "ui_down")
	)
	if dir == Vector2.ZERO:
		if Input.is_key_pressed(KEY_D): dir.x += 1
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_Q): dir.x -= 1
		if Input.is_key_pressed(KEY_S): dir.y += 1
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_Z): dir.y -= 1

	var speed := 210.0
	if cursor_slow_timer > 0.0:
		cursor_slow_timer -= delta
		speed = 85.0
		player_cursor.color = Color(0.65, 0.85, 1.0)
	else:
		player_cursor.color = Color(0.96, 0.82, 0.35)

	if dir.length() > 0.01:
		player_cursor.position += dir.normalized() * speed * delta
		player_cursor.position.x = clampf(player_cursor.position.x, 4, dodge_box.size.x - player_cursor.size.x - 4)
		player_cursor.position.y = clampf(player_cursor.position.y, 4, dodge_box.size.y - player_cursor.size.y - 4)

	# Spawn des projectiles thématiques
	spawn_timer -= delta
	if spawn_timer <= 0.0:
		_spawn_word_projectile()
		spawn_timer = 0.55 if slow_next_wave else 0.38

	# Mise à jour & collisions
	var cursor_rect := Rect2(player_cursor.position, player_cursor.size)
	for i in range(active_projectiles.size() - 1, -1, -1):
		var p: Dictionary = active_projectiles[i]
		var node: Control = p["node"]
		node.position += p["vel"] * delta

		var prect := Rect2(node.position, node.size)
		if prect.intersects(cursor_rect):
			node.queue_free()
			active_projectiles.remove_at(i)
			if is_inverted:
				cursor_slow_timer = 1.2
			elif is_time_slow_mode:
				cursor_slow_timer = 1.0
				player_composure = maxi(0, player_composure - 1)
				_update_status_labels()
				if player_composure <= 0:
					_lose_duel()
					return
			else:
				player_composure = maxi(0, player_composure - 1)
				_update_status_labels()
				if player_composure <= 0:
					_lose_duel()
					return
			continue

		if node.position.x < -160 or node.position.x > dodge_box.size.x + 160 or node.position.y < -80 or node.position.y > dodge_box.size.y + 80:
			node.queue_free()
			active_projectiles.remove_at(i)

	dodge_timer -= delta
	if dodge_timer <= 0.0:
		slow_next_wave = false
		_enter_player_phase()


func _spawn_word_projectile() -> void:
	var words: Array = config.get("projectiles", ["SOPHISME", "DÉCRET"])
	var word: String = words[randi() % words.size()]

	var lbl := Label.new()
	lbl.text = word
	lbl.add_theme_font_size_override("font_size", 14)
	lbl.modulate = Color(0.95, 0.88, 0.60) if is_inverted else Color(1.0, 0.45, 0.45)
	projectiles_layer.add_child(lbl)
	lbl.size = Vector2(maxf(56.0, word.length() * 8.5), 22.0)

	var speed_mult := 0.58 if (slow_next_wave or is_inverted) else 1.0
	var side := randi() % 3
	var start_pos := Vector2.ZERO
	var vel := Vector2.ZERO
	if side == 0:
		start_pos = Vector2(-lbl.size.x, randf_range(12, dodge_box.size.y - 34))
		vel = Vector2(randf_range(130, 200), randf_range(-20, 20)) * speed_mult
	elif side == 1:
		start_pos = Vector2(dodge_box.size.x + 10, randf_range(12, dodge_box.size.y - 34))
		vel = Vector2(-randf_range(130, 200), randf_range(-20, 20)) * speed_mult
	else:
		start_pos = Vector2(randf_range(10, dodge_box.size.x - lbl.size.x), -24)
		vel = Vector2(randf_range(-25, 25), randf_range(105, 165)) * speed_mult

	lbl.position = start_pos
	active_projectiles.append({ "node": lbl, "vel": vel })


func _lose_duel() -> void:
	in_dodge_phase = false
	_clear_projectiles()
	taunt_label.text = "[color=#ff6666]Votre sang-froid cède face à la rhétorique officielle... Revenez mieux armé ![/color]"
	await get_tree().create_timer(1.2).timeout
	visible = false
	duel_finished.emit(false, config)


func _clear_projectiles() -> void:
	for p in active_projectiles:
		if is_instance_valid(p["node"]):
			p["node"].queue_free()
	active_projectiles.clear()
