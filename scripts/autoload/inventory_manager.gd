extends Node
## InventoryManager — Gestion des 15 objets de Valcorne (O01–O15)
## 3 Outils Permanents, 9 Objets de Cycle (reset à 00h00), 3 Reliques d'Anomalie (persistent).

signal inventory_changed
signal item_acquired(item_id: String, item_data: Dictionary)

const ITEMS_DATA_PATH := "res://data/items.json"

var items_db: Dictionary = {}        # id -> Dictionary
var owned_items: Dictionary = {}     # id -> true

# Dictaphone à Bande (O03) : survit au reset mais 2 écoutes max par enregistrement
var dictaphone_recording: Dictionary = {
	"id": "",
	"speaker": "",
	"text": "",
	"uses_left": 0
}


func _ready() -> void:
	_load_items_db()
	_grant_starting_items()


func _load_items_db() -> void:
	if not FileAccess.file_exists(ITEMS_DATA_PATH):
		push_error("InventoryManager: %s introuvable" % ITEMS_DATA_PATH)
		return
	var f := FileAccess.open(ITEMS_DATA_PATH, FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) == TYPE_DICTIONARY and parsed.has("items"):
		for item in parsed["items"]:
			items_db[item["id"]] = item


func _grant_starting_items() -> void:
	for item_id in items_db.keys():
		if items_db[item_id].get("starts_owned", false):
			owned_items[item_id] = true


func add_item(item_id: String, silent: bool = false) -> bool:
	if not items_db.has(item_id):
		push_warning("InventoryManager: objet inconnu %s" % item_id)
		return false
	if owned_items.has(item_id):
		return false
	owned_items[item_id] = true
	var data: Dictionary = items_db[item_id]
	item_acquired.emit(item_id, data)
	inventory_changed.emit()
	if not silent and GameState:
		var tag := ""
		if data.get("category") == "relique":
			tag = " [RELIQUE D'ANOMALIE]"
		elif data.get("category") == "permanent":
			tag = " [OUTIL PERMANENT]"
		GameState.notify("Objet obtenu : %s%s" % [data["name"], tag], Color(0.55, 0.95, 0.65))
		GameState.save_game()
	return true


func has_item(item_id: String) -> bool:
	return owned_items.has(item_id)


func remove_item(item_id: String) -> void:
	if owned_items.erase(item_id):
		inventory_changed.emit()


func get_item(item_id: String) -> Dictionary:
	return items_db.get(item_id, {})


func get_all_items_ordered() -> Array:
	var result: Array = []
	var keys := items_db.keys()
	keys.sort()
	for k in keys:
		result.append(items_db[k])
	return result


func count_relics() -> int:
	var c := 0
	for k in owned_items.keys():
		if items_db.has(k) and items_db[k].get("category") == "relique":
			c += 1
	return c


func record_audio(rec_id: String, speaker: String, text: String) -> bool:
	if not has_item("O03"):
		return false
	dictaphone_recording = {
		"id": rec_id,
		"speaker": speaker,
		"text": text,
		"uses_left": 2
	}
	if GameState:
		GameState.notify("Dictaphone : enregistrement sauvegardé (2 écoutes avant brouillage).", Color(0.75, 0.85, 1.0))
		GameState.save_game()
	inventory_changed.emit()
	return true


func play_audio() -> Dictionary:
	if dictaphone_recording["id"] == "" or int(dictaphone_recording["uses_left"]) <= 0:
		return {}
	var copy := dictaphone_recording.duplicate()
	dictaphone_recording["uses_left"] = int(dictaphone_recording["uses_left"]) - 1
	if int(dictaphone_recording["uses_left"]) <= 0:
		dictaphone_recording["id"] = ""
		if GameState:
			GameState.notify("La bande du Dictaphone s'est brouillée après 2 écoutes.", Color(0.95, 0.6, 0.55))
	inventory_changed.emit()
	return copy


func reset_cycle_items() -> void:
	for item_id in owned_items.keys().duplicate():
		var data: Dictionary = items_db.get(item_id, {})
		if data.get("category", "cycle") == "cycle":
			owned_items.erase(item_id)
	_grant_starting_items()
	inventory_changed.emit()


func reset_all() -> void:
	owned_items.clear()
	dictaphone_recording = {"id": "", "speaker": "", "text": "", "uses_left": 0}
	_grant_starting_items()
	inventory_changed.emit()


func serialize() -> Dictionary:
	return {
		"owned": owned_items.keys(),
		"dictaphone": dictaphone_recording
	}


func deserialize(data: Dictionary) -> void:
	owned_items.clear()
	_grant_starting_items()
	for item_id in data.get("owned", []):
		if items_db.has(item_id):
			owned_items[item_id] = true
	if data.has("dictaphone") and typeof(data["dictaphone"]) == TYPE_DICTIONARY:
		dictaphone_recording = data["dictaphone"]
	inventory_changed.emit()
