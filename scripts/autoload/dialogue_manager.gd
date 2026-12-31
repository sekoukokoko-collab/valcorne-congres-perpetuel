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
				"boss_pattern": "delcour",
				"opponent_name": "Armand Delcour — Ministre des Finances",
				"mechanic_hint": "MAQUILLAGE COMPTABLE : ses chiffres dévient brusquement à mi-course !",
				"hp": 3,
				"inverted": false,
				"time_slow_mode": false,
				"puzzle_on_win": "B10",
				"accent": Color(0.32, 0.55, 0.90),
				"taunts": [
					"« 12,0 % ! Pas un dixième de plus ! Les chiffres obéissent au ministère, pas aux faits ! »",
					"« Sans cette guerre préventive, la Cour des Comptes m'écorche demain matin ! »",
					"« 4,7 milliards ? Une simple erreur d'arrondi patriotique ! Taisez-vous ! »"
				],
				"projectiles": ["12,0 % → 12,4 %", "AUDIT REJETÉ", "DÉCRET", "4,7 Mds", "BUDGET CLOS"]
			}
		"claire_moreau":
			return {
				"opponent_id": "claire_moreau",
				"boss_pattern": "claire",
				"opponent_name": "Claire Moreau — Rédactrice en chef",
				"mechanic_hint": "ÉDITION SPÉCIALE : esquivez les bandeaux BREAKING NEWS en passant par la brèche !",
				"hp": 3,
				"inverted": false,
				"time_slow_mode": false,
				"puzzle_on_win": "V13",
				"accent": Color(0.88, 0.48, 0.37),
				"taunts": [
					"« Le public achète la peur, pas la nuance ! Ma Une de 12h00 est déjà sous presse ! »",
					"« Une enveloppe brune ? Ce sont des frais de représentation parfaitement légaux ! »",
					"« Si je publie la vérité sur la Commission, qui protègera mon journal demain ?! »"
				],
				"projectiles": ["BREAKING NEWS", "URGENCE !", "ÉDITION SPÉCIALE", "PANIQUE", "SLOGAN 72pt"]
			}
		"correcteur_vermeer":
			return {
				"opponent_id": "correcteur_vermeer",
				"boss_pattern": "vermeer",
				"opponent_name": "M. Vermeer — Le Correcteur (Commission de Stabilité)",
				"mechanic_hint": "REMBOBINAGE : M. Vermeer fige puis inverse la trajectoire de ses projectiles !",
				"hp": 4,
				"inverted": false,
				"time_slow_mode": true,
				"puzzle_on_win": "S15",
				"accent": Color(0.68, 0.45, 0.95),
				"taunts": [
					"« Protocole-00-Valcorne. Votre trajectoire dévie de la stabilité optimale. »",
					"« Chaque seconde que vous forcez sera rembobinée. Reculez dans la boucle. »",
					"« Vous esquivez à contre-courant... Anomalie non répertoriée ! »",
					"« Dissonance critique... Signal de correction interrompu ! »"
				],
				"projectiles": ["CONFORMITÉ", "CORRECTION", "STABILITÉ", "08h00", "REMBOBINER"]
			}
		"general_vane":
			return {
				"opponent_id": "general_vane",
				"boss_pattern": "vane",
				"opponent_name": "Général Hector Vane — Chef d'État-Major",
				"mechanic_hint": "RADAR ROUGE : esquivez les salves radiales et attrapez les ÉCHOS DORÉS pour contre-attaquer !",
				"hp": 4,
				"inverted": false,
				"time_slow_mode": false,
				"puzzle_on_win": "B18",
				"accent": Color(0.85, 0.28, 0.28),
				"taunts": [
					"« TRAHISON ! Remettre en cause nos radars devant le Parlement ?! »",
					"« L'opération Bouclier Creux est classée ! Et ces points radar n'étaient PAS des oies ! »",
					"« Si vous faites annuler ce vote, je ne suis plus qu'une blague en uniforme ! »",
					"« ASSEZ ! Le Protocole 4-B nous protège depuis... depuis le Cycle 0 ! »"
				],
				"projectiles": ["FERMETÉ !", "TRAHISON", "ORDRE !", "RADAR ROUGE", "MÉDAILLE"]
			}
		"gardien":
			var sacs: Array = GameState.moral_ledger.get("npcs_sacrificed", []) if GameState else []
			var cold_route := sacs.size() >= 2
			var mirror_line := "« Tu prétends vouloir les libérer... ou est-ce simplement que tu t'ennuies ? »"
			if cold_route:
				mirror_line = "« %d trahisons pour gagner quelques minutes. Tu n'es pas un libérateur : tu es un comptable du temps. »" % sacs.size()
			elif sacs.size() > 0:
				mirror_line = "« Dès que tu as compris que la journée recommençait, tu as sacrifié %d innocent(s) pour gagner du temps. »" % sacs.size()
			var secret_line := "« 4 812 matins sans un seul cimetière de plus. Repose-toi, Archiviste. »"
			if InventoryManager and InventoryManager.has_item("O15"):
				secret_line = "« [PAGE DU CYCLE 0] Tu te souviens enfin... C'est ta propre signature qui a verrouillé le 14 octobre pour sauver Valcorne. »"
			var personal_line := "« Regarde la Gare Centrale. Si tu coupes le mécanisme, Léo Marchand devient mortel pour de bon. »"
			if GameState and GameState.has_human_moment("moment_henri_1m14") and GameState.has_human_moment("moment_leo_pulls"):
				personal_line = "« Tu as écouté Henri parler d'1m14, tu as promis la soupe aux poireaux à Léo... Si tu brises la boucle, tu devras tenir cette promesse dans un monde qui saigne. »"
			var proj := ["Café chaud", "08h00 calme", "Personne ne meurt", "Reste ici", "Tout est en ordre"]
			if GameState:
				if GameState.has_human_moment("moment_henri_1m14"):
					proj.append("Encoche 1m14")
				if GameState.has_human_moment("moment_leo_pulls"):
					proj.append("Pull moutarde")
				if GameState.has_human_moment("moment_kael_croises"):
					proj.append("7 Horizontal")
			return {
				"opponent_id": "gardien",
				"boss_pattern": "gardien",
				"cold_route": cold_route,
				"opponent_name": "Le Veilleur — Gardien du Temps (Archiviste Zéro)",
				"mechanic_hint": "ARÈNE DU SOUVENIR : la boîte se resserre doucement pendant que les souvenirs gravitent autour de vous.",
				"hp": 3,
				"inverted": true,
				"time_slow_mode": false,
				"puzzle_on_win": "R07",
				"accent": Color(0.95, 0.38, 0.40) if cold_route else Color(0.95, 0.82, 0.40),
				"taunts": [
					secret_line,
					personal_line,
					mirror_line
				],
				"projectiles": proj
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
	var mood_override := ""
	var choices: Array = []

	# 0. Échos post-trahison inter-boucles (façon Undertale : ils sentent le froid de tes resets)
	if GameState:
		if npc_id == "claire_moreau" and GameState.has_sacrifice("journaliste_denoncee_H02"):
			base_line += "\n\n[ÉCHO DE TRAHISON] « Bizarre... j'ai soudain envie de fermer mon tiroir à clé quand vous approchez. Comme si vous m'aviez déjà vendue dans un autre rêve. »"
			mood_override = "Méfiance glaciale"
		elif npc_id == "leo_marchand" and GameState.has_sacrifice("leo_marchand_arrested"):
			base_line += "\n\n[ÉCHO DE TRAHISON] « Hé... pourquoi mes poignets me font mal quand vous me regardez ? On ne se connaît pas... alors pourquoi j'ai peur de vous ? »"
			mood_override = "Crainte inexplicable"
		elif npc_id == "boulanger" and GameState.has_sacrifice("henri_denounced"):
			base_line += "\n\n[ÉCHO DE TRAHISON] « Tiens... d'habitude je vous offre un croissant. Ce matin j'ai eu un drôle de goût amer en vous voyant pousser la porte. Mon petit a même reculé derrière le comptoir. »"
			mood_override = "Cœur serré"
		elif npc_id == "vigile" and GameState.has_sacrifice("kael_fired"):
			base_line += "\n\n[ÉCHO DE TRAHISON] « Un conseil, collègue : ne me souriez pas comme ça. J'ai rêvé qu'un type avec exactement votre manteau me faisait virer pour gagner quinze minutes. »"
			mood_override = "Regard froid"

	# 1. Actions de base, moments humains (scènes de respiration), et dilemmes moraux cruels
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
			if GameState and not GameState.has_human_moment("moment_henri_1m14"):
				choices.append({
					"label": "♥ [MOMENT HUMAIN] Prendre 5 min pour parler de son fils (5 min)",
					"action": func():
						TimeManager.advance_time(5, "Discussion avec Henri")
						GameState.record_human_moment("moment_henri_1m14")
						GameState.add_residual_memory("boulanger", 1)
						if StoryManager:
							StoryManager.play_story_scene("moment_henri_1m14", false)
				})
		"directeur":
			if not InventoryManager.has_item("O04"):
				choices.append({
					"label": "Prendre le Tampon « Ajourné » sur son bureau (O04 — 0 min)",
					"action": func():
						InventoryManager.add_item("O04")
						GameState.add_fact("tampon_ajourne", "Le Tampon « Ajourné » retarde tout ordre officiel de 30 minutes.")
				})
			if GameState and not GameState.has_human_moment("moment_directeur_tampon"):
				choices.append({
					"label": "♥ [MOMENT HUMAIN] Lui demander ce qu'il ferait sans son tampon (5 min)",
					"action": func():
						TimeManager.advance_time(5, "Confession du Directeur")
						GameState.record_human_moment("moment_directeur_tampon")
						GameState.add_residual_memory("directeur", 1)
						if StoryManager:
							StoryManager.play_story_scene("moment_directeur_tampon", false)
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
			if GameState and not GameState.has_human_moment("moment_kael_croises"):
				choices.append({
					"label": "♥ [MOMENT HUMAIN] L'aider sur le 7 horizontal de sa grille (5 min)",
					"action": func():
						TimeManager.advance_time(5, "Mots croisés avec Kael")
						GameState.record_human_moment("moment_kael_croises")
						GameState.add_residual_memory("vigile", 1)
						if StoryManager:
							StoryManager.play_story_scene("moment_kael_croises", false)
				})
			if not InventoryManager.has_item("O06") and GameState and not GameState.has_sacrifice("kael_fired"):
				choices.append({
					"label": "⚖ [RACCOURCI CRUEL] Signaler Kael pour abandon de poste → O06 immédiat (0 min)",
					"action": func():
						InventoryManager.add_item("O06")
						GameState.record_sacrifice("kael_fired")
						if StoryManager:
							StoryManager.play_story_scene("betrayal_kael", false)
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
			if GameState and not GameState.has_human_moment("moment_claire_une"):
				choices.append({
					"label": "♥ [MOMENT HUMAIN] Lui demander pourquoi elle fait encore ce métier (5 min)",
					"action": func():
						TimeManager.advance_time(5, "Confession de Claire")
						GameState.record_human_moment("moment_claire_une")
						GameState.add_residual_memory("claire_moreau", 1)
						if StoryManager:
							StoryManager.play_story_scene("moment_claire_une", false)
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
			if GameState and not GameState.has_human_moment("moment_leo_pulls"):
				choices.append({
					"label": "♥ [MOMENT HUMAIN] Plaisanter sur les deux pulls de sa mère (5 min)",
					"action": func():
						TimeManager.advance_time(5, "Rire avec Léo")
						GameState.record_human_moment("moment_leo_pulls")
						GameState.add_residual_memory("leo_marchand", 1)
						if StoryManager:
							StoryManager.play_story_scene("moment_leo_pulls", false)
				})
			if not InventoryManager.has_item("O11") and GameState and not GameState.has_sacrifice("leo_marchand_arrested"):
				choices.append({
					"label": "⚖ [RACCOURCI CRUEL] Signaler Léo comme déserteur → Faux Ordre O11 gratuit (0 min)",
					"action": func():
						InventoryManager.add_item("O11")
						GameState.record_sacrifice("leo_marchand_arrested")
						if StoryManager:
							StoryManager.play_story_scene("betrayal_leo", false)
				})
		"ministre_delcour":
			if not InventoryManager.has_item("O09") and GameState and not GameState.has_sacrifice("henri_denounced"):
				choices.append({
					"label": "⚖ [RACCOURCI CRUEL] Dénoncer le Café d'Henri à Delcour → Badge Presse O09 gratuit (0 min)",
					"action": func():
						InventoryManager.add_item("O09")
						GameState.record_sacrifice("henri_denounced")
						if StoryManager:
							StoryManager.play_story_scene("betrayal_henri", false)
				})
		"general_vane":
			if GameState and not GameState.has_human_moment("moment_vane_oies") and (mem >= 2 or PuzzleGraph.is_solved("B04")):
				choices.append({
					"label": "♥ [MOMENT HUMAIN] Lui parler discrètement du banc d'oies sauvages (5 min)",
					"action": func():
						TimeManager.advance_time(5, "Confession du Général")
						GameState.record_human_moment("moment_vane_oies")
						GameState.add_residual_memory("general_vane", 1)
						if StoryManager:
							StoryManager.play_story_scene("moment_vane_oies", false)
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
							var scene_key := "guardian_cold_trial" if (GameState and GameState.get_sacrifice_count() >= 2) else "guardian_plea"
							StoryManager.play_story_scene(scene_key, false, func():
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
		"mood_override": mood_override,
		"text": base_line,
		"choices": choices
	}
