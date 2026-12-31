extends Control
class_name CorrelationBoardCanvas
## Dessine visuellement le Graphe de Corrélation (style Outer Wilds) :
## 5 colonnes par branche (Bleue, Verte, Violette, Orange, Rouge) et liens entre nœuds.

var node_positions: Dictionary = {}


func _ready() -> void:
	custom_minimum_size = Vector2(900, 420)


func _draw() -> void:
	if not PuzzleGraph:
		return
	node_positions.clear()
	var branches := ["bleu", "vert", "violet", "orange", "rouge"]
	var branch_colors := {
		"bleu": Color(0.40, 0.64, 1.0),
		"vert": Color(0.43, 0.88, 0.56),
		"violet": Color(0.76, 0.52, 1.0),
		"orange": Color(1.0, 0.68, 0.36),
		"rouge": Color(1.0, 0.40, 0.40)
	}

	var w := size.x
	var h := size.y
	if w < 100 or h < 100:
		return

	# Positionner les 84 nœuds en 5 rangées propres
	for row_idx in range(branches.size()):
		var br: String = branches[row_idx]
		var list := PuzzleGraph.get_puzzles_by_branch(br)
		var y := 42.0 + row_idx * ((h - 70.0) / 4.0)
		var count := maxi(1, list.size())
		for i in range(list.size()):
			var x := 36.0 + (float(i) / float(maxi(1, count - 1))) * (w - 72.0)
			if count == 1:
				x = w * 0.5
			node_positions[list[i]["id"]] = Vector2(x, y)

	# Dessiner les arêtes (unlocks)
	for pid in node_positions.keys():
		var p := PuzzleGraph.get_puzzle(pid)
		var from_pos: Vector2 = node_positions[pid]
		var from_solved := PuzzleGraph.is_solved(pid)
		for target_id in p.get("unlocks", []):
			if node_positions.has(target_id):
				var to_pos: Vector2 = node_positions[target_id]
				var to_solved := PuzzleGraph.is_solved(target_id)
				var col := Color(0.43, 0.88, 0.56, 0.55) if (from_solved and to_solved) else (Color(0.95, 0.80, 0.45, 0.35) if from_solved else Color(0.35, 0.38, 0.48, 0.16))
				draw_line(from_pos, to_pos, col, 1.5 if from_solved else 1.0, true)

	# Dessiner les nœuds
	var font := ThemeDB.fallback_font
	for pid in node_positions.keys():
		var p := PuzzleGraph.get_puzzle(pid)
		var pos: Vector2 = node_positions[pid]
		var solved := PuzzleGraph.is_solved(pid)
		var disc := PuzzleGraph.is_discovered(pid)
		var base_col: Color = branch_colors.get(p.get("branch", "bleu"), Color.WHITE)
		var fill := base_col if solved else (base_col.darkened(0.45) if disc else Color(0.18, 0.20, 0.26))
		var r := 9.0 if solved else (7.0 if disc else 5.0)
		draw_circle(pos, r, fill)
		if solved:
			draw_arc(pos, r + 2.0, 0, TAU, 16, Color(1, 0.95, 0.7), 1.5)
		if font and (solved or disc):
			draw_string(font, pos + Vector2(-12, -11), pid, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(0.92, 0.94, 0.98))
