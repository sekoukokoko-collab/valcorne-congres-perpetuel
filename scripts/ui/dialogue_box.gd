extends PanelContainer
class_name DialogueBoxUI
## Boîte de dialogue expressive avec portrait PNJ 64x64, badge Mémoire Résiduelle,
## effet machine à écrire, blips vocaux procéduraux et choix verrouillés/actifs.

var portrait_panel: PanelContainer
var portrait_rect: TextureRect
var mood_label: Label
var speaker_label: Label
var role_label: Label
var memory_badge: Label
var body_label: RichTextLabel
var choices_box: VBoxContainer
var blip_player: AudioStreamPlayer

var current_text: String = ""
var visible_chars_f: float = 0.0
var is_typing: bool = false
var current_pitch: float = 1.0
var last_blip_char: int = -1
var current_pages: Array = []
var current_page_idx: int = 0
var current_choices: Array = []
var box_style: StyleBoxFlat
var box_shake_timer: float = 0.0
var base_offset_left: float = 36.0
var base_offset_right: float = -36.0


func _ready() -> void:
	visible = false
	_build_ui()
	_setup_blip_audio()
	if DialogueManager:
		DialogueManager.dialogue_started.connect(_on_dialogue_started)
		DialogueManager.dialogue_ended.connect(_on_dialogue_ended)


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	offset_left = 36
	offset_right = -36
	offset_top = -275
	offset_bottom = -18

	box_style = StyleBoxFlat.new()
	box_style.bg_color = Color(0.06, 0.07, 0.11, 0.96)
	box_style.border_color = Color(0.86, 0.78, 0.54, 0.95)
	box_style.set_border_width_all(3)
	box_style.set_corner_radius_all(6)
	box_style.set_content_margin_all(14)
	add_theme_stylebox_override("panel", box_style)

	var main_h := HBoxContainer.new()
	main_h.add_theme_constant_override("separation", 14)
	add_child(main_h)

	# Portrait PNJ (GDD 2.2 : Portraits 64x64 expressifs)
	var left_col := VBoxContainer.new()
	left_col.custom_minimum_size = Vector2(96, 0)
	left_col.add_theme_constant_override("separation", 4)
	main_h.add_child(left_col)

	portrait_panel = PanelContainer.new()
	portrait_panel.custom_minimum_size = Vector2(88, 88)
	var pstyle := StyleBoxFlat.new()
	pstyle.bg_color = Color(0.10, 0.12, 0.18)
	pstyle.border_color = Color(0.75, 0.70, 0.52)
	pstyle.set_border_width_all(2)
	pstyle.set_corner_radius_all(4)
	portrait_panel.add_theme_stylebox_override("panel", pstyle)
	left_col.add_child(portrait_panel)

	portrait_rect = TextureRect.new()
	portrait_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	portrait_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait_panel.add_child(portrait_rect)

	mood_label = Label.new()
	mood_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mood_label.add_theme_font_size_override("font_size", 11)
	mood_label.modulate = Color(0.85, 0.80, 0.65)
	left_col.add_child(mood_label)

	var vbox := VBoxContainer.new()
	vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vbox.add_theme_constant_override("separation", 6)
	main_h.add_child(vbox)

	var header := HBoxContainer.new()
	vbox.add_child(header)

	speaker_label = Label.new()
	speaker_label.add_theme_font_size_override("font_size", 19)
	header.add_child(speaker_label)

	role_label = Label.new()
	role_label.add_theme_font_size_override("font_size", 13)
	role_label.modulate = Color(0.72, 0.75, 0.82)
	role_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(role_label)

	memory_badge = Label.new()
	memory_badge.add_theme_font_size_override("font_size", 12)
	memory_badge.modulate = Color(0.95, 0.68, 0.35)
	header.add_child(memory_badge)

	body_label = RichTextLabel.new()
	body_label.custom_minimum_size = Vector2(0, 74)
	body_label.fit_content = false
	body_label.bbcode_enabled = true
	body_label.add_theme_font_size_override("normal_font_size", 15)
	vbox.add_child(body_label)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)

	choices_box = VBoxContainer.new()
	choices_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	choices_box.add_theme_constant_override("separation", 4)
	scroll.add_child(choices_box)


func _setup_blip_audio() -> void:
	blip_player = AudioStreamPlayer.new()
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = 22050.0
	gen.buffer_length = 0.08
	blip_player.stream = gen
	blip_player.volume_db = -16.0
	add_child(blip_player)


func _play_blip() -> void:
	if not blip_player or (AudioManager and AudioManager.muted):
		return
	if not blip_player.playing:
		blip_player.play()
	var playback := blip_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if not playback:
		return
	var frames := mini(playback.get_frames_available(), 520)
	var freq := 340.0 * current_pitch
	for i in range(frames):
		var t := float(i) / 22050.0
		var env := 1.0 - (float(i) / float(maxi(1, frames)))
		var sample := signf(sin(TAU * freq * t)) * 0.25 * env
		playback.push_frame(Vector2(sample, sample))


func _on_dialogue_started(payload: Dictionary) -> void:
	visible = true
	current_choices = payload.get("choices", [])
	current_pages = payload.get("pages", [])
	current_page_idx = 0
	if bool(payload.get("shake", false)):
		box_shake_timer = 0.35
	if current_pages.size() > 0:
		_show_page(current_pages[0], int(payload.get("residual_level", -1)), str(payload.get("mood_override", "")))
	else:
		_show_page(payload, int(payload.get("residual_level", -1)), str(payload.get("mood_override", "")))


func _show_page(page: Dictionary, residual_level: int, mood_override: String = "") -> void:
	speaker_label.text = str(page.get("speaker", "..."))
	var accent_raw = page.get("accent", Color.WHITE)
	var accent: Color = Color(accent_raw) if typeof(accent_raw) == TYPE_STRING else accent_raw
	speaker_label.modulate = accent
	if box_style:
		box_style.border_color = Color(0.95, 0.38, 0.38, 0.98) if mood_override != "" else accent.lerp(Color(0.86, 0.78, 0.54), 0.45)
	role_label.text = "  —  " + str(page.get("role", ""))
	current_pitch = float(page.get("voice_pitch", 1.0))

	var spath: String = str(page.get("sprite_path", ""))
	if spath != "" and ResourceLoader.exists(spath):
		portrait_panel.visible = true
		var base_tex: Texture2D = load(spath)
		if page.get("is_single_sprite", false):
			portrait_rect.texture = base_tex
		else:
			var atlas := AtlasTexture.new()
			atlas.atlas = base_tex
			atlas.region = Rect2(0, 0, 64, 64)
			portrait_rect.texture = atlas
	else:
		portrait_panel.visible = false

	if mood_override != "":
		memory_badge.text = "⚖ %s" % mood_override
		memory_badge.modulate = Color(1.0, 0.45, 0.45)
		memory_badge.visible = true
		mood_label.text = mood_override
		mood_label.modulate = Color(1.0, 0.50, 0.50)
		mood_label.visible = portrait_panel.visible
	elif residual_level >= 0 and GameState:
		var mlabel := GameState.get_residual_label(residual_level)
		memory_badge.text = "Mémoire : %d/5 (%s)" % [residual_level, mlabel]
		memory_badge.modulate = Color(0.95, 0.68, 0.35)
		memory_badge.visible = true
		mood_label.text = mlabel
		mood_label.modulate = Color(0.85, 0.80, 0.65)
		mood_label.visible = portrait_panel.visible
	else:
		memory_badge.visible = false
		mood_label.visible = false

	current_text = str(page.get("text", ""))
	body_label.text = current_text
	body_label.visible_characters = 0
	visible_chars_f = 0.0
	last_blip_char = -1
	is_typing = true

	for c in choices_box.get_children():
		c.queue_free()

	if current_pages.size() > 1 and current_page_idx < current_pages.size() - 1:
		var next_btn := Button.new()
		next_btn.text = "▸ Suite (%d/%d)" % [current_page_idx + 1, current_pages.size()]
		next_btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		next_btn.pressed.connect(func():
			if AudioManager and AudioManager.has_method("play_sfx"):
				AudioManager.play_sfx("ui_click")
			current_page_idx += 1
			_show_page(current_pages[current_page_idx], residual_level, mood_override)
		)
		choices_box.add_child(next_btn)
	else:
		for choice in current_choices:
			var btn := Button.new()
			btn.text = "▸ " + str(choice.get("label", "Continuer"))
			btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
			btn.add_theme_font_size_override("font_size", 13)
			btn.disabled = bool(choice.get("disabled", false))
			var cb: Callable = choice.get("action", func(): pass)
			btn.pressed.connect(func():
				if AudioManager and AudioManager.has_method("play_sfx"):
					AudioManager.play_sfx("ui_click")
				visible = false
				DialogueManager.end_dialogue()
				if cb.is_valid():
					cb.call()
			)
			choices_box.add_child(btn)


func _on_dialogue_ended() -> void:
	visible = false
	is_typing = false


func _process(delta: float) -> void:
	if visible and box_shake_timer > 0.0:
		box_shake_timer -= delta
		var dx := randf_range(-6.0, 6.0)
		offset_left = base_offset_left + dx
		offset_right = base_offset_right + dx
		if box_shake_timer <= 0.0:
			offset_left = base_offset_left
			offset_right = base_offset_right
	if not visible or not is_typing:
		return
	visible_chars_f += delta * 58.0
	var count := int(visible_chars_f)
	body_label.visible_characters = count
	if count > last_blip_char and count % 3 == 0 and count < current_text.length():
		last_blip_char = count
		_play_blip()
	if count >= current_text.length():
		body_label.visible_characters = -1
		is_typing = false


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_cancel"):
		visible = false
		DialogueManager.end_dialogue()
		get_viewport().set_input_as_handled()
	elif is_typing and (event.is_action_pressed("ui_accept") or event is InputEventMouseButton and event.pressed):
		body_label.visible_characters = -1
		is_typing = false
		get_viewport().set_input_as_handled()
