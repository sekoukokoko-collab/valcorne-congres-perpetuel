extends Node2D
class_name ValcorneInteractable
## Objet interactif universel de Valcorne :
## - Gère les fonctions spéciales (Métro, Banc / Montre à Décalage, Porte Invisible, Kiosque, Bureau Général)
## - Câble automatiquement TOUTES les énigmes de puzzles.json liées à son interactable_id
## - Permet de récupérer les Objets de Cycle répétables à chaque nouvelle boucle

@export var interactable_id: String = ""
@export var prompt_label: String = "Examiner"
@export var action_type: String = "puzzle_station" # puzzle_station | metro | bench | invisible_door | kiosk | general_desk | sas_protocole
@export_multiline var flavour_text: String = "Vous examinez attentivement cet endroit."

@onready var sprite: Sprite2D = get_node_or_null("Sprite2D")
@onready var title_tag: Label = get_node_or_null("TitleTag")


func _ready() -> void:
	if GameState:
		GameState.state_changed.connect(_refresh_state)
	if InventoryManager:
		InventoryManager.inventory_changed.connect(_refresh_state)
	_refresh_state()


func _refresh_state() -> void:
	if action_type == "invisible_door":
		var revealed := false
		if InventoryManager and InventoryManager.has_item("O13"):
			revealed = true
		if PuzzleGraph and (PuzzleGraph.is_solved("V06") or PuzzleGraph.is_solved("S12") or PuzzleGraph.is_solved("H12")):
			revealed = true
		if sprite:
			sprite.modulate = Color(0.78, 0.55, 1.0, 0.95) if revealed else Color(1, 1, 1, 0.14)
		if title_tag:
			title_tag.text = "Porte : Commission de Stabilité" if revealed else "Mur Nord (étrangement froid)"


func get_prompt_text() -> String:
	return prompt_label


func interact(_player: Node) -> void:
	match action_type:
		"metro":
			var main := get_tree().current_scene
			if main and main.has_method("open_metro_map"):
				main.open_metro_map()
			return

		"bench":
			_open_bench_menu()
			return

	# Construction dynamique du dialogue de la station (flavour + objets + énigmes câblées)
	var text := _build_dynamic_flavour()
	var choices: Array = []

	# Objets de cycle directement récupérables à certains lieux clés
	if action_type == "kiosk" and not InventoryManager.has_item("O05"):
		choices.append({
			"label": "Prendre l'Édition Spéciale du Journal (O05 — 0 min)",
			"action": func():
				InventoryManager.add_item("O05")
				GameState.add_fact("journal_14_oct", "Édition Spéciale du 14 octobre récupérée au kiosque.")
		})
	elif action_type == "general_desk" and not InventoryManager.has_item("O11"):
		choices.append({
			"label": "Récupérer le Faux Ordre de Mobilisation sur le bureau (O11 — 15 min)",
			"action": func():
				TimeManager.advance_time(15, "Bureau du Général")
				InventoryManager.add_item("O11")
				GameState.add_fact("faux_ordre_o11", "Ordre de mobilisation subtilisé à l'État-Major.")
		})

	# Câblage automatique des énigmes liées à interactable_id
	if PuzzleGraph and interactable_id != "":
		for p in PuzzleGraph.get_puzzles_for_target("interactable", interactable_id):
			var pid: String = p["id"]
			PuzzleGraph.discover_puzzle(pid, true)
			var rew: String = p.get("reward_item", "")
			var cost := int(p.get("time_cost", 15))

			if PuzzleGraph.is_solved(pid):
				# Si l'énigme donnait un Objet de Cycle perdu au reset, permettre de le re-collecter !
				if rew != "" and not InventoryManager.has_item(rew):
					var item_name: String = InventoryManager.get_item(rew).get("name", rew)
					choices.append({
						"label": "[Boucle maîtrisée — %s] Re-récupérer %s (%s) (%d min)" % [pid, item_name, rew, cost],
						"action": func():
							if cost > 0:
								TimeManager.advance_time(cost, item_name)
							InventoryManager.add_item(rew)
					})
				continue

			var check := PuzzleGraph.can_solve(pid, false)
			# Contre-mesure Café : un Correcteur occupe la table d'angle tant que V11 ou O13 n'est pas actif
			if interactable_id in ["cafe_arriere_salle", "cafe_serveur"] and GameState.corrector_countermeasures.get("cafe_table_blocked", false):
				if not PuzzleGraph.is_solved("V11") and not (InventoryManager and InventoryManager.has_item("O13")):
					check["ok"] = false
					check["missing"].append("Contre-mesure Café (résoudre V11 ou porter O13)")
			if check["ok"]:
				var pid_copy: String = pid
				var title_copy: String = p["title"]
				var is_interactive := StoryManager and StoryManager.has_challenge(pid)
				var prefix := "🧩 [ÉNIGME %s]" if is_interactive else "[%s]"
				choices.append({
					"label": "%s %s (%d min)" % [prefix % pid, title_copy, cost],
					"action": func():
						if cost > 0:
							TimeManager.advance_time(cost, title_copy)
						if StoryManager and StoryManager.has_challenge(pid_copy):
							StoryManager.launch_challenge(pid_copy)
						else:
							PuzzleGraph.solve_puzzle(pid_copy, true)
				})
			else:
				var miss_txt := ", ".join(check["missing"])
				choices.append({
					"label": "🔒 [%s] %s — Manque : %s" % [pid, p["title"], miss_txt],
					"disabled": true,
					"action": func(): pass
				})

	# Accès à la Salle des Horloges depuis la Porte Invisible du Hall Nord
	if action_type == "invisible_door":
		if PuzzleGraph.is_solved("R05") or PuzzleGraph.are_all_verrous_unlocked():
			choices.append({
				"label": "🚪 FRANCHIR LA PORTE NORD → La Salle des Horloges (Hors-Temps)",
				"action": func():
					DialogueManager.request_district_change("salle_des_horloges")
			})

	# Retour depuis la Salle des Horloges
	if action_type == "sas_protocole":
		choices.append({
			"label": "Revenir au Palais Législatif",
			"action": func():
				DialogueManager.request_district_change("palais_legislatif")
		})

	choices.append({ "label": "Fermer (0 min)", "action": func(): pass })

	DialogueManager.start_dialogue({
		"speaker": prompt_label,
		"role": _get_district_name(),
		"accent": Color(0.75, 0.88, 1.0),
		"voice_pitch": 0.95,
		"residual_level": -1,
		"text": text,
		"choices": choices
	})


func _build_dynamic_flavour() -> String:
	var txt := flavour_text
	var loop := GameState.loop_number if GameState else 1
	if interactable_id == "affiche_budget":
		var rate := "12,0 %" if loop == 1 else "12,4 %"
		txt = "AFFICHE OFFICIELLE DU BUDGET (Boucle %d) :\n« Déficit national maîtrisé à %s — Vote de défense préventive à 22h30. »" % [loop, rate]
		if loop >= 2:
			txt += "\n\n[ANOMALIE] Le chiffre a glissé de 12 % à 12,4 % (4,7 milliards cachés) !"
	elif interactable_id == "banniere_slogan":
		var slogans := ["RÉVOLUTION & SÉCURITÉ", "RÉFORME & PRÉVENTION", "TRANSITION & STABILITÉ"]
		var idx := mini(loop - 1, slogans.size() - 1)
		txt = "Grande bannière du Congrès (Boucle %d) :\n« %s »\nLes initiales mutent à chaque cycle : R → R → T." % [loop, slogans[idx]]
	elif interactable_id == "horloge_hall":
		txt = "Votre Montre indique %s, mais l'horloge murale perd 15 secondes exactes à chaque passage d'un Correcteur." % TimeManager.get_time_string()
	elif interactable_id == "kiosque_esplanade" and GameState.corrector_countermeasures.get("kiosk_countermeasure", false):
		txt += "\n\n[CONTRE-MESURE] Un homme en imperméable gris sans ombre tend un journal neuf au vigile pour neutraliser votre plan."
	elif interactable_id in ["cafe_arriere_salle", "cafe_serveur"] and GameState.corrector_countermeasures.get("cafe_table_blocked", false):
		txt += "\n\n[CONTRE-MESURE] Un Correcteur immobile sans ombre occupe la table d'angle pour empêcher toute écoute discrète (débloquez V11 ou utilisez les Lunettes O13)."
	return txt


func _get_district_name() -> String:
	if DialogueManager and GameState:
		return str(DialogueManager.get_district(GameState.current_district).get("name", "Valcorne"))
	return "Valcorne"


func _open_bench_menu() -> void:
	var choices: Array = [
		{ "label": "Attendre 15 minutes", "action": func(): TimeManager.wait_minutes(15) },
		{ "label": "Attendre 30 minutes", "action": func(): TimeManager.wait_minutes(30) },
		{ "label": "Attendre 1 heure", "action": func(): TimeManager.wait_minutes(60) },
		{ "label": "Attendre 2 heures", "action": func(): TimeManager.wait_minutes(120) },
		{ "label": "Avancer au créneau 15h00 (Arrière-salle du Café)", "action": func():
			if TimeManager.current_minutes < 900:
				TimeManager.advance_time(900 - TimeManager.current_minutes, "Montre à Décalage")
			else:
				GameState.notify("Il est déjà passé 15h00 dans cette boucle.", Color(0.95, 0.7, 0.5))
		},
		{ "label": "Avancer à 23h45 (Sirènes & Antennes)", "action": func():
			if TimeManager.current_minutes < 1425:
				TimeManager.advance_time(1425 - TimeManager.current_minutes, "Montre à Décalage")
		},
		{ "label": "Forcer Minuit (00h00 — Passer à la Boucle suivante)", "action": func():
			TimeManager.advance_time(1440 - TimeManager.current_minutes, "Reset volontaire")
		},
		{ "label": "Se relever (0 min)", "action": func(): pass }
	]
	DialogueManager.start_dialogue({
		"speaker": "Montre à Décalage (O02)",
		"role": "Horloge de Valcorne — " + TimeManager.get_time_string(),
		"accent": Color(0.95, 0.85, 0.55),
		"voice_pitch": 1.0,
		"residual_level": -1,
		"text": "Vous consultez votre Montre à Décalage. Le temps n'avance que lorsque vous agissez ou choisissez de le laisser filer.",
		"choices": choices
	})
