extends Control
class_name LoopResetOverlay
## Gère deux écrans cinématiques majeurs :
## 1. Le Flash Blanc + Reset de Minuit (00h00 -> 08h00, Boucle N+1)
## 2. L'Écran du Double Bilan (Fin A Maintenir vs Fin B Briser) + Phrase Signature

signal reset_sequence_completed

var bg_rect: ColorRect
var center_box: VBoxContainer
var title_lbl: Label
var body_lbl: RichTextLabel
var quote_lbl: Label
var continue_btn: Button
var is_bilan_mode: bool = false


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
	center_box.offset_left = -380
	center_box.offset_right = 380
	center_box.offset_top = -230
	center_box.offset_bottom = 230
	center_box.add_theme_constant_override("separation", 16)
	add_child(center_box)

	title_lbl = Label.new()
	title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_lbl.add_theme_font_size_override("font_size", 28)
	title_lbl.modulate = Color(0.96, 0.85, 0.50)
	center_box.add_child(title_lbl)

	body_lbl = RichTextLabel.new()
	body_lbl.bbcode_enabled = true
	body_lbl.custom_minimum_size = Vector2(0, 220)
	body_lbl.add_theme_font_size_override("normal_font_size", 16)
	center_box.add_child(body_lbl)

	quote_lbl = Label.new()
	quote_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	quote_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	quote_lbl.add_theme_font_size_override("font_size", 18)
	quote_lbl.modulate = Color(0.85, 0.92, 1.0)
	center_box.add_child(quote_lbl)

	continue_btn = Button.new()
	continue_btn.custom_minimum_size = Vector2(260, 44)
	continue_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	continue_btn.pressed.connect(_on_continue)
	center_box.add_child(continue_btn)


func play_midnight_reset(new_loop: int) -> void:
	is_bilan_mode = false
	visible = true
	bg_rect.color = Color(1.0, 1.0, 1.0, 1.0)
	center_box.modulate.a = 0.0

	title_lbl.text = "00h00 — RÉINITIALISATION DU CYCLE (BOUCLE %d)" % new_loop
	body_lbl.text = """[center]Les sirènes s'éteignent brutalement sur Valcorne. Un claquement d'horloge mécanique déchire la nuit.

[color=#ffd166]• Votre Carnet de Persistance (O01), vos Citations et le Graphe des 84 Énigmes sont conservés.[/color]
[color=#8ecae6]• Les Objets de Cycle ont été réinitialisés à 08h00.[/color]
[color=#c285ff]• Les Reliques d'Anomalie et la Mémoire Résiduelle des habitants persistent...[/color]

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
	center_box.modulate.a = 1.0

	var bilan := GameState.compute_double_bilan(choice_break)
	title_lbl.text = bilan["title"]
	body_lbl.text = """[b][color=#ff6b6b]MORTS POTENTIELLES / DÉFINITIVES :[/color][/b]
%s

[b][color=#6ee08e]VIES POTENTIELLEMENT SAUVÉES :[/color][/b]
%s

[b][color=#ffd166]DEVENIR DU PROTAGONISTE :[/color][/b]
%s

[i]%s[/i]
[color=#8ecae6]%s[/color]""" % [
		bilan["deaths_label"],
		bilan["saved_label"],
		bilan["protagonist"],
		bilan["moral_note"],
		bilan["post_credit"]
	]
	quote_lbl.text = "« L'histoire est une boucle. Allez-vous avoir le courage d'aller dans l'inconnu ? »"
	continue_btn.text = "Revenir à Valcorne (Nouvelle Boucle)"


func _on_continue() -> void:
	visible = false
	if is_bilan_mode:
		TimeManager.reset_to_morning()
		GameState.trigger_loop_reset()
	reset_sequence_completed.emit()
