extends Node
## TimeManager — Horloge souple par actions (08h00 = 480 min → 00h00 = 1440 min)
## Gère aussi la teinte d'ambiance horaire et le reset automatique à minuit.

signal time_changed(new_minutes: int, time_str: String)
signal milestone_reached(milestone_id: String, headline: String)
signal midnight_reached

const START_MINUTES: int = 480   # 08h00
const END_MINUTES: int = 1440    # 00h00 (Minuit)

var current_minutes: int = START_MINUTES
var triggered_milestones: Dictionary = {}

# Événements maîtres de Valcorne (GDD v1.0 — section 4.2)
const MILESTONES := [
	{ "time": 555,  "id": "radar_delivery_0915", "text": "09h15 — Livraison du dossier radar brut à l'État-Major ; Léo Marchand prend son service." },
	{ "time": 630,  "id": "press_conf_1030",     "text": "10h30 — Conférence préparatoire à la Tour de Presse : Claire Moreau valide la Une alarmiste." },
	{ "time": 675,  "id": "delcour_cafe_1115",   "text": "11h15 — Armand Delcour quitte le Palais pour un rendez-vous discret au Café du Coin." },
	{ "time": 720,  "id": "special_edition_1200","text": "12h00 — Parution de l'édition spéciale. La foule commence à s'amasser devant le Palais." },
	{ "time": 810,  "id": "conscript_train_1330","text": "13h30 — Départ du premier train de mobilisation des conscrits (Gare Centrale)." },
	{ "time": 900,  "id": "secret_laugh_1500",   "text": "15h00 — Huis clos / arrière-salle : le Général Vane et Delcour rient ensemble en privé." },
	{ "time": 1050, "id": "tv_speech_1730",      "text": "17h30 — Allocution télévisée : Vane promet la « fermeté absolue » devant les caméras." },
	{ "time": 1185, "id": "archives_close_1945", "text": "19h45 — Fermeture des Archives. Premières anomalies de lumière dans le métro." },
	{ "time": 1350, "id": "war_vote_2230",       "text": "22h30 — VOTE SOLENNEL : le Parlement adopte la « guerre préventive » à 89 %." },
	{ "time": 1425, "id": "sirens_2345",         "text": "23h45 — SIRÈNES SUR VALCORNE. Premières frappes sur la ceinture industrielle et la Gare." }
]


func reset_to_morning() -> void:
	current_minutes = START_MINUTES
	triggered_milestones.clear()
	time_changed.emit(current_minutes, get_time_string())


func advance_time(minutes: int, reason: String = "") -> void:
	if minutes <= 0:
		return
	var prev := current_minutes
	current_minutes = mini(END_MINUTES, current_minutes + minutes)
	time_changed.emit(current_minutes, get_time_string())

	for m in MILESTONES:
		var t: int = m["time"]
		var mid: String = m["id"]
		if prev < t and current_minutes >= t and not triggered_milestones.has(mid):
			triggered_milestones[mid] = true
			milestone_reached.emit(mid, m["text"])
			if GameState:
				GameState.notify(m["text"], Color(0.95, 0.72, 0.55))

	if current_minutes >= END_MINUTES:
		midnight_reached.emit()
	elif GameState:
		GameState.save_game()


func wait_minutes(minutes: int) -> void:
	advance_time(minutes, "Attente")


func get_time_string(mins: int = -1) -> String:
	var m := current_minutes if mins < 0 else mins
	var hours := (m / 60) % 24
	var rem := m % 60
	return "%02dh%02d" % [hours, rem]


func get_period_label() -> String:
	if current_minutes < 660:
		return "Aube froide"
	elif current_minutes < 960:
		return "Soleil dur"
	elif current_minutes < 1170:
		return "Crépuscule"
	elif current_minutes < 1350:
		return "Soirée tendue"
	else:
		return "ALERTE SIRÈNES"


func get_ambient_tint() -> Color:
	# GDD 2.2 : Aube froide (08h00) -> Soleil dur (13h00) -> Crépuscule orange (18h30) -> Sirènes rouges (23h30)
	if current_minutes < 660:
		var t := float(current_minutes - 480) / 180.0
		return Color(0.84, 0.90, 1.0, 1.0).lerp(Color(1.0, 0.99, 0.95, 1.0), t)
	elif current_minutes < 1050:
		var t := float(current_minutes - 660) / 390.0
		return Color(1.0, 0.99, 0.95, 1.0).lerp(Color(1.0, 0.80, 0.62, 1.0), t)
	elif current_minutes < 1350:
		var t := float(current_minutes - 1050) / 300.0
		return Color(1.0, 0.80, 0.62, 1.0).lerp(Color(0.65, 0.58, 0.78, 1.0), t)
	else:
		var t := float(current_minutes - 1350) / 90.0
		return Color(0.65, 0.58, 0.78, 1.0).lerp(Color(0.92, 0.35, 0.35, 1.0), t)


func is_within_window(window: Variant) -> bool:
	if window == null or not (window is Array) or window.size() < 2:
		return true
	return current_minutes >= int(window[0]) and current_minutes <= int(window[1])


func serialize_milestones() -> Array:
	return triggered_milestones.keys()


func deserialize_milestones(keys: Array) -> void:
	triggered_milestones.clear()
	for k in keys:
		triggered_milestones[str(k)] = true
