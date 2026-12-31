extends Control
class_name DuelArenaUI
## Duel Rhétorique façon Undertale+ — 5 mécaniques de boss uniques :
## - Delcour  : Maquillage comptable (projectiles qui bifurquent à 90° à mi-course)
## - Claire   : Bandeaux BREAKING NEWS pleine largeur avec brèche à traverser
## - Vane     : Salves radar radiales + Échos Dorés de CONTRE-PREUVE à attraper
## - Vermeer  : Cycles Gel du Temps + Rembobinage (les projectiles repartent en arrière)
## - Veilleur : Duel Inversé — arène dorée qui se resserre + souvenirs gravitants (ou Route Froide)

signal duel_finished(victory: bool, config: Dictionary)
signal ending_chosen(choice_break: bool)

const DEFAULT_BOX_SIZE := Vector2(460, 230)

var config: Dictionary = {}
var boss_pattern: String = "generic"
var cold_route: bool = false
var opponent_hp: int = 3
var opponent_max_hp: int = 3
var player_composure: int = 5
var player_max_composure: int = 5
var is_inverted: bool = false
var is_time_slow_mode: bool = false
var turn_index: int = 0
var in_dodge_phase: bool = false
var dodge_timer: float = 0.0
var dodge_duration: float = 4.8
var spawn_timer: float = 0.0
var slow_next_wave: bool = false
var cursor_slow_timer: float = 0.0
var invuln_timer: float = 0.0
var box_shake_timer: float = 0.0
var box_base_pos: Vector2 = Vector2.ZERO
var phase_elapsed: float = 0.0

# État spécifique Vermeer (0 = normal, 1 = figé, 2 = rembobinage)
var vermeer_state: int = 0
var vermeer_cycle_timer: float = 0.0

var title_label: Label
var hp_label: Label
var mechanic_label: Label
var taunt_label: RichTextLabel
var dodge_progress: ProgressBar
var box_holder: CenterContainer
var dodge_box: Panel
var dodge_box_style: StyleBoxFlat
var hit_flash: ColorRect
var player_cursor: ColorRect
var projectiles_layer: Control
var actions_bar: HBoxContainer
var btn_confront: Button
var btn_anticipate: Button
var btn_observe: Button
var btn_yield: Button
var btn_maintain: Button
var btn_break: Button

# Array of {node: Control, vel: Vector2, kind: String, age: float, switch_at: float, switched: bool, base_vel: Vector2}
var active_projectiles: Array = []
var shake_time: float = 0.0


func _ready() -> void:
	visible = false
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)

	var bg := ColorRect.new()
	bg.color = Color(0.03, 0.03, 0.06, 0.97)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var center := VBoxContainer.new()
	center.set_anchors_preset(Control.PRESET_CENTER)
	center.offset_left = -380
	center.offset_right = 380
	center.offset_top = -300
	center.offset_bottom = 300
	center.add_theme_constant_override("separation", 10)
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

	mechanic_label = Label.new()
	mechanic_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mechanic_label.add_theme_font_size_override("font_size", 12)
	mechanic_label.modulate = Color(0.74, 0.82, 0.96)
	center.add_child(mechanic_label)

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
	taunt_label.add_theme_font_size_override("normal_font_size", 15)
	taunt_panel.add_child(taunt_label)

	# Boîte d'esquive Undertale+
	box_holder = CenterContainer.new()
	box_holder.custom_minimum_size = Vector2(480, 240)
	center.add_child(box_holder)

	dodge_box = Panel.new()
	dodge_box.custom_minimum_size = DEFAULT_BOX_SIZE
	dodge_box.clip_contents = true
	dodge_box_style = StyleBoxFlat.new()
	dodge_box_style.bg_color = Color(0.02, 0.02, 0.04)
	dodge_box_style.border_color = Color(0.95, 0.95, 0.95)
	dodge_box_style.set_border_width_all(3)
	dodge_box.add_theme_stylebox_override("panel", dodge_box_style)
	box_holder.add_child(dodge_box)

	projectiles_layer = Control.new()
	projectiles_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	dodge_box.add_child(projectiles_layer)

	player_cursor = ColorRect.new()
	player_cursor.size = Vector2(16, 16)
	player_cursor.color = Color(0.96, 0.82, 0.35)
	player_cursor.position = Vector2(222, 107)
	dodge_box.add_child(player_cursor)

	hit_flash = ColorRect.new()
	hit_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	hit_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hit_flash.color = Color(1, 0.2, 0.2, 0.0)
	dodge_box.add_child(hit_flash)

	dodge_progress = ProgressBar.new()
	dodge_progress.custom_minimum_size = Vector2(460, 10)
	dodge_progress.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	dodge_progress.show_percentage = false
	dodge_progress.visible = false
	center.add_child(dodge_progress)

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
	b.custom_minimum_size = Vector2(148, 42)
	b.add_theme_font_size_override("font_size", 14)
	b.pressed.connect(func():
		if AudioManager and AudioManager.has_method("play_sfx"):
			AudioManager.play_sfx("ui_click")
		cb.call()
	)
	actions_bar.add_child(b)
	return b


func start_duel(duel_config: Dictionary) -> void:
	config = duel_config
	boss_pattern = str(config.get("boss_pattern", "generic"))
	cold_route = bool(config.get("cold_route", false))
	is_inverted = bool(config.get("inverted", false))
	is_time_slow_mode = bool(config.get("time_slow_mode", false))
	opponent_max_hp = int(config.get("hp", 3))
	opponent_hp = opponent_max_hp
	player_max_composure = 5
	player_composure = player_max_composure
	turn_index = 0
	slow_next_wave = false
	cursor_slow_timer = 0.0
	invuln_timer = 0.0
	box_shake_timer = 0.0
	vermeer_state = 0
	vermeer_cycle_timer = 0.0
	dodge_box.custom_minimum_size = DEFAULT_BOX_SIZE
	dodge_box_style.border_color = config.get("accent", Color.WHITE)
	_clear_projectiles()

	title_label.text = str(config.get("opponent_name", "DUEL RHÉTORIQUE"))
	title_label.modulate = config.get("accent", Color.WHITE)
	mechanic_label.text = str(config.get("mechanic_hint", ""))
	visible = true

	btn_confront.visible = not is_inverted
	btn_anticipate.visible = not is_inverted
	btn_observe.visible = not is_inverted
	btn_yield.visible = not is_inverted
	btn_maintain.visible = is_inverted
	btn_break.visible = is_inverted

	if is_inverted:
		btn_maintain.text = "PRENDRE LE REGISTRE (FROID)" if cold_route else "MAINTENIR LA BOUCLE"
		btn_break.text = "BRISER MALGRÉ TOUT" if cold_route else "BRISER LA BOUCLE"
		btn_maintain.custom_minimum_size = Vector2(220, 48)
		btn_break.custom_minimum_size = Vector2(170, 38)

	_enter_player_phase()


func _enter_player_phase() -> void:
	in_dodge_phase = false
	dodge_progress.visible = false
	dodge_box.custom_minimum_size = DEFAULT_BOX_SIZE
	dodge_box_style.border_color = config.get("accent", Color.WHITE)
	_clear_projectiles()
	_set_buttons_disabled(false)
	_update_status_labels()

	var taunts: Array = config.get("taunts", ["« Prouvez ce que vous avancez ! »"])
	var line: String = taunts[mini(turn_index, taunts.size() - 1)]
	taunt_label.text = line

	if is_inverted:
		var boost := turn_index * 20
		btn_maintain.custom_minimum_size = Vector2(220 + boost, 48 + turn_index * 5)
		btn_maintain.modulate = Color(0.95, 0.45, 0.45) if cold_route else Color(1.0, 0.90, 0.55)
		btn_break.custom_minimum_size = Vector2(maxi(130, 170 - turn_index * 10), 36)
		btn_break.modulate = Color(0.85, 0.55, 0.55)


func _enter_dodge_phase() -> void:
	in_dodge_phase = true
	phase_elapsed = 0.0
	dodge_duration = 5.2 if boss_pattern in ["vermeer", "vane"] else (4.5 if is_inverted else 4.8)
	dodge_timer = dodge_duration
	dodge_progress.max_value = dodge_duration
	dodge_progress.value = dodge_duration
	dodge_progress.visible = true
	spawn_timer = 0.25
	vermeer_state = 0
	vermeer_cycle_timer = 1.4
	player_cursor.position = dodge_box.size * 0.5 - player_cursor.size * 0.5
	box_base_pos = dodge_box.position
	_set_buttons_disabled(true)

	match boss_pattern:
		"delcour":
			taunt_label.text = "[color=#6ea8fe][i]MAQUILLAGE COMPTABLE : méfiez-vous, ses chiffres bifurquent à 90° ![/i][/color]"
		"claire":
			taunt_label.text = "[color=#ff9e64][i]BREAKING NEWS : glissez-vous dans la brèche des bandeaux de presse ![/i][/color]"
		"vane":
			taunt_label.text = "[color=#ff6b6b][i]RADAR ROUGE : esquivez les salves et attrapez les ★ ÉCHOS DORÉS pour contre-attaquer ![/i][/color]"
		"vermeer":
			taunt_label.text = "[color=#c285ff][i]REMBOBINAGE : M. Vermeer va figer puis inverser ses projectiles ![/i][/color]"
		"gardien":
			taunt_label.text = "[color=#ffd166][i]Les souvenirs doux gravitent tandis que l'arène se resserre...[/i][/color]"
		_:
			taunt_label.text = "[i]Esquivez les sophismes avec ZQSD / Flèches ![/i]"


func _set_buttons_disabled(dis: bool) -> void:
	for b in [btn_confront, btn_anticipate, btn_observe, btn_yield, btn_maintain, btn_break]:
		b.disabled = dis


func _update_status_labels() -> void:
	if is_inverted:
		hp_label.text = "LE VEILLEUR (Hors-Temps) — Tour %d | Choisissez votre camp ou traversez les souvenirs" % (turn_index + 1)
	else:
		var hearts := ""
		for i in range(player_max_composure):
			hearts += "♥" if i < player_composure else "♡"
		hp_label.text = "Assurance adverse : %d / %d   |   Sang-froid : %s" % [opponent_hp, opponent_max_hp, hearts]


func _flash_arena(col: Color) -> void:
	hit_flash.color = col
	var tw := create_tween()
	tw.tween_property(hit_flash, "color:a", 0.0, 0.28)


func _on_confront() -> void:
	var dmg := 1
	if InventoryManager and (InventoryManager.has_item("O07") or InventoryManager.has_item("O12")):
		dmg = 2
	opponent_hp = maxi(0, opponent_hp - dmg)
	_flash_arena(Color(0.45, 0.95, 0.65, 0.25))
	taunt_label.text = "[color=#6ee08e]Vous brandissez une preuve du Carnet ! (-%d Assurance adverse)[/color]" % dmg
	_check_post_action()


func _on_anticipate() -> void:
	if GameState and not GameState.future_quotes_unlocked.is_empty():
		opponent_hp = maxi(0, opponent_hp - 2)
		var opp_id: String = config.get("opponent_id", "")
		if opp_id != "":
			GameState.add_residual_memory(opp_id, 1)
		_flash_arena(Color(1.0, 0.85, 0.35, 0.30))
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
	await get_tree().create_timer(0.75).timeout
	if visible:
		_enter_dodge_phase()


func _win_duel() -> void:
	in_dodge_phase = false
	dodge_progress.visible = false
	_set_buttons_disabled(true)
	_clear_projectiles()
	if AudioManager and AudioManager.has_method("play_sfx"):
		AudioManager.play_sfx("duel_win")
	_flash_arena(Color(0.45, 0.95, 0.65, 0.40))
	taunt_label.text = "[color=#6ee08e][b]DÉFENSE RHÉTORIQUE BRISÉE ![/b][/color] Votre adversaire perd son calme."
	var pid: String = config.get("puzzle_on_win", "")
	if pid != "" and PuzzleGraph:
		PuzzleGraph.solve_puzzle(pid, true)
	if GameState:
		GameState.add_diplomatic_lever()
	await get_tree().create_timer(1.2).timeout
	visible = false
	duel_finished.emit(true, config)


func _finish_guardian_choice(choice_break: bool) -> void:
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
		shake_time += delta * 28.0
		btn_break.position.y += sin(shake_time) * 0.35

	if box_shake_timer > 0.0:
		box_shake_timer -= delta
		dodge_box.position = box_base_pos + Vector2(randf_range(-5, 5), randf_range(-5, 5))
		if box_shake_timer <= 0.0:
			dodge_box.position = box_base_pos

	if not in_dodge_phase:
		return

	phase_elapsed += delta
	dodge_timer -= delta
	dodge_progress.value = maxf(0.0, dodge_timer)

	# Arène qui se resserre doucement pour Le Veilleur
	if boss_pattern == "gardien":
		var shrink := clampf(phase_elapsed / dodge_duration, 0.0, 1.0)
		dodge_box.custom_minimum_size = DEFAULT_BOX_SIZE.lerp(Vector2(330, 165), shrink)

	# Cycle Gel du Temps + Rembobinage pour M. Vermeer
	if boss_pattern == "vermeer":
		vermeer_cycle_timer -= delta
		if vermeer_cycle_timer <= 0.0:
			vermeer_state = (vermeer_state + 1) % 3
			if vermeer_state == 1: # FIGÉ
				vermeer_cycle_timer = 0.48
				dodge_box_style.border_color = Color(0.82, 0.55, 1.0)
				taunt_label.text = "[color=#c285ff][b]⏸ TEMPS FIGÉ — PRÉPAREZ-VOUS AU REMBOBINAGE ![/b][/color]"
			elif vermeer_state == 2: # REMBOBINAGE
				vermeer_cycle_timer = 0.95
				dodge_box_style.border_color = Color(0.55, 0.90, 1.0)
				taunt_label.text = "[color=#72efdd][b]◀◀ REMBOBINAGE — LES PROJECTILES REPARTENT EN ARRIÈRE ![/b][/color]"
			else:
				vermeer_cycle_timer = 1.45
				dodge_box_style.border_color = config.get("accent", Color.WHITE)
				taunt_label.text = "[color=#c285ff][i]Protocole en cours... esquivez ![/i][/color]"

	# Déplacement du curseur
	var dir := Vector2(
		Input.get_axis("ui_left", "ui_right"),
		Input.get_axis("ui_up", "ui_down")
	)
	if dir == Vector2.ZERO:
		if Input.is_key_pressed(KEY_D): dir.x += 1
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_Q): dir.x -= 1
		if Input.is_key_pressed(KEY_S): dir.y += 1
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_Z): dir.y -= 1

	var speed := 225.0
	if cursor_slow_timer > 0.0:
		cursor_slow_timer -= delta
		speed = 92.0
		player_cursor.color = Color(0.65, 0.85, 1.0)
	else:
		player_cursor.color = Color(0.96, 0.82, 0.35)

	if invuln_timer > 0.0:
		invuln_timer -= delta
		player_cursor.modulate.a = 0.35 if int(invuln_timer * 18.0) % 2 == 0 else 1.0
	else:
		player_cursor.modulate.a = 1.0

	if dir.length() > 0.01:
		player_cursor.position += dir.normalized() * speed * delta
	player_cursor.position.x = clampf(player_cursor.position.x, 4, dodge_box.size.x - player_cursor.size.x - 4)
	player_cursor.position.y = clampf(player_cursor.position.y, 4, dodge_box.size.y - player_cursor.size.y - 4)

	# Spawn spécifique par boss
	if not (boss_pattern == "vermeer" and vermeer_state != 0):
		spawn_timer -= delta
		if spawn_timer <= 0.0:
			_spawn_boss_wave()

	# Mise à jour & collisions
	var cursor_rect := Rect2(player_cursor.position, player_cursor.size)
	for i in range(active_projectiles.size() - 1, -1, -1):
		var p: Dictionary = active_projectiles[i]
		var node: Control = p["node"]
		p["age"] += delta

		var move_vel: Vector2 = p["vel"]

		# Mécanique Delcour : bifurcation comptable à mi-course !
		if boss_pattern == "delcour" and p["kind"] == "bend" and not p["switched"] and p["age"] >= p["switch_at"]:
			p["switched"] = true
			var target_y := 1.0 if player_cursor.position.y > node.position.y else -1.0
			p["vel"] = Vector2(p["vel"].x * 0.25, target_y * 165.0 * (0.65 if slow_next_wave else 1.0))
			move_vel = p["vel"]
			if node is Label:
				node.text = "12,4 % !"
				node.modulate = Color(1.0, 0.80, 0.35)

		# Mécanique Veilleur : douce attraction vers le cœur
		if boss_pattern == "gardien":
			var to_player := (player_cursor.position - node.position).normalized()
			p["vel"] = p["vel"].lerp(to_player * 95.0, delta * 0.9)
			move_vel = p["vel"]

		# Mécanique Vermeer : Gel / Rembobinage
		if boss_pattern == "vermeer":
			if vermeer_state == 1:
				move_vel = Vector2.ZERO
			elif vermeer_state == 2:
				move_vel = -p["vel"] * 0.95

		node.position += move_vel * delta

		var prect := Rect2(node.position, node.size)
		if prect.intersects(cursor_rect):
			var kind: String = p["kind"]
			node.queue_free()
			active_projectiles.remove_at(i)
			if kind == "counter":
				# Écho Doré de Vane -> contre-attaque !
				if AudioManager and AudioManager.has_method("play_sfx"):
					AudioManager.play_sfx("puzzle_ok")
				opponent_hp = maxi(0, opponent_hp - 1)
				_flash_arena(Color(0.45, 0.95, 0.65, 0.35))
				taunt_label.text = "[color=#6ee08e][b]★ CONTRE-PREUVE CAPTURÉE ![/b] L'orgueil de Vane se fissure (-1 Assurance) ![/color]"
				_update_status_labels()
				if opponent_hp <= 0:
					_win_duel()
					return
			elif is_inverted:
				cursor_slow_timer = 1.15
				_flash_arena(Color(1.0, 0.88, 0.45, 0.16))
			elif invuln_timer <= 0.0:
				invuln_timer = 0.72
				box_shake_timer = 0.25
				if is_time_slow_mode:
					cursor_slow_timer = 0.85
				if AudioManager and AudioManager.has_method("play_sfx"):
					AudioManager.play_sfx("duel_hit")
				_flash_arena(Color(1.0, 0.25, 0.25, 0.38))
				player_composure = maxi(0, player_composure - 1)
				_update_status_labels()
				if player_composure <= 0:
					_lose_duel()
					return
			continue

		if node.position.x < -520 or node.position.x > dodge_box.size.x + 520 or node.position.y < -120 or node.position.y > dodge_box.size.y + 120:
			node.queue_free()
			active_projectiles.remove_at(i)

	if dodge_timer <= 0.0:
		slow_next_wave = false
		_enter_player_phase()


func _spawn_boss_wave() -> void:
	var mult := 0.62 if slow_next_wave else 1.0
	match boss_pattern:
		"delcour":
			_spawn_delcour_number(mult)
			spawn_timer = 0.62 if slow_next_wave else 0.42
		"claire":
			_spawn_claire_banner(mult)
			spawn_timer = 1.15 if slow_next_wave else 0.82
		"vane":
			_spawn_vane_radar_burst(mult)
			spawn_timer = 1.10 if slow_next_wave else 0.78
		"vermeer":
			_spawn_word_projectile(mult * 0.95, Color(0.78, 0.55, 1.0))
			spawn_timer = 0.48 if slow_next_wave else 0.32
		"gardien":
			_spawn_word_projectile(0.55, Color(0.96, 0.86, 0.55))
			spawn_timer = 0.55
		_:
			_spawn_word_projectile(mult, Color(1.0, 0.45, 0.45))
			spawn_timer = 0.55 if slow_next_wave else 0.38


func _spawn_delcour_number(mult: float) -> void:
	var words: Array = config.get("projectiles", ["12,0 %"])
	var word: String = words[randi() % words.size()]
	var from_left := randi() % 2 == 0
	var lbl := _make_proj_label(word, Color(0.45, 0.75, 1.0))
	var y := randf_range(16, dodge_box.size.y - 38)
	lbl.position = Vector2(-lbl.size.x, y) if from_left else Vector2(dodge_box.size.x + 8, y)
	var vx := (175.0 if from_left else -175.0) * mult
	active_projectiles.append({
		"node": lbl, "vel": Vector2(vx, 0.0), "kind": "bend",
		"age": 0.0, "switch_at": randf_range(0.75, 1.25), "switched": false
	})


func _spawn_claire_banner(mult: float) -> void:
	# Bandeau pleine largeur avec une brèche où se faufiler !
	var gap_w := 74.0
	var gap_x := randf_range(30.0, dodge_box.size.x - gap_w - 30.0)
	var from_top := randi() % 2 == 0
	var start_y := -26.0 if from_top else dodge_box.size.y + 4.0
	var vy := (115.0 if from_top else -115.0) * mult

	var left_bar := _make_banner_bar(gap_x, ">>> BREAKING NEWS >>>", Color(0.92, 0.38, 0.28))
	left_bar.position = Vector2(0, start_y)
	active_projectiles.append({"node": left_bar, "vel": Vector2(0, vy), "kind": "normal", "age": 0.0, "switch_at": 99.0, "switched": false})

	var right_w := dodge_box.size.x - (gap_x + gap_w)
	var right_bar := _make_banner_bar(right_w, "<<< ÉDITION SPÉCIALE <<<", Color(0.92, 0.38, 0.28))
	right_bar.position = Vector2(gap_x + gap_w, start_y)
	active_projectiles.append({"node": right_bar, "vel": Vector2(0, vy), "kind": "normal", "age": 0.0, "switch_at": 99.0, "switched": false})


func _make_banner_bar(w: float, txt: String, col: Color) -> PanelContainer:
	var p := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = col
	s.set_content_margin_all(2)
	p.add_theme_stylebox_override("panel", s)
	p.custom_minimum_size = Vector2(maxf(20.0, w), 22.0)
	p.size = p.custom_minimum_size
	var l := Label.new()
	l.text = txt
	l.clip_text = true
	l.add_theme_font_size_override("font_size", 11)
	p.add_child(l)
	projectiles_layer.add_child(p)
	return p


func _spawn_vane_radar_burst(mult: float) -> void:
	# Salve radiale de 4 projectiles + 1 Écho Doré de contre-preuve 1 fois sur 2
	var origin := Vector2(randf_range(60, dodge_box.size.x - 60), 8.0)
	var angles := [-0.55, -0.18, 0.18, 0.55]
	for a in angles:
		var lbl := _make_proj_label("● RADAR", Color(1.0, 0.35, 0.35))
		lbl.position = origin
		var vel := Vector2(sin(a), cos(a)) * 155.0 * mult
		active_projectiles.append({"node": lbl, "vel": vel, "kind": "normal", "age": 0.0, "switch_at": 99.0, "switched": false})

	if randf() < 0.48:
		var counter := _make_proj_label("★ PREUVE !", Color(0.45, 1.0, 0.65))
		counter.position = Vector2(randf_range(40, dodge_box.size.x - 100), -22.0)
		active_projectiles.append({"node": counter, "vel": Vector2(0, 95.0 * mult), "kind": "counter", "age": 0.0, "switch_at": 99.0, "switched": false})


func _spawn_word_projectile(speed_mult: float, col: Color) -> void:
	var words: Array = config.get("projectiles", ["SOPHISME", "DÉCRET"])
	var word: String = words[randi() % words.size()]
	var lbl := _make_proj_label(word, col)

	var side := randi() % 3
	var start_pos := Vector2.ZERO
	var vel := Vector2.ZERO
	if side == 0:
		start_pos = Vector2(-lbl.size.x, randf_range(12, dodge_box.size.y - 34))
		vel = Vector2(randf_range(135, 195), randf_range(-20, 20)) * speed_mult
	elif side == 1:
		start_pos = Vector2(dodge_box.size.x + 10, randf_range(12, dodge_box.size.y - 34))
		vel = Vector2(-randf_range(135, 195), randf_range(-20, 20)) * speed_mult
	else:
		start_pos = Vector2(randf_range(10, dodge_box.size.x - lbl.size.x), -24)
		vel = Vector2(randf_range(-25, 25), randf_range(105, 160)) * speed_mult

	lbl.position = start_pos
	active_projectiles.append({"node": lbl, "vel": vel, "kind": "normal", "age": 0.0, "switch_at": 99.0, "switched": false})


func _make_proj_label(word: String, col: Color) -> Label:
	var lbl := Label.new()
	lbl.text = word
	lbl.add_theme_font_size_override("font_size", 14)
	lbl.modulate = col
	projectiles_layer.add_child(lbl)
	lbl.size = Vector2(maxf(56.0, word.length() * 8.5), 22.0)
	return lbl


func _lose_duel() -> void:
	in_dodge_phase = false
	dodge_progress.visible = false
	_clear_projectiles()
	if AudioManager and AudioManager.has_method("play_sfx"):
		AudioManager.play_sfx("puzzle_err")
	taunt_label.text = "[color=#ff6666]Votre sang-froid cède face à la rhétorique officielle... Revenez mieux armé ![/color]"
	await get_tree().create_timer(1.2).timeout
	visible = false
	duel_finished.emit(false, config)


func _clear_projectiles() -> void:
	for p in active_projectiles:
		if is_instance_valid(p["node"]):
			p["node"].queue_free()
	active_projectiles.clear()
