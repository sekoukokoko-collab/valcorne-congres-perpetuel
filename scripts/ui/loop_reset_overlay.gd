extends Control
class_name LoopResetOverlay
## Gère deux écrans cinématiques majeurs :
## 1. Le Flash Blanc + Reset de Minuit (00h00 -> 08h00, Boucle N+1)
## 2. L'Écran du Double Bilan (4 Fins distinctes : Fin A, Fin B, Vraie Fin C, Route Froide D)

signal reset_sequence_completed

var bg_rect: ColorRect
var center_box: VBoxContainer
var badge_lbl: Label
var title_lbl: Label
var body_lbl: RichTextLabel
var quote_lbl: Label
var continue_btn: Button

var is_bilan_mode: bool = false
var fluctuating_mode: bool = false
var active_bilan: Dictionary = {}
var flicker_timer: float = 0.0


func _ready() -> void:
	visible = false
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)

	bg_rect = ColorRect.new()
	bg_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg_rect.color = Color(0.02, 0.02, 0.04, 1.0)
	add_child(bg_rect)

	center_box = VBoxContainer.new()
	center_box.set_anchors_preset(Control.PRESET_CENTER)
	center_box.offset_left = -410
	center_box.offset_right = 410
	center_box.offset_top = -260
	center_box.offset_bottom = 260
	center_box.add_theme_constant_override("separation", 14)
	add_child(center_box)

	badge_lbl = Label.new()
	badge_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	badge_lbl.add_theme_font_size_override("font_size", 13)
	badge_lbl.modulate = Color(0.75, 0.82, 0.95)
	center_box.add_child(badge_lbl)

	title_lbl = Label.new()
	title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_lbl.add_theme_font_size_override("font_size", 27)
	title_lbl.modulate = Color(0.96, 0.85, 0.50)
	center_box.add_child(title_lbl)

	body_lbl = RichTextLabel.new()
	body_lbl.bbcode_enabled = true
	body_lbl.custom_minimum_size = Vector2(0, 265)
	body_lbl.add_theme_font_size_override("normal_font_size", 15)
	center_box.add_child(body_lbl)

	quote_lbl = Label.new()
	quote_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	quote_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	quote_lbl.add_theme_font_size_override("font_size", 17)
	quote_lbl.modulate = Color(0.85, 0.92, 1.0)
	center_box.add_child(quote_lbl)

	continue_btn = Button.new()
	continue_btn.custom_minimum_size = Vector2(290, 44)
	continue_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	continue_btn.pressed.connect(_on_continue)
	center_box.add_child(continue_btn)


func play_midnight_reset(new_loop: int) -> void:
	is_bilan_mode = false
	fluctuating_mode = false
	visible = true
	bg_rect.color = Color(1.0, 1.0, 1.0, 1.0)
	center_box.modulate.a = 0.0

	badge_lbl.text = "PROTOCOLE-00-VALCORNE — REMBOBINAGE"
	title_lbl.text = "00h00 — RÉINITIALISATION DU CYCLE (BOUCLE %d)" % new_loop
	title_lbl.modulate = Color(0.96, 0.85, 0.50)
	body_lbl.text = """[center]Les sirènes s'éteignent brutalement sur Valcorne. Un claquement d'horloge mécanique déchire la nuit.

[color=#ffd166]• Votre Carnet de Persistance (O01), vos Citations et le Graphe des 84 Énigmes sont conservés.[/color]
[color=#8ecae6]• Les Objets de Cycle ont été réinitialisés à 08h00.[/color]
[color=#c285ff]• Les Reliques d'Anomalie, vos choix moraux et la Mémoire Résiduelle des habitants persistent...[/color]

Un micro-détail vient de glisser sur les affiches de la capitale.[/center]"""
	quote_lbl.text = "Valcorne, 14 octobre — 08h00. Esplanade Centrale."
	continue_btn.text = "Ouvrir les yeux (Boucle %d)" % new_loop

	var tw := create_tween()
	tw.tween_property(bg_rect, "color", Color(0.03, 0.03, 0.06, 0.98), 1.1)
	tw.tween_property(center_box, "modulate:a", 1.0, 0.6)


func show_double_bilan(choice_break: bool) -> void:
	is_bilan_mode = true
	visible = true
	bg_rect.color = Color(0.02, 0.02, 0.04, 0.99)
	center_box.modulate.a = 0.0

	active_bilan = GameState.compute_double_bilan(choice_break)
	fluctuating_mode = bool(active_bilan.get("fluctuating", false))
	var code: String = str(active_bilan.get("ending_code", "FIN_A"))
	var accent: Color = active_bilan.get("accent", Color(0.96, 0.85, 0.50))

	match code:
		"FIN_C_TRUE":
			badge_lbl.text = "★ DÉNOUEMENT SECRET DÉBLOQUÉ (1/4) — CHEMIN DE L'EMPATHIE ★"
			quote_lbl.text = "« L'histoire n'est plus une boucle. Merci d'avoir pris le temps de les connaître. »"
		"FIN_D_LOOP", "FIN_D_BREAK":
			badge_lbl.text = "⚖ ROUTE FROIDE (4/4) — L'ARCHIVISTE SANS VISAGE"
			quote_lbl.text = "« On devient toujours ce qu'on accepte d'utiliser comme un outil. »"
		"FIN_B":
			badge_lbl.text = "DOUBLE BILAN (2/4) — TRAJECTOIRE OUVERTE & INSTABLE"
			quote_lbl.text = "« L'histoire est une boucle. Allez-vous avoir le courage d'aller dans l'inconnu ? »"
		_:
			badge_lbl.text = "DOUBLE BILAN (1/4) — STABILITÉ ÉTERNELLE"
			quote_lbl.text = "« L'histoire est une boucle. Allez-vous avoir le courage d'aller dans l'inconnu ? »"

	title_lbl.text = active_bilan["title"]
	title_lbl.modulate = accent
	_render_bilan_body(0)
	continue_btn.text = "Revenir à Valcorne (Nouvelle Boucle)"

	var tw := create_tween()
	tw.tween_property(center_box, "modulate:a", 1.0, 0.7)


func _render_bilan_body(jitter: int) -> void:
	var deaths_txt: String = str(active_bilan.get("deaths_label", ""))
	if fluctuating_mode and jitter != 0:
		deaths_txt += "  [color=#ff9e64](±%d)[/color]" % abs(jitter)
	body_lbl.text = """[b][color=#ff6b6b]MORTS POTENTIELLES / DÉFINITIVES :[/color][/b]
%s

[b][color=#6ee08e]VIES POTENTIELLEMENT SAUVÉES :[/color][/b]
%s

[b][color=#ffd166]DEVENIR DE VALCORNE & DE L'ARCHIVISTE :[/color][/b]
%s

[i]%s[/i]

[color=#8ecae6]%s[/color]""" % [
		deaths_txt,
		active_bilan.get("saved_label", ""),
		active_bilan.get("protagonist", ""),
		active_bilan.get("moral_note", ""),
		active_bilan.get("post_credit", "")
	]


func _process(delta: float) -> void:
	if visible and is_bilan_mode and fluctuating_mode:
		flicker_timer += delta
		if flicker_timer >= 0.45:
			flicker_timer = 0.0
			_render_bilan_body(randi_range(120, 4800))


func _on_continue() -> void:
	if AudioManager and AudioManager.has_method("play_sfx"):
		AudioManager.play_sfx("ui_click")
	visible = false
	if is_bilan_mode:
		TimeManager.reset_to_morning()
		GameState.trigger_loop_reset()
	reset_sequence_completed.emit()
