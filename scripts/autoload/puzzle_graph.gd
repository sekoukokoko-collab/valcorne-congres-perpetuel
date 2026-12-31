extends Node
## PuzzleGraph — Graphe de Corrélation des 84 Énigmes, Base d'Indices (clues.json)
## & Système Anti-Blocage (3 Verrous à double chemin indépendant).

signal puzzle_discovered(puzzle_id: String)
signal puzzle_solved(puzzle_id: String, puzzle_data: Dictionary)
signal clue_unlocked(clue_id: String, clue_data: Dictionary)
signal verrou_unlocked(verrou_id: String, path_label: String)
signal graph_updated

const PUZZLES_DATA_PATH := "res://data/puzzles.json"
const CLUES_DATA_PATH := "res://data/clues.json"

var puzzles_db: Dictionary = {}       # id -> Dictionary
var puzzles_order: Array = []         # ordered IDs
var verrous_db: Dictionary = {}       # verrou_id -> Dictionary
var clues_db: Dictionary = {}         # clue_id -> Dictionary

var discovered_puzzles: Dictionary = {} # id -> true
var solved_puzzles: Dictionary = {}     # id -> true
var unlocked_clues: Dictionary = {}     # clue_id -> true


func _ready() -> void:
	_load_puzzles_db()
	_load_clues_db()
	for starter in ["B01", "B02", "B03", "B07", "V01", "V02", "V03", "V07", "V18", "H01", "H03", "S01"]:
		discover_puzzle(starter, true)


func _load_puzzles_db() -> void:
	if not FileAccess.file_exists(PUZZLES_DATA_PATH):
		push_error("PuzzleGraph: %s introuvable" % PUZZLES_DATA_PATH)
		return
	var f := FileAccess.open(PUZZLES_DATA_PATH, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	verrous_db = parsed.get("verrous", {})
	for p in parsed.get("puzzles", []):
		var pid: String = p["id"]
		puzzles_db[pid] = p
		puzzles_order.append(pid)


func _load_clues_db() -> void:
	if not FileAccess.file_exists(CLUES_DATA_PATH):
		push_warning("PuzzleGraph: %s introuvable" % CLUES_DATA_PATH)
		return
	var f := FileAccess.open(CLUES_DATA_PATH, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) == TYPE_DICTIONARY and parsed.has("clues"):
		for c in parsed["clues"]:
			clues_db[c["id"]] = c


func discover_puzzle(puzzle_id: String, silent: bool = false) -> void:
	if not puzzles_db.has(puzzle_id):
		return
	if discovered_puzzles.has(puzzle_id) or solved_puzzles.has(puzzle_id):
		return
	discovered_puzzles[puzzle_id] = true
	puzzle_discovered.emit(puzzle_id)
	graph_updated.emit()
	if not silent and GameState:
		var p: Dictionary = puzzles_db[puzzle_id]
		GameState.notify("Nouvelle piste [%s] : %s" % [puzzle_id, p["title"]], Color(0.72, 0.85, 1.0))


func unlock_clue(clue_id: String, silent: bool = false) -> void:
	if not clues_db.has(clue_id) or unlocked_clues.has(clue_id):
		return
	unlocked_clues[clue_id] = true
	var c: Dictionary = clues_db[clue_id]
	clue_unlocked.emit(clue_id, c)
	if not silent and GameState:
		GameState.add_fact("clue_" + clue_id, "Indice [%s] : %s" % [c["puzzle_id"], c["title"]])


func is_solved(puzzle_id: String) -> bool:
	return solved_puzzles.has(puzzle_id)


func is_discovered(puzzle_id: String) -> bool:
	return discovered_puzzles.has(puzzle_id) or solved_puzzles.has(puzzle_id)


func get_puzzle(puzzle_id: String) -> Dictionary:
	return puzzles_db.get(puzzle_id, {})


func get_clue(clue_id: String) -> Dictionary:
	return clues_db.get(clue_id, {})


func get_puzzles_for_target(trigger_kind: String, trigger_target: String) -> Array:
	var out: Array = []
	for pid in puzzles_order:
		var p: Dictionary = puzzles_db[pid]
		if p.get("trigger_kind") == trigger_kind and p.get("trigger_target") == trigger_target:
			out.append(p)
	return out


func get_synthesizable_puzzles() -> Array:
	var out: Array = []
	for pid in puzzles_order:
		var p: Dictionary = puzzles_db[pid]
		if p.get("trigger_kind") == "synthesis" and not is_solved(pid):
			out.append(p)
	return out


func can_solve(puzzle_id: String, ignore_time: bool = false) -> Dictionary:
	if not puzzles_db.has(puzzle_id):
		return { "ok": false, "missing": ["Énigme inconnue"] }
	if is_solved(puzzle_id):
		return { "ok": false, "missing": ["Déjà résolue"] }

	var p: Dictionary = puzzles_db[puzzle_id]
	var missing: Array = []

	var min_loop := int(p.get("min_loop", 1))
	if GameState and GameState.loop_number < min_loop:
		missing.append("Boucle %d+ requise" % min_loop)

	if not ignore_time and TimeManager and p.has("time_window"):
		if not TimeManager.is_within_window(p["time_window"]):
			missing.append("Horaire %s" % p.get("time_label", ""))

	for item_id in p.get("required_items", []):
		if InventoryManager and not InventoryManager.has_item(item_id):
			var item_name: String = InventoryManager.get_item(item_id).get("name", item_id)
			missing.append("Objet : %s (%s)" % [item_name, item_id])

	for req_p in p.get("required_puzzles", []):
		if not is_solved(req_p):
			var rp_title: String = puzzles_db.get(req_p, {}).get("title", req_p)
			missing.append("Indice préalable : %s (%s)" % [req_p, rp_title])

	if p.has("required_any") and p["required_any"].size() > 0:
		var any_ok := false
		for opt_p in p["required_any"]:
			if is_solved(opt_p):
				any_ok = true
				break
		if not any_ok:
			missing.append("Requiert l'un de : %s" % " / ".join(p["required_any"]))

	if p.get("requires_all_verrous", false) and not are_all_verrous_unlocked():
		missing.append("Requiert les 3 Verrous Majeurs")

	return { "ok": missing.is_empty(), "missing": missing }


func solve_puzzle(puzzle_id: String, force: bool = false) -> bool:
	if not puzzles_db.has(puzzle_id):
		return false
	if is_solved(puzzle_id):
		# Même si déjà résolue, ré-octroyer un objet de cycle si le joueur ne l'a plus dans cette boucle !
		var p_done: Dictionary = puzzles_db[puzzle_id]
		var rew_done: String = p_done.get("reward_item", "")
		if rew_done != "" and InventoryManager and not InventoryManager.has_item(rew_done):
			InventoryManager.add_item(rew_done)
		return false

	if not force:
		var check := can_solve(puzzle_id)
		if not check["ok"]:
			return false

	var p: Dictionary = puzzles_db[puzzle_id]
	discovered_puzzles[puzzle_id] = true
	solved_puzzles[puzzle_id] = true

	# Indice associé dans clues.json
	var cid: String = p.get("clue_id", "")
	if cid != "":
		unlock_clue(cid, false)

	# Récompense d'objet éventuelle
	if p.has("reward_item") and p["reward_item"] != "" and InventoryManager:
		InventoryManager.add_item(p["reward_item"])

	# Débloquer les pistes suivantes sur le Graphe
	for next_id in p.get("unlocks", []):
		discover_puzzle(next_id, true)

	# Effets systémiques (citations, levier diplomatique, civils, anomalies)
	_apply_puzzle_side_effects(puzzle_id)

	if GameState:
		GameState.add_fact("puzzle_" + puzzle_id, "[%s] %s — Résolu" % [puzzle_id, p["title"]])

	puzzle_solved.emit(puzzle_id, p)
	_check_verrous()
	graph_updated.emit()
	if GameState:
		GameState.save_game()
	return true


func _apply_puzzle_side_effects(pid: String) -> void:
	if not GameState:
		return
	match pid:
		"B01":
			GameState.unlock_quote("vane_laugh_1500", "Général Vane", "L'opération Bouclier Creux tiendra bien jusqu'au vote ! Hahaha !", "15h00")
			if InventoryManager and InventoryManager.has_item("O03"):
				InventoryManager.record_audio("vane_laugh_1500", "Général Vane", "Rire complice de Vane et Delcour à 15h00")
		"B04":
			GameState.add_residual_memory("general_vane", 2)
			GameState.add_diplomatic_lever()
		"B06":
			GameState.add_diplomatic_lever()
		"B10":
			GameState.add_residual_memory("ministre_delcour", 2)
			GameState.add_diplomatic_lever()
		"B18":
			GameState.add_residual_memory("general_vane", 2)
		"H01", "H05", "H15":
			GameState.add_residual_memory("boulanger", 1)
			GameState.add_civilian_protected()
		"H02":
			GameState.record_sacrifice("journaliste_denoncee_H02")
		"H03", "H04", "H08", "H10":
			GameState.add_civilian_protected()
		"S02":
			GameState.unlock_quote("vermeer_tic", "M. Vermeer", "Veuillez laisser la journée suivre son cours, Archiviste.", TimeManager.get_time_string())
		"V10":
			GameState.corrector_countermeasures["clock_freeze_observed"] = int(GameState.corrector_countermeasures.get("clock_freeze_observed", 0)) + 1


func is_verrou_unlocked(verrou_id: String) -> Dictionary:
	if not verrous_db.has(verrou_id):
		return { "unlocked": false, "path": "" }
	var v: Dictionary = verrous_db[verrou_id]
	for path in v.get("paths", []):
		var all_done := true
		for pid in path.get("requires_all", []):
			if not is_solved(pid):
				all_done = false
				break
		if all_done:
			return { "unlocked": true, "path": path["label"] }
	return { "unlocked": false, "path": "" }


func are_all_verrous_unlocked() -> bool:
	for vid in ["verrou_1_acces", "verrou_2_code", "verrou_3_faille"]:
		if not is_verrou_unlocked(vid)["unlocked"]:
			return false
	return true


func _check_verrous() -> void:
	for vid in ["verrou_1_acces", "verrou_2_code", "verrou_3_faille"]:
		var res := is_verrou_unlocked(vid)
		if res["unlocked"]:
			verrou_unlocked.emit(vid, res["path"])


func get_puzzles_by_branch(branch: String) -> Array:
	var list: Array = []
	for pid in puzzles_order:
		var p: Dictionary = puzzles_db[pid]
		if branch == "all" or p.get("branch") == branch:
			list.append(p)
	return list


func get_stats() -> Dictionary:
	return {
		"total": puzzles_db.size(),
		"discovered": discovered_puzzles.size(),
		"solved": solved_puzzles.size(),
		"clues_unlocked": unlocked_clues.size()
	}


func reset_all() -> void:
	discovered_puzzles.clear()
	solved_puzzles.clear()
	unlocked_clues.clear()
	for starter in ["B01", "B02", "B03", "B07", "V01", "V02", "V03", "V07", "V18", "H01", "H03", "S01"]:
		discover_puzzle(starter, true)
	graph_updated.emit()
