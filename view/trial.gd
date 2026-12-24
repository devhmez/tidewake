extends Node
## Lets a built game prove that it works, without anyone at the keyboard:
##   Tidewake --headless -- --trial
## Plays one staged duel by itself in quick time, opens a table for a friend on this network,
## and one on the server it was built with, says how it went and quits. Nothing of it is saved.
const D = preload("res://game/duel.gd")
var table
var _bad: Array[String] = []


func _init(p_table) -> void:
	table = p_table


func _ready() -> void:
	_run.call_deferred()


func _settled(seconds := 60.0) -> void:
	var end := Time.get_ticks_msec() + seconds * 1000.0
	while table.busy:
		if Time.get_ticks_msec() > end:
			_bad.append("the table stopped responding")
			return
		Engine.time_scale = 12.0
		await get_tree().process_frame


func _open(how: String, where: String) -> void:
	table._on_menu("online_open", how)
	var end := Time.get_ticks_msec() + 12000
	while table.online.state == "dialing" and Time.get_ticks_msec() < end:
		await get_tree().process_frame
	var open: bool = table.online.state == "waiting"
	print("A table %s: %s" % [where, "open" if open else table.hud._panels.online._note.text])
	if not open:
		_bad.append("no table could be opened " + where)
	table.online.leave()


func _run() -> void:
	table.new_duel(7)
	await get_tree().process_frame
	await _settled()
	while table.s.winner == D.LIVE and _bad.is_empty():
		var move := D.choose(table.s, 0)
		if move.is_empty():
			table.commit_turn()
		else:
			table.act(move[0], move[1])
		await get_tree().process_frame
		await _settled()
		if table.stage.shown != table.s:
			_bad.append("the scene drifted from the rules")
	Engine.time_scale = 1.0
	print("Trial duel on %s: %d to %d after %d rounds" % [OS.get_name(), table.s.light[0], table.s.light[1], table.s.round])
	table._on_menu("title")
	await _open("near", "on this network")
	if table.online.server() != "":
		await _open("far", "online")
	print("Trial passed" if _bad.is_empty() else "Trial failed: " + ", ".join(_bad))
	get_tree().quit(int(not _bad.is_empty()))
