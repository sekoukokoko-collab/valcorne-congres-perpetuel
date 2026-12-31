extends Node
## StoryManager — Gère la narration scénarisée de Valcorne (Prologue, transitions de boucles,
## événements majeurs 22h30 / 23h45, Révélation Cycle 0, Réveil d'Henri & Léo, Plaidoyer du Veilleur)
## et charge les mini-jeux d'énigmes réels (data/puzzle_challenges.json).

signal puzzle_modal_requested(puzzle_id: String, challenge_config: Dictionary)

const STORY_PATH := "res://data/story_scenes.json"
const CHALLENGES_PATH := "res://data/puzzle_challenges.json"

var story_db: Dictionary = {}
var challenges_db: Dictionary = {}
var played_story_scenes: Dictionary = {}


func _ready() -> void:
	_load_json(STORY_PATH, "scenes", story_db)
	_load_json(CHALLENGES_PATH, "challenges", challenges_db)
	if TimeManager:
		TimeManager.milestone_reached.connect(_on_milestone_reached)
	if PuzzleGraph:
		PuzzleGraph.puzzle_solved.connect(_on_puzzle_solved)
		PuzzleGraph.verrou_unlocked.connect(_on_verrou_unlocked)


func _load_json(path: String, root_key: String, target: Dictionary) -> void:
	if not FileAccess.file_exists(path):
		push_warning("StoryManager: %s introuvable" % path)
		return
	var f := FileAccess.open(path, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) == TYPE_DICTIONARY and parsed.has(root_key):
		for k in parsed[root_key].keys():
			target[k] = parsed[root_key][k]


func has_challenge(puzzle_id: String) -> bool:
	return challenges_db.has(puzzle_id)


func launch_challenge(puzzle_id: String) -> bool:
	if not challenges_db.has(puzzle_id):
		return false
	puzzle_modal_requested.emit(puzzle_id, challenges_db[puzzle_id])
	return true


func _interpolate_text(raw: String) -> String:
	var loop_num := GameState.loop_number if GameState else 1
	var sacrifices := (GameState.moral_ledger.get("npcs_sacrificed", []) as Array).size() if GameState else 0
	var civilians := int(GameState.moral_ledger.get("civilians_protected", 0)) if GameState else 0
	var levers := int(GameState.moral_ledger.get("diplomatic_levers_defused", 0)) if GameState else 0
	return raw \
		.replace("{loop}", str(loop_num)) \
		.replace("{sacrifices}", str(sacrifices)) \
		.replace("{civilians}", str(civilians)) \
		.replace("{levers}", str(levers))


func play_story_scene(scene_id: String, once_only: bool = true, on_finished: Callable = Callable()) -> void:
	if not story_db.has(scene_id):
		if on_finished.is_valid():
			on_finished.call()
		return
	if once_only and played_story_scenes.has(scene_id):
		if on_finished.is_valid():
			on_finished.call()
		return
	played_story_scenes[scene_id] = true
	if GameState:
		GameState.save_game()

	var scene: Dictionary = story_db[scene_id]
	var raw_pages: Array = scene.get("pages", [])
	if raw_pages.is_empty():
		return

	var pages: Array = []
	for p in raw_pages:
		var copy: Dictionary = p.duplicate(true)
		copy["role"] = _interpolate_text(str(copy.get("role", "")))
		copy["text"] = _interpolate_text(str(copy.get("text", "")))
		pages.append(copy)

	var do_shake := bool(scene.get("shake", false))
	if do_shake and GameState:
		GameState.request_shake(9.0, 0.4)

	DialogueManager.start_dialogue({
		"speaker": pages[0].get("speaker", scene.get("title", "Valcorne")),
		"role": pages[0].get("role", ""),
		"sprite_path": pages[0].get("sprite_path", ""),
		"is_single_sprite": pages[0].get("is_single_sprite", false),
		"accent": Color(pages[0].get("accent", "#f4d35e")),
		"voice_pitch": float(pages[0].get("voice_pitch", 1.0)),
		"residual_level": -1,
		"shake": do_shake,
		"pages": pages,
		"text": pages[0].get("text", ""),
		"choices": [
			{
				"label": "Continuer",
				"action": func():
					if on_finished.is_valid():
						on_finished.call()
			}
		]
	})


func play_loop_intro(loop_num: int) -> void:
	if loop_num == 1:
		play_story_scene("intro_loop_1", true)
	elif loop_num == 2:
		play_story_scene("intro_loop_2", true)
	elif loop_num == 3:
		play_story_scene("intro_loop_3", true)
	elif loop_num == 4:
		play_story_scene("intro_loop_4", true)


func _on_milestone_reached(milestone_id: String, _headline: String) -> void:
	if milestone_id == "war_vote_2230":
		if GameState:
			GameState.request_shake(7.0, 0.45)
		play_story_scene("milestone_war_vote_2230", false)
	elif milestone_id == "sirens_2345":
		if AudioManager and AudioManager.has_method("play_sfx"):
			AudioManager.play_sfx("siren")
		if GameState:
			GameState.request_shake(14.0, 0.85)
		play_story_scene("milestone_sirens_2345", false)


func _on_puzzle_solved(puzzle_id: String, _data: Dictionary) -> void:
	if puzzle_id == "H14":
		if GameState:
			GameState.request_shake(10.0, 0.5)
		call_deferred("play_story_scene", "revelation_cycle_0", true)
	elif puzzle_id == "H09":
		call_deferred("play_story_scene", "awakening_henri_leo", true)
	elif puzzle_id == "H02":
		if GameState:
			GameState.request_shake(8.0, 0.4)
		call_deferred("play_story_scene", "first_sacrifice_echo", true)


func _on_verrou_unlocked(_verrou_id: String, _path_label: String) -> void:
	if PuzzleGraph and PuzzleGraph.are_all_verrous_unlocked():
		if GameState:
			GameState.request_shake(9.0, 0.5)
		call_deferred("play_story_scene", "all_verrous_open", true)


func serialize() -> Array:
	return played_story_scenes.keys()


func deserialize(keys: Array) -> void:
	played_story_scenes.clear()
	for k in keys:
		played_story_scenes[str(k)] = true
