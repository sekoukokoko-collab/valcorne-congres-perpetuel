extends CharacterBody2D
class_name PlayerArchiviste
## Contrôleur de l'Archiviste (Joueur) — Vue RPG 3/4, 4 directions, interaction contextuelle

@export var move_speed: float = 185.0

var tex_down: Texture2D = preload("res://assets/sprites/characters/archiviste_down.png")
var tex_up: Texture2D = preload("res://assets/sprites/characters/archiviste_up.png")
var tex_left: Texture2D = preload("res://assets/sprites/characters/archiviste_left.png")
var tex_right: Texture2D = preload("res://assets/sprites/characters/archiviste_right.png")

@onready var sprite: Sprite2D = $Sprite2D
@onready var interact_area: Area2D = $InteractArea
@onready var prompt_label: Label = $PromptLabel
@onready var camera: Camera2D = get_node_or_null("Camera2D")

var facing: String = "down"
var walk_bob_time: float = 0.0
var footstep_timer: float = 0.0
var movement_locked: bool = false
var current_target: Node = null
var shake_intensity: float = 0.0
var shake_timer: float = 0.0


func _ready() -> void:
	if sprite:
		sprite.texture = tex_down
	if prompt_label:
		prompt_label.visible = false
	if camera:
		camera.limit_left = -760
		camera.limit_right = 760
		camera.limit_top = -460
		camera.limit_bottom = 460
	if GameState and GameState.has_signal("screen_shake_requested"):
		GameState.screen_shake_requested.connect(_on_screen_shake)


func _on_screen_shake(intensity: float, duration: float) -> void:
	shake_intensity = maxf(shake_intensity, intensity)
	shake_timer = maxf(shake_timer, duration)


func _process(delta: float) -> void:
	if camera and shake_timer > 0.0:
		shake_timer -= delta
		camera.offset = Vector2(randf_range(-shake_intensity, shake_intensity), randf_range(-shake_intensity, shake_intensity))
		if shake_timer <= 0.0:
			camera.offset = Vector2.ZERO
			shake_intensity = 0.0


func _physics_process(delta: float) -> void:
	var main := get_tree().current_scene
	var modal_blocking: bool = main != null and main.has_method("is_modal_open") and main.is_modal_open()
	if movement_locked or modal_blocking or (DialogueManager and DialogueManager.is_dialogue_active):
		velocity = Vector2.ZERO
		if prompt_label:
			prompt_label.visible = false
		return

	var input_vec := Vector2(
		Input.get_axis("ui_left", "ui_right"),
		Input.get_axis("ui_up", "ui_down")
	)
	# Support clavier WASD / ZQSD en plus des flèches
	if input_vec == Vector2.ZERO:
		if Input.is_key_pressed(KEY_D):
			input_vec.x += 1
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_Q):
			input_vec.x -= 1
		if Input.is_key_pressed(KEY_S):
			input_vec.y += 1
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_Z):
			input_vec.y -= 1

	if input_vec.length() > 0.01:
		input_vec = input_vec.normalized()
		velocity = input_vec * move_speed
		_update_facing(input_vec)
		walk_bob_time += delta * 12.0
		footstep_timer += delta
		if footstep_timer >= 0.34:
			footstep_timer = 0.0
			if AudioManager and AudioManager.has_method("play_sfx"):
				AudioManager.play_sfx("footstep", 0.12)
		if sprite:
			sprite.position.y = -abs(sin(walk_bob_time)) * 3.0
	else:
		velocity = Vector2.ZERO
		walk_bob_time = 0.0
		if sprite:
			sprite.position.y = 0.0

	move_and_slide()
	# Limites propres de la zone jouable de chaque quartier
	position.x = clampf(position.x, -600.0, 600.0)
	position.y = clampf(position.y, -320.0, 320.0)
	_update_interact_target()


func _unhandled_input(event: InputEvent) -> void:
	if movement_locked or (DialogueManager and DialogueManager.is_dialogue_active):
		return
	if event.is_action_pressed("ui_accept") or (event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_E):
		if current_target and current_target.has_method("interact"):
			current_target.interact(self)
			get_viewport().set_input_as_handled()


func _update_facing(dir: Vector2) -> void:
	if abs(dir.x) > abs(dir.y):
		facing = "right" if dir.x > 0 else "left"
	else:
		facing = "down" if dir.y > 0 else "up"

	if not sprite:
		return
	match facing:
		"down": sprite.texture = tex_down
		"up": sprite.texture = tex_up
		"left": sprite.texture = tex_left
		"right": sprite.texture = tex_right


func _update_interact_target() -> void:
	if not interact_area:
		return
	var best: Node = null
	var best_dist: float = INF
	for area in interact_area.get_overlapping_areas():
		var owner_node := area.get_parent()
		if owner_node and owner_node.visible and owner_node.has_method("interact"):
			var d := global_position.distance_to(owner_node.global_position)
			if d < best_dist:
				best_dist = d
				best = owner_node
	for body in interact_area.get_overlapping_bodies():
		if body != self and body.visible and body.has_method("interact"):
			var d := global_position.distance_to(body.global_position)
			if d < best_dist:
				best_dist = d
				best = body

	current_target = best
	if prompt_label:
		if current_target:
			var label_text := "[E] Interagir"
			if current_target.has_method("get_prompt_text"):
				label_text = "[E] " + str(current_target.get_prompt_text())
			prompt_label.text = label_text
			prompt_label.visible = true
		else:
			prompt_label.visible = false
