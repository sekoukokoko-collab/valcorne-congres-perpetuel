extends Node
## GameState — Mémoire persistante inter-boucles de Valcorne (Le Congrès Perpétuel)
## Sauvegarde automatique en JSON dans user://valcorne_save.json

signal state_changed
signal loop_reset_started(new_loop: int)
signal fact_added(fact_id: String, fact_text: String)
signal quote_unlocked(quote_id: String, speaker: String, text: String)
signal residual_memory_changed(npc_id: String, new_level: int)
signal anomaly_tier_changed(new_tier: int)
signal notification_requested(message: String, color: Color)
signal screen_shake_requested(intensity: float, duration: float)

const SAVE_PATH := "user://valcorne_save.json"
const MAX_SAVE_SLOTS := 3

var active_slot: int = 1
var loop_number: int = 1
var current_district: String = "esplanade_centrale"

# Faits enregistrés dans le Carnet de Persistance (id -> {text, loop, time, district})
var known_facts: Dictionary = {}

# Citations exactes utilisables en duel ou pour provoquer des paradoxes temporels
# id -> {speaker, text, spoken_time, loop}
var future_quotes_unlocked: Dictionary = {}

# Mémoire Résiduelle par PNJ (0 à 5)
var npc_residual_memory: Dictionary = {
	"general_vane": 0,
	"ministre_delcour": 0,
	"boulanger": 0,
	"vigile": 0,
	"directeur": 0,
	"claire_moreau": 0,
	"leo_marchand": 0,
	"correcteur_vermeer": 0,
	"gardien": 0
}

# Contre-mesures actives des Correcteurs (persistent entre boucles)
var corrector_countermeasures: Dictionary = {
	"kiosk_countermeasure": false,
	"cafe_table_blocked": false,
	"press_intern_planted": false,
	"clock_freeze_observed": 0
}

# Compteur de commandes au Café du Coin pour H01 (Déjà-Vu du Boulanger)
var bakery_coffee_streak: int = 0
var ordered_coffee_this_loop: bool = false

# Journal Moral (utilisé par le Gardien en R07 et le Double Bilan en R08)
var moral_ledger: Dictionary = {
	"npcs_sacrificed": [],       # ex: ["journaliste_denoncee_H02", "leo_marchand_arrested", "henri_denounced", "kael_fired"]
	"diplomatic_levers_defused": 0, # 0 à 3
	"civilians_protected": 0     # 0 à 4
}

# Moments humains partagés avec les habitants (scènes de respiration)
var shared_human_moments: Dictionary = {}

# Palier d'escalade surnaturelle (0 = Normal, 1 = Glissement, 2 = Obstruction, 3 = Correction active, 4 = Confinement)
var anomaly_tier: int = 0

# Flags d'état de la boucle courante (réinitialisés à 08h00)
var cycle_flags: Dictionary = {}


var _pending_save_data: Dictionary = {}


func _ready() -> void:
	load_game()
	call_deferred("_restore_subsystems")


func _restore_subsystems() -> void:
	if _pending_save_data.is_empty():
		return
	if TimeManager and _pending_save_data.has("current_time_minutes"):
		TimeManager.current_minutes = int(_pending_save_data["current_time_minutes"])
		TimeManager.deserialize_milestones(_pending_save_data.get("triggered_milestones", []))
		TimeManager.time_changed.emit(TimeManager.current_minutes, TimeManager.get_time_string())
	if StoryManager and _pending_save_data.has("played_story_scenes"):
		StoryManager.deserialize(_pending_save_data.get("played_story_scenes", []))
	if InventoryManager and _pending_save_data.has("inventory"):
		InventoryManager.deserialize(_pending_save_data["inventory"])
	if PuzzleGraph:
		for pid in _pending_save_data.get("puzzles_discovered", []):
			PuzzleGraph.discovered_puzzles[pid] = true
		for pid in _pending_save_data.get("puzzles_solved", []):
			PuzzleGraph.discovered_puzzles[pid] = true
			PuzzleGraph.solved_puzzles[pid] = true
		for cid in _pending_save_data.get("clues_unlocked", []):
			PuzzleGraph.unlocked_clues[cid] = true
		PuzzleGraph.graph_updated.emit()
	_pending_save_data.clear()
	state_changed.emit()


func notify(message: String, color: Color = Color(0.95, 0.88, 0.65)) -> void:
	notification_requested.emit(message, color)


func add_fact(fact_id: String, text: String) -> bool:
	if known_facts.has(fact_id):
		return false
	known_facts[fact_id] = {
		"text": text,
		"loop": loop_number,
		"time": TimeManager.get_time_string() if TimeManager else "08h00",
		"district": current_district
	}
	fact_added.emit(fact_id, text)
	notify("Carnet mis à jour : " + text, Color(0.68, 0.88, 1.0))
	state_changed.emit()
	save_game()
	return true


func has_fact(fact_id: String) -> bool:
	return known_facts.has(fact_id)


func unlock_quote(quote_id: String, speaker: String, text: String, spoken_time: String) -> bool:
	if future_quotes_unlocked.has(quote_id):
		return false
	future_quotes_unlocked[quote_id] = {
		"speaker": speaker,
		"text": text,
		"spoken_time": spoken_time,
		"loop": loop_number
	}
	quote_unlocked.emit(quote_id, speaker, text)
	notify("Citation enregistrée (%s) : « %s »" % [speaker, text.left(42) + "..."], Color(1.0, 0.85, 0.45))
	state_changed.emit()
	save_game()
	return true


func has_quote(quote_id: String) -> bool:
	return future_quotes_unlocked.has(quote_id)


func get_residual_memory(npc_id: String) -> int:
	return int(npc_residual_memory.get(npc_id, 0))


func add_residual_memory(npc_id: String, delta: int = 1) -> int:
	var current: int = get_residual_memory(npc_id)
	var updated: int = clampi(current + delta, 0, 5)
	if updated != current:
		npc_residual_memory[npc_id] = updated
		residual_memory_changed.emit(npc_id, updated)
		var label := get_residual_label(updated)
		notify("Mémoire Résiduelle (%s) : Niv.%d — %s" % [npc_id, updated, label], Color(0.95, 0.65, 0.35))
		_recalculate_anomaly_tier()
		state_changed.emit()
		save_game()
	return updated


func get_residual_label(level: int) -> String:
	match level:
		0: return "Vierge"
		1: return "Fissure"
		2: return "Écho"
		3: return "Lucide instable"
		4: return "Rupture"
		5: return "Éveil"
		_: return "Inconnu"


func record_sacrifice(event_id: String) -> void:
	var list: Array = moral_ledger.get("npcs_sacrificed", [])
	if not list.has(event_id):
		list.append(event_id)
		moral_ledger["npcs_sacrificed"] = list
		screen_shake_requested.emit(10.0, 0.45)
		notify("⚖ Fracture morale enregistrée : le Veilleur n'oubliera pas ce choix.", Color(1.0, 0.42, 0.42))
		state_changed.emit()
		save_game()


func has_sacrifice(event_id: String) -> bool:
	var list: Array = moral_ledger.get("npcs_sacrificed", [])
	return list.has(event_id)


func get_sacrifice_count() -> int:
	return (moral_ledger.get("npcs_sacrificed", []) as Array).size()


func record_human_moment(moment_id: String) -> bool:
	if shared_human_moments.has(moment_id):
		return false
	shared_human_moments[moment_id] = loop_number
	add_civilian_protected()
	notify("♥ Moment partagé gravé dans le Carnet (%d/6)." % shared_human_moments.size(), Color(0.68, 0.96, 0.78))
	state_changed.emit()
	save_game()
	return true


func has_human_moment(moment_id: String) -> bool:
	return shared_human_moments.has(moment_id)


func get_human_moment_count() -> int:
	return shared_human_moments.size()


func request_shake(intensity: float = 8.0, duration: float = 0.35) -> void:
	screen_shake_requested.emit(intensity, duration)


func add_diplomatic_lever() -> void:
	moral_ledger["diplomatic_levers_defused"] = mini(3, int(moral_ledger.get("diplomatic_levers_defused", 0)) + 1)
	state_changed.emit()
	save_game()


func add_civilian_protected() -> void:
	moral_ledger["civilians_protected"] = mini(4, int(moral_ledger.get("civilians_protected", 0)) + 1)
	state_changed.emit()
	save_game()


func set_cycle_flag(flag_name: String, value: Variant = true) -> void:
	cycle_flags[flag_name] = value
	state_changed.emit()


func get_cycle_flag(flag_name: String, default_val: Variant = false) -> Variant:
	return cycle_flags.get(flag_name, default_val)


func _recalculate_anomaly_tier() -> void:
	var new_tier := 0
	if loop_number >= 2:
		new_tier = 1
	if PuzzleGraph and (PuzzleGraph.is_solved("V01") or PuzzleGraph.is_solved("B02") or PuzzleGraph.is_solved("B04")):
		new_tier = maxi(new_tier, 2)
	var awakened := count_awakened_npcs(3)
	if awakened >= 1 or (InventoryManager and InventoryManager.count_relics() >= 1):
		new_tier = maxi(new_tier, 3)
	if PuzzleGraph and (PuzzleGraph.is_solved("H14") or PuzzleGraph.are_all_verrous_unlocked()):
		new_tier = 4
	if new_tier != anomaly_tier:
		anomaly_tier = new_tier
		anomaly_tier_changed.emit(anomaly_tier)


func count_awakened_npcs(min_level: int = 3) -> int:
	var count := 0
	for k in npc_residual_memory.keys():
		if int(npc_residual_memory[k]) >= min_level:
			count += 1
	return count


func trigger_loop_reset() -> void:
	loop_number += 1
	current_district = "esplanade_centrale"
	ordered_coffee_this_loop = false
	cycle_flags.clear()

	# Activer les contre-mesures adaptatives si des failles ont été exploitées
	if PuzzleGraph and PuzzleGraph.is_solved("V01"):
		corrector_countermeasures["kiosk_countermeasure"] = true
	if PuzzleGraph and PuzzleGraph.is_solved("B09"):
		corrector_countermeasures["cafe_table_blocked"] = true
	if PuzzleGraph and (PuzzleGraph.is_solved("V07") or PuzzleGraph.is_solved("H03")):
		corrector_countermeasures["press_intern_planted"] = true

	if InventoryManager:
		InventoryManager.reset_cycle_items()

	_recalculate_anomaly_tier()
	save_game()
	loop_reset_started.emit(loop_number)
	state_changed.emit()


func compute_double_bilan(choice_break: bool) -> Dictionary:
	var levers := int(moral_ledger.get("diplomatic_levers_defused", 0))
	var civilians := int(moral_ledger.get("civilians_protected", 0))
	var sacrificed: Array = moral_ledger.get("npcs_sacrificed", [])
	var awakened := count_awakened_npcs(3)
	var moments := shared_human_moments.size()

	# FIN D — ROUTE FROIDE (L'ARCHIVISTE FROID — 2+ sacrifices)
	if sacrificed.size() >= 2:
		if not choice_break:
			return {
				"ending_code": "FIN_D_LOOP",
				"accent": Color(0.95, 0.35, 0.38),
				"title": "FIN D — L'ARCHIVISTE FROID (LE NOUVEAU DELCOUR)",
				"deaths_label": "0 mort officielle — mais %d trahisons gravées dans les cauchemars de Valcorne." % sacrificed.size(),
				"saved_label": "2 400 000 habitants maintenus dans une cage propre par un gardien qui ne les regarde même plus comme des vivants.",
				"moral_note": "Sacrifices commis : %d | Moments humains : %d/6 | Le Veilleur vous a cédé le registre par dégoût." % [sacrificed.size(), moments],
				"protagonist": "Vous enfilez l'imperméable gris sans trembler. À 08h00, Henri baisse les yeux quand vous passez devant sa vitrine.",
				"post_credit": "« Valcorne, 14 octobre, 08h00. Rendement optimal. Aucun sentiment détecté. »",
				"fluctuating": false
			}
		else:
			return {
				"ending_code": "FIN_D_BREAK",
				"accent": Color(0.95, 0.35, 0.38),
				"title": "FIN D — LE 15 OCTOBRE CYNIQUE (ROUTE FROIDE)",
				"deaths_label": "Trajectoire brisée : entre 45 000 et 180 000 morts potentielles — la ville avance dans la méfiance.",
				"saved_label": "La boucle est cassée, mais ceux que vous avez trahis (%d sacrifices) ne vous pardonneront jamais." % sacrificed.size(),
				"moral_note": "Sacrifices commis : %d | Leviers : %d/3 | Léo, Henri et Kael ferment leurs volets au lever du jour." % [sacrificed.size(), levers],
				"protagonist": "Le 15 octobre se lève sous un ciel gris fer. Vous êtes libre — et totalement seul sur l'Esplanade.",
				"post_credit": "« Valcorne, 15 octobre, 08h00. Le temps reprend. La confiance, non. »",
				"fluctuating": true
			}

	# FIN C — VRAIE FIN SECRÈTE (LE 15 OCTOBRE PRÉPARÉ)
	if choice_break and sacrificed.is_empty() and levers >= 3 and civilians >= 4 and (awakened >= 3 or moments >= 4):
		return {
			"ending_code": "FIN_C_TRUE",
			"accent": Color(0.45, 0.96, 0.72),
			"title": "★ VRAIE FIN — LE 15 OCTOBRE PRÉPARÉ",
			"deaths_label": "Guerre préventive désamorcée : 0 victime militaire. L'avenir reste mortel, fragile — et profondément humain.",
			"saved_label": "2 400 000 habitants entrent dans le 15 octobre lucides, solidaires et libres de grandir (+1,2 M de naissances futures).",
			"moral_note": "0 sacrifice | Leviers désamorcés : %d/3 | Civils protégés : %d/4 | Moments humains : %d/6 | Citoyens éveillés : %d" % [levers, civilians, moments, awakened],
			"protagonist": "Le Veilleur sourit enfin et s'efface dans l'aube. Chez Henri, une nouvelle encoche au crayon marque 1m15. Léo vous attend pour la soupe aux poireaux, et la Une de Claire titre : « NOUS AVONS FAIT UNE ERREUR. »",
			"post_credit": "« Valcorne, mercredi 15 octobre, 08h01. Pour la première fois, le café a le goût de demain. »",
			"fluctuating": false
		}

	if not choice_break:
		# FIN A — MAINTENIR LA BOUCLE (chiffres figés, propres, horodatés)
		return {
			"ending_code": "FIN_A",
			"accent": Color(0.96, 0.85, 0.50),
			"title": "FIN A — MAINTENIR LA BOUCLE",
			"deaths_label": "0 mort définitive enregistrée (18 400 victimes réinitialisées chaque matin à 08h00).",
			"saved_label": "2 400 000 habitants de Valcorne protégés d'une guerre irréversible. Mais : 0 naissance future.",
			"moral_note": "Sacrifices mémorisés : %d | Moments humains : %d/6 | PNJ éveillés à contenir : %d" % [sacrificed.size(), moments, awakened],
			"protagonist": "Le Veilleur disparaît, soulagé. À 08h00, c'est vous qui portez le registre gris sur l'Esplanade. Henri vous tend votre tasse — vous connaissez déjà chaque mot qu'il va prononcer.",
			"post_credit": "« Valcorne, 14 octobre, 08h00. Tout est en ordre. »",
			"fluctuating": false
		}
	else:
		# FIN B — BRISER LA BOUCLE (fourchettes instables)
		var min_deaths := maxi(1200, 12000 - levers * 3000 - awakened * 800 - moments * 400)
		var max_deaths := maxi(min_deaths + 5000, 240000 - levers * 55000 - civilians * 15000)
		var min_saved := 140000 + civilians * 28000 + levers * 22000 + moments * 10000
		var max_saved := min_saved + 185000 + awakened * 18000
		return {
			"ending_code": "FIN_B",
			"accent": Color(0.68, 0.88, 1.0),
			"title": "FIN B — BRISER LA BOUCLE (L'INCONNU)",
			"deaths_label": "Trajectoire non garantie : entre %d et %d morts potentielles sur 10 ans." % [min_deaths, max_deaths],
			"saved_label": "Entre %d et %d vies potentiellement sauvées + ~1,1 M de naissances rendues possibles sur 25 ans." % [min_saved, max_saved],
			"moral_note": "Leviers diplomatiques : %d/3 | Civils protégés : %d/4 | Moments humains : %d/6 | Fractures morales : %d" % [levers, civilians, moments, sacrificed.size()],
			"protagonist": "Le 15 octobre se lève sous un ciel d'une couleur inédite. Aucun horaire n'est inscrit dans votre Carnet — et pour la première fois, vous n'avez aucune idée de ce qui va arriver à 08h05.",
			"post_credit": "« Valcorne, 15 octobre, 08h00. Aucune archive trouvée pour cette date. »",
			"fluctuating": true
		}


func get_slot_path(slot: int = -1) -> String:
	var s := active_slot if slot < 1 else clampi(slot, 1, MAX_SAVE_SLOTS)
	return "user://valcorne_save_slot%d.json" % s


func has_slot_save(slot: int) -> bool:
	var p := get_slot_path(slot)
	if FileAccess.file_exists(p):
		return true
	return slot == 1 and FileAccess.file_exists(SAVE_PATH)


func get_slot_summary(slot: int) -> Dictionary:
	var p := get_slot_path(slot)
	if not FileAccess.file_exists(p) and slot == 1 and FileAccess.file_exists(SAVE_PATH):
		p = SAVE_PATH
	if not FileAccess.file_exists(p):
		return {"exists": false, "slot": slot}
	var f := FileAccess.open(p, FileAccess.READ)
	if not f:
		return {"exists": false, "slot": slot}
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return {"exists": false, "slot": slot}
	var solved: Array = parsed.get("puzzles_solved", [])
	return {
		"exists": true,
		"slot": slot,
		"loop": int(parsed.get("loop_number", 1)),
		"solved": solved.size(),
		"district": str(parsed.get("current_district", "esplanade_centrale")),
		"time": int(parsed.get("current_time_minutes", 480))
	}


func switch_slot(slot: int) -> void:
	active_slot = clampi(slot, 1, MAX_SAVE_SLOTS)
	if has_slot_save(active_slot):
		load_game(active_slot)
		_restore_subsystems()
	else:
		reset_full_save(false)


func save_game(slot: int = -1) -> void:
	var target_path := get_slot_path(slot)
	var payload := {
		"loop_number": loop_number,
		"current_time_minutes": TimeManager.current_minutes if TimeManager else 480,
		"triggered_milestones": TimeManager.serialize_milestones() if TimeManager else [],
		"played_story_scenes": StoryManager.serialize() if StoryManager else [],
		"current_district": current_district,
		"known_facts": known_facts,
		"future_quotes_unlocked": future_quotes_unlocked,
		"npc_residual_memory": npc_residual_memory,
		"corrector_countermeasures": corrector_countermeasures,
		"bakery_coffee_streak": bakery_coffee_streak,
		"moral_ledger": moral_ledger,
		"shared_human_moments": shared_human_moments,
		"anomaly_tier": anomaly_tier,
		"puzzles_solved": PuzzleGraph.solved_puzzles.keys() if PuzzleGraph else [],
		"puzzles_discovered": PuzzleGraph.discovered_puzzles.keys() if PuzzleGraph else [],
		"clues_unlocked": PuzzleGraph.unlocked_clues.keys() if PuzzleGraph else [],
		"inventory": InventoryManager.serialize() if InventoryManager else {}
	}
	var f := FileAccess.open(target_path, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(payload, "  "))
		f.close()


func load_game(slot: int = -1) -> void:
	var target_path := get_slot_path(slot)
	if not FileAccess.file_exists(target_path) and (slot <= 1 and active_slot == 1) and FileAccess.file_exists(SAVE_PATH):
		target_path = SAVE_PATH
	if not FileAccess.file_exists(target_path):
		return
	var f := FileAccess.open(target_path, FileAccess.READ)
	if not f:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	loop_number = int(parsed.get("loop_number", 1))
	current_district = str(parsed.get("current_district", "esplanade_centrale"))
	known_facts = parsed.get("known_facts", {})
	future_quotes_unlocked = parsed.get("future_quotes_unlocked", {})
	var saved_mem: Dictionary = parsed.get("npc_residual_memory", {})
	for k in saved_mem.keys():
		npc_residual_memory[k] = int(saved_mem[k])
	var saved_cm: Dictionary = parsed.get("corrector_countermeasures", {})
	for k in saved_cm.keys():
		corrector_countermeasures[k] = saved_cm[k]
	bakery_coffee_streak = int(parsed.get("bakery_coffee_streak", 0))
	var saved_moral: Dictionary = parsed.get("moral_ledger", {})
	for k in saved_moral.keys():
		moral_ledger[k] = saved_moral[k]
	shared_human_moments = parsed.get("shared_human_moments", {})
	anomaly_tier = int(parsed.get("anomaly_tier", 0))
	_pending_save_data = parsed


func reset_full_save(delete_file: bool = true) -> void:
	var target_path := get_slot_path()
	if delete_file and FileAccess.file_exists(target_path):
		DirAccess.remove_absolute(target_path)
	if delete_file and active_slot == 1 and FileAccess.file_exists(SAVE_PATH):
		DirAccess.remove_absolute(SAVE_PATH)
	loop_number = 1
	current_district = "esplanade_centrale"
	known_facts.clear()
	future_quotes_unlocked.clear()
	for k in npc_residual_memory.keys():
		npc_residual_memory[k] = 0
	corrector_countermeasures = {
		"kiosk_countermeasure": false,
		"cafe_table_blocked": false,
		"press_intern_planted": false,
		"clock_freeze_observed": 0
	}
	bakery_coffee_streak = 0
	ordered_coffee_this_loop = false
	moral_ledger = {
		"npcs_sacrificed": [],
		"diplomatic_levers_defused": 0,
		"civilians_protected": 0
	}
	shared_human_moments.clear()
	anomaly_tier = 0
	cycle_flags.clear()
	if StoryManager:
		StoryManager.played_story_scenes.clear()
	if InventoryManager:
		InventoryManager.reset_all()
	if PuzzleGraph:
		PuzzleGraph.reset_all()
	if TimeManager:
		TimeManager.reset_to_morning()
	state_changed.emit()
