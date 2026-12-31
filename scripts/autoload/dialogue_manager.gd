extends Node
## DialogueManager — Charge les PNJ et quartiers, orchestre les dialogues,
## câble automatiquement les 84 énigmes (PNJ, Duels, Objets de Cycle répétables),
## la Mémoire Résiduelle et les 5 Duels Rhétoriques (dont le Duel Inversé du Gardien).

signal dialogue_started(payload: Dictionary)
signal dialogue_ended
signal duel_requested(duel_config: Dictionary)
signal district_change_requested(district_id: String)

const NPCS_PATH := "res://data/npcs.json"
const DISTRICTS_PATH := "res://data/districts.json"

var npcs_db: Dictionary = {}
var districts_db: Dictionary = {}
var is_dialogue_active: bool = false


func _ready() -> void:
	_load_json_list(NPCS_PATH, "npcs", npcs_db)
	_load_json_list(DISTRICTS_PATH, "districts", districts_db)


func _load_json_list(path: String, key: String, target: Dictionary) -> void:
	if not FileAccess.file_exists(path):
		push_error("DialogueManager: %s introuvable" % path)
		return
	var f := FileAccess.open(path, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) == TYPE_DICTIONARY and parsed.has(key):
		for entry in parsed[key]:
			target[entry["id"]] = entry


func get_npc(npc_id: String) -> Dictionary:
	return npcs_db.get(npc_id, {})


func get_district(district_id: String) -> Dictionary:
	return districts_db.get(district_id, {})


func get_all_districts() -> Array:
	return districts_db.values()


func is_npc_present(npc_id: String, district_id: String, minutes: int) -> Dictionary:
	var npc := get_npc(npc_id)
	if npc.is_empty():
		return { "present": false, "spot": "" }
	var min_loop := int(npc.get("min_loop", 1))
	if GameState and GameState.loop_number < min_loop:
		return { "present": false, "spot": "" }
	for slot in npc.get("schedule", []):
		if slot["district"] == district_id and minutes >= int(slot["from"]) and minutes < int(slot["to"]):
			return { "present": true, "spot": slot.get("spot", "") }
	return { "present": false, "spot": "" }


func start_dialogue(payload: Dictionary) -> void:
	is_dialogue_active = true
	dialogue_started.emit(payload)


func end_dialogue() -> void:
	is_dialogue_active = false
	dialogue_ended.emit()


func request_duel(duel_config: Dictionary) -> void:
	is_dialogue_active = false
	dialogue_ended.emit()
	duel_requested.emit(duel_config)


func request_district_change(district_id: String) -> void:
	district_change_requested.emit(district_id)


func get_duel_config(opponent_id: String) -> Dictionary:
	match opponent_id:
		"ministre_delcour":
			return {
				"opponent_id": "ministre_delcour",
				"opponent_name": "Armand Delcour — Ministre des Finances",
				"hp": 3,
				"inverted": false,
				"time_slow_mode": false,
				"puzzle_on_win": "B10",
				"accent": Color(0.32, 0.55, 0.90),
				"taunts": [
					"« 12 % ! Pas un dixième de plus ! Les chiffres obéissent au ministère ! »",
					"« Sans cette guerre préventive, l'audit de demain me dévore ! »",
					"« Le Directeur lui-même couvre nos écritures ! Taisez-vous ! »"
				],
				"projectiles": ["12,0 % !", "AUDIT REJETÉ", "DÉCRET", "SECRET D'ÉTAT", "BUDGET CLOS"]
			}
		"claire_moreau":
			return {
				"opponent_id": "claire_moreau",
				"opponent_name": "Claire Moreau — Rédactrice en chef",
				"hp": 3,
				"inverted": false,
				"time_slow_mode": false,
				"puzzle_on_win": "V13",
				"accent": Color(0.88, 0.48, 0.37),
				"taunts": [
					"« Le public achète la peur, pas la nuance ! Ma Une de 12h00 est déjà sous presse ! »",
					"« Une enveloppe brune ? Ce sont des frais de représentation parfaitement légaux ! »",
					"« Si je publie la vérité sur la Commission, qui protègera mon journal ?! »"
				],
				"projectiles": ["BREAKING NEWS", "URGENCE !", "ÉDITION SPÉCIALE", "PANIQUE", "SLOGAN"]
			}
		"correcteur_vermeer":
			return {
				"opponent_id": "correcteur_vermeer",
				"opponent_name": "M. Vermeer — Le Correcteur (Commission de Stabilité)",
				"hp": 4,
				"inverted": false,
				"time_slow_mode": true,
				"puzzle_on_win": "S15",
				"accent": Color(0.68, 0.45, 0.95),
				"taunts": [
					"« Protocole-00-Valcorne. Votre trajectoire dévie de la stabilité prévue. »",
					"« Chaque seconde que vous forcez sera corrigée. Reculez dans la boucle. »",
					"« Vous esquivez à contre-courant... Anomalie non répertoriée ! »",
					"« Dissonance critique... Signal de correction interrompu ! »"
				],
				"projectiles": ["CONFORMITÉ", "CORRECTION", "STABILITÉ", "08h00", "EFFACER"]
			}
		"general_vane":
			return {
				"opponent_id": "general_vane",
				"opponent_name": "Général Hector Vane — Chef d'État-Major",
				"hp": 4,
				"inverted": false,
				"time_slow_mode": false,
				"puzzle_on_win": "B18",
				"accent": Color(0.85, 0.28, 0.28),
				"taunts": [
					"« TRAHISON ! Remettre en cause nos radars devant le Parlement ?! »",
					"« L'opération Bouclier Creux est classée ! Vous n'avez aucune preuve ! »",
					"« Si vous faites annuler ce vote, c'est toute la hiérarchie qui s'effondre ! »",
					"« ASSEZ ! Le Protocole 4-B nous protège depuis... depuis le Cycle 0 ! »"
				],
				"projectiles": ["FERMETÉ !", "TRAHISON", "ORDRE !", "RADAR ROUGE", "MÉDAILLE"]
			}
		"gardien":
			var sacs: Array = GameState.moral_ledger.get("npcs_sacrificed", []) if GameState else []
			var mirror_line := "« Tu prétends vouloir les libérer... ou est-ce simplement que tu t'ennuies ? »"
			if sacs.size() > 0:
				mirror_line = "« Dès que tu as compris que la journée recommençait, tu as sacrifié %d innocent(s) pour gagner du temps. »" % sacs.size()
			var secret_line := "« 4 812 matins sans un seul cimetière de plus. Repose-toi, Archiviste. »"
			if InventoryManager and InventoryManager.has_item("O15"):
				secret_line = "« [PAGE DU CYCLE 0] Tu te souviens enfin... C'est ta propre signature qui a verrouillé le 14 octobre pour sauver Valcorne. »"
			return {
				"opponent_id": "gardien",
				"opponent_name": "Le Veilleur — Gardien du Temps (Archiviste Zéro)",
				"hp": 3,
				"inverted": true,
				"time_slow_mode": false,
				"puzzle_on_win": "R07",
				"accent": Color(0.95, 0.82, 0.40),
				"taunts": [
					secret_line,
					"« Regarde la Gare Centrale. Si tu coupes le mécanisme, Léo Marchand devient mortel pour de bon. »",
					mirror_line
				],
				"projectiles": ["Café chaud", "08h00 calme", "Personne ne meurt", "Reste ici", "Tout est en ordre"]
			}
		_:
			return {}


func build_npc_dialogue(npc_id: String) -> Dictionary:
	var npc := get_npc(npc_id)
	if npc.is_empty():
		return {}

	var mem := GameState.get_residual_memory(npc_id) if GameState else 0
	var lines: Dictionary = npc.get("residual_lines", {})
	var base_line: String = lines.get(str(mem), lines.get("0", "..."))
	var choices: Array = []

	# 1. Actions de base et récupération d'Objets de Cycle répétables
	match npc_id:
		"boulanger":
			choices.append({
				"label": "Commander le Café « Spécial » / Thé (O08 — 15 min)",
				"action": func():
					TimeManager.advance_time(15, "Café du Coin")
					InventoryManager.add_item("O08")
					if not GameState.ordered_coffee_this_loop:
						GameState.ordered_coffee_this_loop = true
						GameState.bakery_coffee_streak += 1
						if GameState.bakery_coffee_streak >= 2:
							GameState.add_residual_memory("boulanger", 1)
							PuzzleGraph.solve_puzzle("H01", true)
			})
		"directeur":
			if not InventoryManager.has_item("O04"):
				choices.append({
					"label": "Prendre le Tampon « Ajourné » sur son bureau (O04 — 0 min)",
					"action": func():
						InventoryManager.add_item("O04")
						GameState.add_fact("tampon_ajourne", "Le Tampon « Ajourné » retarde tout ordre officiel de 30 minutes.")
				})
		"vigile":
			if PuzzleGraph.is_solved("V01") and not InventoryManager.has_item("O06"):
				var cm_kiosk: bool = GameState.corrector_countermeasures.get("kiosk_countermeasure", false) and not PuzzleGraph.is_solved("H08")
				var k_cost := 30 if cm_kiosk else 15
				var k_tag := "[Contre-mesure Kiosque]" if cm_kiosk else "[Boucle maîtrisée]"
				choices.append({
					"label": "%s Récupérer le Passe-Partout des Archives (O06 — %d min)" % [k_tag, k_cost],
					"action": func():
						TimeManager.advance_time(k_cost, "Passe-Partout")
						InventoryManager.add_item("O06")
				})
		"claire_moreau":
			if GameState.corrector_countermeasures.get("press_intern_planted", false):
				base_line += "\n\n[CONTRE-MESURE] Un stagiaire en gris sans ombre note chaque mot dans le coin de la rédaction."
			if PuzzleGraph.is_solved("V07") and not InventoryManager.has_item("O09"):
				var intern_active: bool = GameState.corrector_countermeasures.get("press_intern_planted", false) and not InventoryManager.has_item("O13")
				var p_cost := 15 if intern_active else 0
				var p_tag := "[Éviter le Stagiaire gris]" if intern_active else "[Boucle maîtrisée]"
				choices.append({
					"label": "%s Emprunter le Badge Presse Officiel (O09 — %d min)" % [p_tag, p_cost],
					"action": func():
						if p_cost > 0:
							TimeManager.advance_time(p_cost, "Diversion Stagiaire")
						InventoryManager.add_item("O09")
				})
		"leo_marchand":
			choices.append({
				"label": "Parler à Léo de son train de 13h30 (15 min)",
				"action": func():
					TimeManager.advance_time(15, "Entretien Léo")
					GameState.add_fact("leo_train_1330", "Léo Marchand est conscrit pour le train de 13h30 Voie 4.")
					if GameState.loop_number >= 2:
						GameState.add_residual_memory("leo_marchand", 1)
			})

	# 2. Câblage automatique de TOUTES les énigmes (trigger_kind == "npc") pour ce PNJ
	if PuzzleGraph:
		for p in PuzzleGraph.get_puzzles_for_target("npc", npc_id):
			var pid: String = p["id"]
			if PuzzleGraph.is_solved(pid):
				continue
			PuzzleGraph.discover_puzzle(pid, true)
			var check := PuzzleGraph.can_solve(pid, false)
			var cost := int(p.get("time_cost", 15))
			if check["ok"]:
				var is_interactive := StoryManager and StoryManager.has_challenge(pid)
				var label := ("🧩 [ÉNIGME %s] %s (%d min)" if is_interactive else "[%s] %s (%d min)") % [pid, p["title"], cost]
				var puzzle_id_copy: String = pid
				choices.append({
					"label": label,
					"action": func():
						if cost > 0:
							TimeManager.advance_time(cost, p["title"])
						if StoryManager and StoryManager.has_challenge(puzzle_id_copy):
							StoryManager.launch_challenge(puzzle_id_copy)
						else:
							PuzzleGraph.solve_puzzle(puzzle_id_copy, true)
				})
			else:
				var miss_txt := ", ".join(check["missing"])
				choices.append({
					"label": "🔒 [%s] %s — Manque : %s" % [pid, p["title"], miss_txt],
					"disabled": true,
					"action": func(): pass
				})

		# 3. Câblage automatique des Duels Rhétoriques (trigger_kind == "duel") pour ce PNJ
		for p in PuzzleGraph.get_puzzles_for_target("duel", npc_id):
			var pid: String = p["id"]
			var duel_cfg := get_duel_config(npc_id)
			if duel_cfg.is_empty():
				continue
			PuzzleGraph.discover_puzzle(pid, true)
			var check := PuzzleGraph.can_solve(pid, false)
			var cost := int(p.get("time_cost", 30))
			var tag := "[DUEL INVERSÉ]" if duel_cfg.get("inverted", false) else "[DUEL RHÉTORIQUE]"
			if check["ok"] or PuzzleGraph.is_solved(pid):
				choices.append({
					"label": "%s [%s] %s (%d min)" % [tag, pid, p["title"], cost],
					"action": func():
						if cost > 0:
							TimeManager.advance_time(cost, p["title"])
						if npc_id == "gardien" and StoryManager:
							StoryManager.play_story_scene("guardian_plea", false, func():
								request_duel(duel_cfg)
							)
						else:
							request_duel(duel_cfg)
				})
			else:
				var miss_txt := ", ".join(check["missing"])
				choices.append({
					"label": "🔒 %s [%s] %s — Manque : %s" % [tag, pid, p["title"], miss_txt],
					"disabled": true,
					"action": func(): pass
				})

	choices.append({
		"label": "Mettre fin à la conversation (0 min)",
		"action": func(): pass
	})

	return {
		"npc_id": npc_id,
		"speaker": npc.get("name", npc_id),
		"role": npc.get("role", ""),
		"sprite_path": npc.get("sprite_path", ""),
		"is_single_sprite": npc.get("is_single_sprite", false),
		"accent": Color(npc.get("accent_color", "#ffffff")),
		"voice_pitch": float(npc.get("voice_pitch", 1.0)),
		"residual_level": mem,
		"text": base_line,
		"choices": choices
	}
