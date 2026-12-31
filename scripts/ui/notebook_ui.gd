extends PanelContainer
class_name NotebookUI
## Carnet de Persistance (O01) — Interface complète :
## 1. Graphe des 84 Énigmes + Synthèse de Corrélation (H16, R01, R02, R03, R08) + 3 Verrous Anti-Blocage
## 2. Carte Visuelle du Graphe (liens inter-branches)
## 3. Indices (clues.json), Citations Exactes & Faits
## 4. Inventaire des 15 Objets & Mémoire Résiduelle / Morale

var tab_container: TabContainer
var verrous_label: RichTextLabel
var synthesis_bar: HBoxContainer
var puzzle_list_box: VBoxContainer
var visual_board: CorrelationBoardCanvas
var facts_label: RichTextLabel
var inventory_box: VBoxContainer
var moral_label: RichTextLabel
var current_branch_filter: String = "all"


func _ready() -> void:
	visible = false
	_build_ui()
	if GameState:
		GameState.state_changed.connect(refresh)
	if PuzzleGraph:
		PuzzleGraph.graph_updated.connect(refresh)
	if InventoryManager:
		InventoryManager.inventory_changed.connect(refresh)


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	offset_left = 40
	offset_right = -40
	offset_top = 40
	offset_bottom = -40

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.07, 0.11, 0.97)
	style.border_color = Color(0.85, 0.76, 0.50)
	style.set_border_width_all(3)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(16)
	add_theme_stylebox_override("panel", style)

	var root_v := VBoxContainer.new()
	root_v.add_theme_constant_override("separation", 8)
	add_child(root_v)

	var header := HBoxContainer.new()
	root_v.add_child(header)
	var title := Label.new()
	title.text = "CARNET DE PERSISTANCE (O01) — GRAPHE DES 84 ÉNIGMES & INDICES"
	title.add_theme_font_size_override("font_size", 19)
	title.modulate = Color(0.95, 0.85, 0.55)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)

	var close_btn := Button.new()
	close_btn.text = "Fermer [Tab / Échap]"
	close_btn.pressed.connect(func(): visible = false)
	header.add_child(close_btn)

	tab_container = TabContainer.new()
	tab_container.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root_v.add_child(tab_container)

	# --- ONGLET 1 : GRAPHE DES 84 ÉNIGMES & SYNTHÈSES ---
	var tab_graph := VBoxContainer.new()
	tab_graph.name = "84 Énigmes & Synthèse"
	tab_graph.add_theme_constant_override("separation", 8)
	tab_container.add_child(tab_graph)

	verrous_label = RichTextLabel.new()
	verrous_label.bbcode_enabled = true
	verrous_label.custom_minimum_size = Vector2(0, 62)
	tab_graph.add_child(verrous_label)

	synthesis_bar = HBoxContainer.new()
	synthesis_bar.add_theme_constant_override("separation", 6)
	tab_graph.add_child(synthesis_bar)

	var filter_bar := HBoxContainer.new()
	filter_bar.add_theme_constant_override("separation", 6)
	tab_graph.add_child(filter_bar)
	for br in [
		["all", "Toutes (84)"],
		["bleu", "Bleue (20)"],
		["vert", "Verte (20)"],
		["violet", "Violette (20)"],
		["orange", "Orange (16)"],
		["rouge", "Rouge (8)"]
	]:
		var fbtn := Button.new()
		fbtn.text = br[1]
		var branch_key: String = br[0]
		fbtn.pressed.connect(func():
			current_branch_filter = branch_key
			refresh()
		)
		filter_bar.add_child(fbtn)

	var scroll_p := ScrollContainer.new()
	scroll_p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	tab_graph.add_child(scroll_p)
	puzzle_list_box = VBoxContainer.new()
	puzzle_list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	puzzle_list_box.add_theme_constant_override("separation", 6)
	scroll_p.add_child(puzzle_list_box)

	# --- ONGLET 2 : CARTE VISUELLE DU GRAPHE ---
	var tab_visual := VBoxContainer.new()
	tab_visual.name = "Toile de Corrélation"
	tab_container.add_child(tab_visual)
	var vhint := Label.new()
	vhint.text = "Chaque rangée représente une branche (Bleue, Verte, Violette, Orange, Rouge). Les liens dorés/verts relient vos indices résolus."
	vhint.modulate = Color(0.78, 0.82, 0.90)
	tab_visual.add_child(vhint)
	visual_board = CorrelationBoardCanvas.new()
	visual_board.size_flags_vertical = Control.SIZE_EXPAND_FILL
	visual_board.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tab_visual.add_child(visual_board)

	# --- ONGLET 3 : INDICES, CITATIONS & FAITS ---
	var tab_facts := ScrollContainer.new()
	tab_facts.name = "Indices & Citations"
	tab_container.add_child(tab_facts)
	facts_label = RichTextLabel.new()
	facts_label.bbcode_enabled = true
	facts_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	facts_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	facts_label.fit_content = true
	tab_facts.add_child(facts_label)

	# --- ONGLET 4 : INVENTAIRE (15 OBJETS) ---
	var tab_inv := ScrollContainer.new()
	tab_inv.name = "Inventaire (15)"
	tab_container.add_child(tab_inv)
	inventory_box = VBoxContainer.new()
	inventory_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inventory_box.add_theme_constant_override("separation", 6)
	tab_inv.add_child(inventory_box)

	# --- ONGLET 5 : MÉMOIRE RÉSIDUELLE & MORALE ---
	var tab_moral := ScrollContainer.new()
	tab_moral.name = "Mémoire & Morale"
	tab_container.add_child(tab_moral)
	moral_label = RichTextLabel.new()
	moral_label.bbcode_enabled = true
	moral_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	moral_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	moral_label.fit_content = true
	tab_moral.add_child(moral_label)


func toggle(tab_idx: int = -1) -> void:
	if tab_idx >= 0:
		tab_container.current_tab = tab_idx
	visible = not visible
	if visible:
		refresh()


func refresh() -> void:
	if not visible:
		return
	_refresh_graph()
	if visual_board:
		visual_board.queue_redraw()
	_refresh_facts()
	_refresh_inventory()
	_refresh_moral()


func _branch_color(branch: String) -> String:
	match branch:
		"bleu": return "#66a3ff"
		"vert": return "#6ee08e"
		"violet": return "#c285ff"
		"orange": return "#ffad5c"
		"rouge": return "#ff6666"
		_: return "#ffffff"


func _refresh_graph() -> void:
	if not PuzzleGraph:
		return
	var stats := PuzzleGraph.get_stats()
	var v1 := PuzzleGraph.is_verrou_unlocked("verrou_1_acces")
	var v2 := PuzzleGraph.is_verrou_unlocked("verrou_2_code")
	var v3 := PuzzleGraph.is_verrou_unlocked("verrou_3_faille")

	verrous_label.text = "[b]Progression :[/b] %d / %d énigmes résolues  |  %d indices récoltés  |  %d pistes actives\n" % [stats["solved"], stats["total"], stats["clues_unlocked"], stats["discovered"]]
	verrous_label.text += "[b]Verrou 1 (Accès) :[/b] %s   |   [b]Verrou 2 (Code) :[/b] %s   |   [b]Verrou 3 (Faille) :[/b] %s" % [
		"[color=#6ee08e]OUVERT[/color]" if v1["unlocked"] else "[color=#999999]Scellé[/color]",
		"[color=#6ee08e]OUVERT[/color]" if v2["unlocked"] else "[color=#999999]Scellé[/color]",
		"[color=#6ee08e]OUVERT[/color]" if v3["unlocked"] else "[color=#999999]Scellé[/color]"
	]

	# Barre de Synthèse directe pour les énigmes de corrélation (H16, R01, R02, R03, R08)
	for c in synthesis_bar.get_children():
		c.queue_free()
	var synth_list := PuzzleGraph.get_synthesizable_puzzles()
	for sp in synth_list:
		var spid: String = sp["id"]
		var chk := PuzzleGraph.can_solve(spid, true)
		var btn := Button.new()
		if chk["ok"]:
			btn.text = "✨ SYNTHÉTISER [%s] %s" % [spid, sp["title"]]
			btn.modulate = Color(1.0, 0.90, 0.50)
			var pid_copy: String = spid
			btn.pressed.connect(func():
				PuzzleGraph.solve_puzzle(pid_copy, true)
				refresh()
			)
		else:
			btn.text = "🔒 Synthèse [%s]" % spid
			btn.tooltip_text = "Manque : " + ", ".join(chk["missing"])
			btn.disabled = true
		synthesis_bar.add_child(btn)

	for c in puzzle_list_box.get_children():
		c.queue_free()

	for p in PuzzleGraph.get_puzzles_by_branch(current_branch_filter):
		var pid: String = p["id"]
		var solved := PuzzleGraph.is_solved(pid)
		var disc := PuzzleGraph.is_discovered(pid)
		var col := _branch_color(p.get("branch", ""))

		var row := PanelContainer.new()
		var rstyle := StyleBoxFlat.new()
		rstyle.bg_color = Color(0.11, 0.16, 0.13, 0.85) if solved else (Color(0.11, 0.12, 0.18, 0.85) if disc else Color(0.08, 0.08, 0.11, 0.6))
		rstyle.set_content_margin_all(8)
		rstyle.set_corner_radius_all(4)
		row.add_theme_stylebox_override("panel", rstyle)

		var lbl := RichTextLabel.new()
		lbl.bbcode_enabled = true
		lbl.fit_content = true
		lbl.scroll_active = false
		var status_tag := "[color=#6ee08e][RÉSOLU][/color]" if solved else ("[color=#ffd166][PISTE][/color]" if disc else "[color=#666677][VERROUILLÉ][/color]")
		var req_str := ""
		if p.get("required_items", []).size() > 0:
			req_str += " | Objets: " + ", ".join(p["required_items"])
		if p.get("required_puzzles", []).size() > 0:
			req_str += " | Prérequis: " + ", ".join(p["required_puzzles"])
		if p.get("required_any", []).size() > 0:
			req_str += " | OU: " + " / ".join(p["required_any"])

		var body_txt := str(p["mechanic"]) if (disc or solved) else "Explorez %s et croisez vos pistes pour révéler cette corrélation." % p.get("location", "Valcorne")
		if solved and p.has("clue_id"):
			var clue := PuzzleGraph.get_clue(p["clue_id"])
			if not clue.is_empty():
				body_txt += "\n[color=#ffd166]→ Indice consigné : %s[/color]" % clue["text"]

		lbl.text = "%s [color=%s][b]%s — %s[/b][/color]  [i](%s — %s)[/i]%s\n[color=#cfd4e0]%s[/color]" % [
			status_tag, col, pid, p["title"], p.get("time_label", ""), p.get("location", ""), req_str, body_txt
		]
		row.add_child(lbl)
		puzzle_list_box.add_child(row)


func _refresh_facts() -> void:
	if not GameState or not PuzzleGraph:
		return
	var txt := "[b][color=#ffd166]CITATIONS EXACTES DÉBLOQUÉES (Duels & Anticipation) :[/color][/b]\n"
	if GameState.future_quotes_unlocked.is_empty():
		txt += "[i]Aucune citation enregistrée pour l'instant.[/i]\n"
	else:
		for qid in GameState.future_quotes_unlocked.keys():
			var q: Dictionary = GameState.future_quotes_unlocked[qid]
			txt += "• [b]%s[/b] (%s, Boucle %d) : « %s »\n" % [q["speaker"], q["spoken_time"], q["loop"], q["text"]]

	txt += "\n[b][color=#6ee08e]INDICES MATÉRIELS & CORRÉLATIONS RÉCOLTÉS (%d / 84) :[/color][/b]\n" % PuzzleGraph.unlocked_clues.size()
	if PuzzleGraph.unlocked_clues.is_empty():
		txt += "[i]Examinez les lieux et interrogez les habitants pour récolter vos premiers indices.[/i]\n"
	else:
		for cid in PuzzleGraph.unlocked_clues.keys():
			var c := PuzzleGraph.get_clue(cid)
			if not c.is_empty():
				txt += "• [b][%s] %s[/b] : %s\n" % [c["puzzle_id"], c["title"], c["text"]]

	txt += "\n[b][color=#8ecae6]JOURNAL CHRONOLOGIQUE DES FAITS :[/color][/b]\n"
	for fid in GameState.known_facts.keys():
		var f: Dictionary = GameState.known_facts[fid]
		txt += "• [Boucle %d — %s] %s\n" % [f["loop"], f["time"], f["text"]]
	facts_label.text = txt


func _refresh_inventory() -> void:
	if not InventoryManager:
		return
	for c in inventory_box.get_children():
		c.queue_free()

	for item in InventoryManager.get_all_items_ordered():
		var iid: String = item["id"]
		var owned := InventoryManager.has_item(iid)
		var cat: String = item.get("category", "cycle")
		var cat_col := "#6ee08e" if cat == "permanent" else ("#c285ff" if cat == "relique" else "#8ecae6")
		var lbl := RichTextLabel.new()
		lbl.bbcode_enabled = true
		lbl.fit_content = true
		lbl.scroll_active = false
		var badge := "[color=#6ee08e]✔ POSSÉDÉ[/color]" if owned else "[color=#666677]✘ Non obtenu[/color]"
		lbl.text = "%s  [b]%s — %s[/b]  [color=%s][%s][/color]\n[color=#b8c0d0]%s — %s[/color]" % [
			badge, iid, item["name"], cat_col, cat.to_upper(), item["obtain_location"], item["description"]
		]
		inventory_box.add_child(lbl)


func _refresh_moral() -> void:
	if not GameState or not DialogueManager:
		return
	var txt := "[b][color=#ffad5c]MÉMOIRE RÉSIDUELLE DES HABITANTS (0 à 5) :[/color][/b]\n"
	for npc_id in GameState.npc_residual_memory.keys():
		var lvl := GameState.get_residual_memory(npc_id)
		var npc_name: String = DialogueManager.get_npc(npc_id).get("name", npc_id)
		txt += "• [b]%s[/b] : Niveau %d/5 (%s)\n" % [npc_name, lvl, GameState.get_residual_label(lvl)]

	txt += "\n[b][color=#c285ff]ESCALADE SURNATURELLE & CONTRE-MESURES :[/color][/b]\n"
	txt += "• Palier d'anomalie actuel : [b]%d / 4[/b]\n" % GameState.anomaly_tier
	txt += "• Contre-mesure Kiosque : %s\n" % ("ACTIVE" if GameState.corrector_countermeasures.get("kiosk_countermeasure") else "Inactive")
	txt += "• Contre-mesure Table Café : %s\n" % ("ACTIVE" if GameState.corrector_countermeasures.get("cafe_table_blocked") else "Inactive")
	txt += "• Contre-mesure Stagiaire Presse : %s\n" % ("ACTIVE" if GameState.corrector_countermeasures.get("press_intern_planted") else "Inactive")
	txt += "• Horloges figées observées : %d\n" % int(GameState.corrector_countermeasures.get("clock_freeze_observed", 0))

	txt += "\n[b][color=#ff6666]JOURNAL MORAL (Lu par le Veilleur) :[/color][/b]\n"
	txt += "• Leviers diplomatiques désamorcés : %d / 3\n" % int(GameState.moral_ledger.get("diplomatic_levers_defused", 0))
	txt += "• Civils protégés : %d / 4\n" % int(GameState.moral_ledger.get("civilians_protected", 0))
	txt += "• Moments humains partagés : %d / 6\n" % GameState.get_human_moment_count()
	var sacs: Array = GameState.moral_ledger.get("npcs_sacrificed", [])
	txt += "• Sacrifices / trahisons : %d" % sacs.size()
	if sacs.size() >= 2:
		txt += "  [color=#ff595e](Route Froide active)[/color]"
	elif sacs.is_empty() and GameState.get_human_moment_count() >= 4:
		txt += "  [color=#6ee08e](Chemin de la Vraie Fin ouvert)[/color]"
	txt += "\n"
	moral_label.text = txt
