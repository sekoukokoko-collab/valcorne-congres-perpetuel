extends PanelContainer
class_name PuzzleModalUI
## Moteur interactif d'énigmes de Valcorne — 7 mécaniques réelles :
## 1. keypad    : Saisie de code (R-R-T, 1908, 4-B) déduit des indices
## 2. deduction : Choix de la bonne preuve / citation parmi des distracteurs
## 3. compare   : Comparaison de 2 documents / horloges pour cliquer l'anomalie
## 4. tape      : Magnétophone / Dictaphone (Enregistrer / Lire / Inverser la bande)
## 5. crossword : Grille de mots croisés du journal (diagonale -> 1908)
## 6. sequence  : Réordonner les étapes d'un sabotage ou d'un protocole temporel
## 7. tuner     : Calibrer une fréquence, un voltage ou un décalage d'horloge

signal puzzle_completed(puzzle_id: String, success: bool)

var active_puzzle_id: String = ""
var active_config: Dictionary = {}

var title_lbl: Label
var subtitle_lbl: Label
var content_box: VBoxContainer
var feedback_lbl: Label
var close_btn: Button


func _ready() -> void:
	visible = false
	_build_shell()


func _build_shell() -> void:
	set_anchors_preset(Control.PRESET_CENTER)
	custom_minimum_size = Vector2(760, 520)
	offset_left = -380
	offset_right = 380
	offset_top = -260
	offset_bottom = 260

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.07, 0.11, 0.98)
	style.border_color = Color(0.92, 0.80, 0.48)
	style.set_border_width_all(3)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(20)
	add_theme_stylebox_override("panel", style)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 12)
	add_child(root)

	var header := HBoxContainer.new()
	root.add_child(header)

	title_lbl = Label.new()
	title_lbl.add_theme_font_size_override("font_size", 20)
	title_lbl.modulate = Color(0.98, 0.88, 0.55)
	title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_lbl)

	close_btn = Button.new()
	close_btn.text = "Fermer [Échap]"
	close_btn.pressed.connect(func(): _close(false))
	header.add_child(close_btn)

	subtitle_lbl = Label.new()
	subtitle_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	subtitle_lbl.add_theme_font_size_override("font_size", 14)
	subtitle_lbl.modulate = Color(0.80, 0.84, 0.92)
	root.add_child(subtitle_lbl)

	content_box = VBoxContainer.new()
	content_box.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content_box.add_theme_constant_override("separation", 10)
	root.add_child(content_box)

	feedback_lbl = Label.new()
	feedback_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	feedback_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	feedback_lbl.add_theme_font_size_override("font_size", 14)
	root.add_child(feedback_lbl)


func open_puzzle(puzzle_id: String, config: Dictionary) -> void:
	active_puzzle_id = puzzle_id
	active_config = config
	visible = true
	feedback_lbl.text = ""
	title_lbl.text = "[%s] %s" % [puzzle_id, config.get("title", "Énigme")]
	subtitle_lbl.text = str(config.get("prompt", ""))

	for c in content_box.get_children():
		c.queue_free()

	match config.get("mode", "deduction"):
		"keypad":
			_build_keypad(config)
		"deduction":
			_build_deduction(config)
		"compare":
			_build_compare(config)
		"tape":
			_build_tape(config)
		"crossword":
			_build_crossword(config)
		"sequence":
			_build_sequence(config)
		"tuner":
			_build_tuner(config)
		_:
			_build_deduction(config)


func _play_err() -> void:
	if AudioManager and AudioManager.has_method("play_sfx"):
		AudioManager.play_sfx("puzzle_err")


func _build_keypad(cfg: Dictionary) -> void:
	var hint_lbl := Label.new()
	hint_lbl.text = "Indice : " + str(cfg.get("hint", "Consultez votre Carnet de Persistance [Tab]."))
	hint_lbl.modulate = Color(0.70, 0.82, 0.98)
	hint_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	content_box.add_child(hint_lbl)

	var input := LineEdit.new()
	input.placeholder_text = str(cfg.get("placeholder", "Entrez le code..."))
	input.alignment = HORIZONTAL_ALIGNMENT_CENTER
	input.add_theme_font_size_override("font_size", 24)
	input.custom_minimum_size = Vector2(320, 52)
	input.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	content_box.add_child(input)

	var submit := Button.new()
	submit.text = "VALIDER LA COMBINAISON"
	submit.custom_minimum_size = Vector2(260, 44)
	submit.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	content_box.add_child(submit)

	var expected_list: Array = cfg.get("answers", [])
	var check_fn := func():
		var cleaned := input.text.strip_edges().to_upper().replace("-", "").replace(" ", "")
		for ans in expected_list:
			if cleaned == str(ans).to_upper().replace("-", "").replace(" ", ""):
				_succeed(str(cfg.get("success_text", "Mécanisme déverrouillé !")))
				return
		_play_err()
		feedback_lbl.modulate = Color(1.0, 0.45, 0.45)
		feedback_lbl.text = "Code incorrect. Vérifiez vos indices dans le Carnet [Tab]."

	submit.pressed.connect(check_fn)
	input.text_submitted.connect(func(_t): check_fn.call())
	input.grab_focus()


func _build_deduction(cfg: Dictionary) -> void:
	var options: Array = cfg.get("options", [])
	for opt in options:
		var btn := Button.new()
		btn.text = "▸ " + str(opt["label"])
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		btn.custom_minimum_size = Vector2(0, 48)
		btn.add_theme_font_size_override("font_size", 14)
		var is_correct := bool(opt.get("correct", false))
		var reply := str(opt.get("reply", ""))
		btn.pressed.connect(func():
			if is_correct:
				_succeed(reply if reply != "" else "Contradiction exposée !")
			else:
				_play_err()
				feedback_lbl.modulate = Color(1.0, 0.55, 0.45)
				feedback_lbl.text = reply if reply != "" else "Cela ne prouve rien. Cherchez une contradiction plus directe."
		)
		content_box.add_child(btn)


func _build_compare(cfg: Dictionary) -> void:
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 14)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content_box.add_child(cols)

	for side_key in ["left_doc", "right_doc"]:
		var doc: Dictionary = cfg.get(side_key, {})
		var panel := PanelContainer.new()
		panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var s := StyleBoxFlat.new()
		s.bg_color = Color(0.10, 0.12, 0.17)
		s.border_color = Color(0.55, 0.65, 0.80)
		s.set_border_width_all(2)
		s.set_content_margin_all(12)
		panel.add_theme_stylebox_override("panel", s)
		cols.add_child(panel)

		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 8)
		panel.add_child(v)

		var h := Label.new()
		h.text = str(doc.get("header", "Document"))
		h.modulate = Color(0.95, 0.85, 0.55)
		h.add_theme_font_size_override("font_size", 15)
		v.add_child(h)

		for line in doc.get("lines", []):
			var b := Button.new()
			b.text = str(line["text"])
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			var is_anom := bool(line.get("anomaly", false))
			b.pressed.connect(func():
				if is_anom:
					_succeed(str(cfg.get("success_text", "Anomalie identifiée et consignée dans le Carnet !")))
				else:
					_play_err()
					feedback_lbl.modulate = Color(1.0, 0.6, 0.45)
					feedback_lbl.text = "Cet élément est identique entre les deux documents. Comparez plus attentivement."
			)
			v.add_child(b)


func _build_tape(cfg: Dictionary) -> void:
	var tape_display := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.03, 0.05, 0.07)
	s.border_color = Color(0.45, 0.85, 0.65)
	s.set_border_width_all(2)
	s.set_content_margin_all(16)
	tape_display.add_theme_stylebox_override("panel", s)
	content_box.add_child(tape_display)

	var wave_lbl := RichTextLabel.new()
	wave_lbl.bbcode_enabled = true
	wave_lbl.custom_minimum_size = Vector2(0, 110)
	wave_lbl.text = "[color=#6ee08e]MAGNÉTOPHONE À BANDE (O03)[/color]\nPiste chargée : [b]%s[/b]\n\n[i]%s[/i]" % [
		str(cfg.get("track_name", "Bande vierge")),
		str(cfg.get("initial_audio", "Appuyez sur une commande pour manipuler la bande."))
	]
	tape_display.add_child(wave_lbl)

	var btns := HBoxContainer.new()
	btns.alignment = BoxContainer.ALIGNMENT_CENTER
	btns.add_theme_constant_override("separation", 12)
	content_box.add_child(btns)

	var target_action := str(cfg.get("target_action", "reverse"))
	for act in [
		["record", "⏺ ENREGISTRER"],
		["play", "▶ LIRE (NORMAL)"],
		["reverse", "◀◀ INVERSER LA BANDE"]
	]:
		var b := Button.new()
		b.text = act[1]
		b.custom_minimum_size = Vector2(180, 46)
		var aid: String = act[0]
		b.pressed.connect(func():
			if aid == target_action:
				wave_lbl.text = "[color=#ffd166][b]SIGNAL CAPTÉ ![/b][/color]\n\n« %s »" % str(cfg.get("revealed_audio", "..."))
				_succeed(str(cfg.get("success_text", "Enregistrement exploité avec succès !")))
			else:
				_play_err()
				feedback_lbl.modulate = Color(0.85, 0.78, 0.55)
				feedback_lbl.text = str(cfg.get("wrong_action_text", "Bruit de fond inexploitable. Essayez une autre manipulation de la bande."))
		)
		btns.add_child(b)


func _build_crossword(cfg: Dictionary) -> void:
	var info := RichTextLabel.new()
	info.bbcode_enabled = true
	info.custom_minimum_size = Vector2(0, 140)
	info.text = """[b]GRILLE DES MOTS CROISÉS DU 14 OCTOBRE (Édition Spéciale)[/b]
Les cases grisées en diagonale forment un code à 4 chiffres lié aux 4 personnalités de Valcorne :
• [b]1 Horizontal[/b] : Chef d'État-Major obsédé par son honneur → [color=#ffd166]V A N E[/color] (1re lettre : rang 1)
• [b]2 Horizontal[/b] : Ministre des Finances au déficit caché → [color=#ffd166]D E L C O U R[/color] (chiffre caché : 9)
• [b]3 Horizontal[/b] : Vigile des Archives qui aime sa routine → [color=#ffd166]K A E L[/color] (Cycle : 0)
• [b]4 Horizontal[/b] : Rédactrice en chef de la Tour de Presse → [color=#ffd166]M O R E A U[/color] (heure du réveil : 8)

[color=#6ee08e]Reconstituez le code à 4 chiffres de la diagonale grise :[/color]"""
	content_box.add_child(info)

	var input := LineEdit.new()
	input.placeholder_text = "Code à 4 chiffres (ex: 1908)"
	input.alignment = HORIZONTAL_ALIGNMENT_CENTER
	input.add_theme_font_size_override("font_size", 22)
	input.custom_minimum_size = Vector2(260, 48)
	input.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	content_box.add_child(input)

	var submit := Button.new()
	submit.text = "VÉRIFIER LA DIAGONALE"
	submit.custom_minimum_size = Vector2(240, 42)
	submit.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	content_box.add_child(submit)

	var check := func():
		if input.text.strip_edges() == "1908":
			_succeed("Code 1908 confirmé ! Il ouvre le tiroir condamné des Archives Profondes (H12).")
		else:
			_play_err()
			feedback_lbl.modulate = Color(1.0, 0.45, 0.45)
			feedback_lbl.text = "Relisez les 4 chiffres mis en évidence dans la grille (1 - 9 - 0 - 8)."
	submit.pressed.connect(check)
	input.text_submitted.connect(func(_t): check.call())
	input.grab_focus()


func _build_sequence(cfg: Dictionary) -> void:
	var steps: Array = cfg.get("steps", [])
	var chosen: Array = []

	var progress_lbl := Label.new()
	progress_lbl.text = "Sélectionnez les étapes dans l'ordre chronologique exact (0/%d) :" % steps.size()
	progress_lbl.modulate = Color(0.75, 0.88, 1.0)
	content_box.add_child(progress_lbl)

	var order_display := Label.new()
	order_display.text = "Séquence : (vide)"
	order_display.modulate = Color(0.96, 0.85, 0.50)
	order_display.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	content_box.add_child(order_display)

	var btns: Array = []
	var shuffled: Array = steps.duplicate()
	# Mélange déterministe (décalage) pour éviter l'ordre trivial
	if shuffled.size() >= 2:
		var first = shuffled.pop_front()
		shuffled.append(first)
		if shuffled.size() >= 3:
			var tmp = shuffled[0]
			shuffled[0] = shuffled[1]
			shuffled[1] = tmp

	for item in shuffled:
		var b := Button.new()
		b.text = "☐ " + str(item["label"])
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		b.custom_minimum_size = Vector2(0, 44)
		var step_id: int = int(item["order"])
		var label_txt: String = str(item["label"])
		b.pressed.connect(func():
			if b.disabled:
				return
			b.disabled = true
			chosen.append({"order": step_id, "label": label_txt})
			b.text = "☑ [%d] %s" % [chosen.size(), label_txt]
			progress_lbl.text = "Étapes sélectionnées (%d/%d) :" % [chosen.size(), steps.size()]
			var parts: Array = []
			for i in range(chosen.size()):
				parts.append("%d) %s" % [i + 1, chosen[i]["label"].left(26)])
			order_display.text = " → ".join(parts)

			if chosen.size() == steps.size():
				var ok := true
				for i in range(chosen.size()):
					if int(chosen[i]["order"]) != i + 1:
						ok = false
						break
				if ok:
					_succeed(str(cfg.get("success_text", "Séquence exécutée avec une précision d'horloger !")))
				else:
					_play_err()
					feedback_lbl.modulate = Color(1.0, 0.5, 0.45)
					feedback_lbl.text = "Mauvais ordre ! Le minutage a échoué. Cliquez sur « Réinitialiser »."
		)
		content_box.add_child(b)
		btns.append(b)

	var reset_btn := Button.new()
	reset_btn.text = "↺ Réinitialiser la séquence"
	reset_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	reset_btn.pressed.connect(func():
		chosen.clear()
		feedback_lbl.text = ""
		progress_lbl.text = "Sélectionnez les étapes dans l'ordre chronologique exact (0/%d) :" % steps.size()
		order_display.text = "Séquence : (vide)"
		for idx in range(btns.size()):
			btns[idx].disabled = false
			btns[idx].text = "☐ " + str(shuffled[idx]["label"])
	)
	content_box.add_child(reset_btn)


func _build_tuner(cfg: Dictionary) -> void:
	var min_v := float(cfg.get("min_val", 0.0))
	var max_v := float(cfg.get("max_val", 100.0))
	var target_v := float(cfg.get("target_val", 50.0))
	var tol := float(cfg.get("tolerance", 4.0))
	var unit := str(cfg.get("unit", "MHz"))

	var meter := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.03, 0.05, 0.08)
	s.border_color = Color(0.45, 0.78, 0.95)
	s.set_border_width_all(2)
	s.set_content_margin_all(14)
	meter.add_theme_stylebox_override("panel", s)
	content_box.add_child(meter)

	var readout := Label.new()
	readout.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	readout.add_theme_font_size_override("font_size", 24)
	readout.modulate = Color(0.68, 0.90, 1.0)
	meter.add_child(readout)

	var signal_lbl := Label.new()
	signal_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	signal_lbl.add_theme_font_size_override("font_size", 14)
	content_box.add_child(signal_lbl)

	var hint_lbl := Label.new()
	hint_lbl.text = "Repère : " + str(cfg.get("hint", "Ajustez le curseur jusqu'à capter le signal net."))
	hint_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hint_lbl.modulate = Color(0.75, 0.80, 0.90)
	content_box.add_child(hint_lbl)

	var slider := HSlider.new()
	slider.min_value = min_v
	slider.max_value = max_v
	slider.step = float(cfg.get("step", 1.0))
	slider.value = min_v + (max_v - min_v) * 0.2
	slider.custom_minimum_size = Vector2(540, 32)
	slider.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	content_box.add_child(slider)

	var update_readout := func(val: float):
		readout.text = "%.1f %s" % [val, unit]
		var dist := absf(val - target_v)
		if dist <= tol:
			signal_lbl.modulate = Color(0.45, 0.95, 0.60)
			signal_lbl.text = "▓▓▓▓▓▓▓▓▓ SIGNAL VERROUILLÉ — Prêt à valider !"
		elif dist <= tol * 3.0:
			signal_lbl.modulate = Color(0.95, 0.82, 0.45)
			signal_lbl.text = "▓▓▓▓▓░░░░ Signal proche... affinez le réglage."
		else:
			signal_lbl.modulate = Color(0.85, 0.48, 0.48)
			signal_lbl.text = "▓░░░░░░░░ Parasites lourds..."

	slider.value_changed.connect(update_readout)
	update_readout.call(slider.value)

	var lock_btn := Button.new()
	lock_btn.text = "VERROUILLER LE RÉGLAGE"
	lock_btn.custom_minimum_size = Vector2(260, 44)
	lock_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	lock_btn.pressed.connect(func():
		if absf(slider.value - target_v) <= tol:
			_succeed(str(cfg.get("success_text", "Calibrage parfait ! Signal capté.")))
		else:
			_play_err()
			feedback_lbl.modulate = Color(1.0, 0.50, 0.45)
			feedback_lbl.text = "Signal trop instable. Cherchez la zone verte avant de verrouiller."
	)
	content_box.add_child(lock_btn)


func _succeed(msg: String) -> void:
	if AudioManager and AudioManager.has_method("play_sfx"):
		AudioManager.play_sfx("puzzle_ok")
	feedback_lbl.modulate = Color(0.45, 0.95, 0.60)
	feedback_lbl.text = "✔ " + msg
	if PuzzleGraph:
		PuzzleGraph.solve_puzzle(active_puzzle_id, true)
	await get_tree().create_timer(1.1).timeout
	_close(true)


func _close(success: bool) -> void:
	visible = false
	puzzle_completed.emit(active_puzzle_id, success)


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		_close(false)
		get_viewport().set_input_as_handled()
