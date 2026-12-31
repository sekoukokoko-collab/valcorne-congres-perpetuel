extends Node
## AudioManager — Musiques dynamiques (matin / soir / duel / salle des horloges),
## bruitages WAV (sirènes, minuit, pas, métro, UI, énigmes, duel),
## désaccord subtil dès la Boucle 3 et tic-tac d'horloge qui s'accélère après 22h00.

const MUSIC_TRACKS := {
	"morning": "res://assets/audio/music/valcorne_morning.wav",
	"evening": "res://assets/audio/music/valcorne_evening.wav",
	"duel": "res://assets/audio/music/valcorne_duel.wav",
	"horloges": "res://assets/audio/music/valcorne_horloges.wav"
}

const SFX_FILES := {
	"siren": "res://assets/audio/sfx/siren.wav",
	"midnight_slam": "res://assets/audio/sfx/midnight_slam.wav",
	"footstep": "res://assets/audio/sfx/footstep.wav",
	"metro": "res://assets/audio/sfx/metro.wav",
	"ui_click": "res://assets/audio/sfx/ui_click.wav",
	"puzzle_ok": "res://assets/audio/sfx/puzzle_ok.wav",
	"puzzle_err": "res://assets/audio/sfx/puzzle_err.wav",
	"duel_hit": "res://assets/audio/sfx/duel_hit.wav",
	"duel_win": "res://assets/audio/sfx/duel_win.wav"
}

var music_player: AudioStreamPlayer
var sfx_pool: Array[AudioStreamPlayer] = []
var tick_player: AudioStreamPlayer

var sfx_cache: Dictionary = {}
var music_cache: Dictionary = {}
var current_track_id: String = ""
var forced_track_id: String = ""

var tick_timer: float = 0.0
var muted: bool = false
var master_volume: float = 0.85
var music_volume: float = 0.70
var sfx_volume: float = 0.85


func _ready() -> void:
	music_player = AudioStreamPlayer.new()
	music_player.finished.connect(_on_music_finished)
	add_child(music_player)

	for i in range(6):
		var p := AudioStreamPlayer.new()
		add_child(p)
		sfx_pool.append(p)

	tick_player = AudioStreamPlayer.new()
	var tgen := AudioStreamGenerator.new()
	tgen.mix_rate = 22050.0
	tgen.buffer_length = 0.08
	tick_player.stream = tgen
	add_child(tick_player)

	_preload_audio()
	_apply_volumes()
	if TimeManager:
		TimeManager.time_changed.connect(func(_m, _s): refresh_context_music())
	if GameState:
		GameState.state_changed.connect(refresh_context_music)
	call_deferred("refresh_context_music")


func _preload_audio() -> void:
	for id in MUSIC_TRACKS.keys():
		var path: String = MUSIC_TRACKS[id]
		if ResourceLoader.exists(path):
			var stream := load(path)
			if stream:
				music_cache[id] = stream
	for id in SFX_FILES.keys():
		var path: String = SFX_FILES[id]
		if ResourceLoader.exists(path):
			var stream := load(path)
			if stream:
				sfx_cache[id] = stream


func _on_music_finished() -> void:
	if not muted and music_player and music_player.stream:
		music_player.play()


func set_forced_music(track_id: String) -> void:
	forced_track_id = track_id
	refresh_context_music()


func clear_forced_music() -> void:
	forced_track_id = ""
	refresh_context_music()


func refresh_context_music() -> void:
	var desired := "morning"
	if forced_track_id != "":
		desired = forced_track_id
	elif GameState and GameState.current_district == "salle_des_horloges":
		desired = "horloges"
	elif TimeManager and TimeManager.current_minutes >= 1020:
		desired = "evening"

	# Désaccord subtil d'un quart de ton dès la Boucle 3 (GDD 8.3)
	var loop_num := GameState.loop_number if GameState else 1
	music_player.pitch_scale = 0.978 if (loop_num >= 3 and desired != "duel") else 1.0

	if desired != current_track_id and music_cache.has(desired):
		current_track_id = desired
		music_player.stream = music_cache[desired]
		if not muted:
			music_player.play()


func play_sfx(sfx_id: String, pitch_jitter: float = 0.0) -> void:
	if muted or not sfx_cache.has(sfx_id):
		return
	for p in sfx_pool:
		if not p.playing:
			p.stream = sfx_cache[sfx_id]
			p.pitch_scale = 1.0 + (randf_range(-pitch_jitter, pitch_jitter) if pitch_jitter > 0.0 else 0.0)
			p.volume_db = _linear_to_db(master_volume * sfx_volume)
			p.play()
			return


func _process(delta: float) -> void:
	if muted:
		return
	_update_clock_tick(delta)


func _update_clock_tick(delta: float) -> void:
	var mins := TimeManager.current_minutes if TimeManager else 480
	var interval := 1.6
	if mins >= 1320:
		interval = 0.45
	elif mins >= 1140:
		interval = 0.90
	tick_timer += delta
	if tick_timer >= interval:
		tick_timer = 0.0
		play_clock_tick(mins >= 1320)


func play_clock_tick(urgent: bool = false) -> void:
	if muted or not tick_player:
		return
	if not tick_player.playing:
		tick_player.play()
	var pb := tick_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if not pb:
		return
	var frames := mini(pb.get_frames_available(), 320)
	var freq := 1350.0 if urgent else 920.0
	for i in range(frames):
		var t := float(i) / 22050.0
		var env := pow(1.0 - float(i) / float(maxi(1, frames)), 4.0)
		var s := sin(TAU * freq * t) * 0.24 * env
		pb.push_frame(Vector2(s, s))


func set_volumes(master: float, music: float, sfx: float) -> void:
	master_volume = clampf(master, 0.0, 1.0)
	music_volume = clampf(music, 0.0, 1.0)
	sfx_volume = clampf(sfx, 0.0, 1.0)
	_apply_volumes()


func _apply_volumes() -> void:
	if music_player:
		music_player.volume_db = _linear_to_db(master_volume * music_volume * 0.65)
	if tick_player:
		tick_player.volume_db = _linear_to_db(master_volume * sfx_volume * 0.25)


func _linear_to_db(v: float) -> float:
	if v <= 0.001:
		return -80.0
	return linear_to_db(v)


func toggle_mute() -> void:
	muted = not muted
	if music_player:
		music_player.stream_paused = muted
	if tick_player:
		tick_player.stream_paused = muted
