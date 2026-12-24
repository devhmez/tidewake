extends Node3D
## Interface check: every state and panel at 1440x900, then the tight ones at 1152x720.
## Prints each label that does not fit and each plate that covers another.
const States = preload("res://tests/tools/harness_hud_states.gd")
const Hud = preload("res://view/hud/hud.gd")
const Look = preload("res://view/look.gd")
const Cards = preload("res://game/cards.gd")
const D = preload("res://game/duel.gd")

var hud
var studio
var faults := 0
var prefix := "hud/"


func shoot(p_studio) -> void:
	studio = p_studio
	var only := OS.get_environment("HUD_ONLY")
	add_child(load("res://view/lighting.gd").new())
	var cam: Camera3D = studio.game_camera()
	add_child(cam)
	hud = Hud.new()
	add_child(hud)
	hud.setup(cam)
	for small in [false, true]:
		if small:
			prefix = "hud/small_"
			studio.view.size = Vector2i(1152, 720)
			studio.view.size_2d_override = Vector2i(1440, 900)
			studio.view.size_2d_override_stretch = true
			await studio.wait(0.1)
		for id in ["board", "panels", "cards", "moments"]:
			if only == "" or only == id:
				await call(id)
	print("HUD FAULTS ", faults)


func take(shot: String, seconds := 0.45) -> void:
	await studio.wait(seconds)
	await studio.snap(prefix + shot)
	for line in States.misfits(hud):
		faults += 1
		print("  FIT ", shot, ": ", line)


func board() -> void:
	var s := States.opening()
	States.stage(self, s)
	hud.show_state(States.view(s))
	await take("opening")
	report("opening")
	hud.show_state(States.view(s, {"p": States.after(s, 0, 1), "selected": 0, "target": 1,
		"message": "Cloudburst on Crown.", "detail": "Stormray +1 strike. Ember Ram -1 strike."}))
	await take("preview")
	report("preview")
	s = States.full()
	States.stage(self, s)
	hud.show_state(States.view(s, {"selected": 0, "message": "Starfall. Choose a rival crew.", "detail": "Deals 2 damage and ignores guard."}))
	await take("full")
	report("full")
	hud.show_state(States.view(s, {"p": States.after(s, 0, 0), "selected": 0, "target": 0, "message": "Starfall on Shoal.", "detail": "Ember Ram falls. Shoal would be yours."}))
	await take("full_falls")
	s = States.widest()
	States.stage(self, s)
	hud.show_state(States.view(s, {"p": States.after(s, 0, 1), "selected": 0, "target": 1,
		"message": "You  ·  Signal Spire on Haven",
		"detail": "Crown floods; Stormray on Shoal 2 to 3; Ember Ram on Shoal 3 to 2; Stormray on Haven 2 to 3; Ember Ram on Haven 3 to 2; Mist Owl 1 to 3; Dune Fox 3 to 1."}))
	await take("widest")
	report("widest")
	s = States.resting()
	States.stage(self, s)
	hud.show_state(States.view(s, {"message": "Stormray shaped Shoal.", "detail": "It rests this round and strikes for 0."}))
	await take("resting")
	report("resting")
	s.side = 1
	hud.show_state(States.view(s, {"phase": "rival", "busy": true, "message": "Rival's turn", "detail": "Reading the weather..."}))
	await take("rival_turn")


func panels() -> void:
	var s := States.opening()
	States.stage(self, s)
	hud.show_state(States.view(s))
	hud.open("title", {"replay": true})
	await take("title")
	hud.open("settings")
	await take("title_settings")
	hud.close()
	hud.close()
	for id in ["rules", "log", "settings", "confirm"]:
		hud.open(id)
		await take("panel_" + id)
		hud.close()
	s = States.full()
	s.light = [8, 6]
	s.winner = 0
	hud.show_state(States.view(s, {"phase": "over", "message": "Your light carries the night.", "detail": "Rematch, or watch it again."}))
	hud.open("result", {"winner": 0, "light": [8, 6], "round": 7, "title": "Your lighthouse shines brightest", "replay": true})
	await take("panel_result")
	hud.open("result", {"winner": 1, "light": [4, 9], "round": 1, "title": "The rival holds the night", "replay": false})
	await take("panel_result_replay")
	hud.close()


func cards() -> void:
	var ids := Cards.LIST.keys()
	for page in 3:
		var s := States.opening()
		s.hands[0] = ids.slice(page * 4, page * 4 + 4)
		s.units[0][0].hp = 2
		s.energy[0] = 3 if page != 1 else 1
		s.wet = [false, true, false]
		States.stage(self, s)
		hud.show_state(States.view(s, {"selected": 1 if page == 2 else -1}))
		await take("cards_%d" % page)


func moments() -> void:
	var s := States.opening()
	States.stage(self, s)
	hud.show_state(States.view(s))
	await studio.wait(0.3)
	hud.coach("Two crews share Shoal. The rival's Ember Ram strikes for 3, and your Stormray has 4 health.",
		hud.plates[1][0].get_global_rect().merge(hud.plates[0][0].get_global_rect()), "Next")
	await take("coach_side")
	hud.coach("Pick up Cloudburst.", hud.card_buttons[0].get_global_rect())
	await take("coach_card")
	hud.coach("When you are done planning, commit your turn.", hud.commit_button.get_global_rect(), "I see")
	await take("coach_commit")
	hud.coach_off()
	hud.pop(0, 0, "+1 strike", "up")
	hud.pop(1, 0, "-1 strike", "down")
	hud.pop(0, 1, "-3 health", "damage")
	hud.pop(0, 1, "1 blocked", "guard")
	hud.pop(1, 2, "+3 health", "heal")
	hud.pop(0, 2, "Falls", "ko")
	hud.tick_score(1, 3)
	await take("pops", 0.3)
	await studio.wait(1.4)
	hud.banner("Round 2", "Your rival leads", "rival")
	await take("banner", 0.5)
	await studio.wait(1.2)
	hud.rival_card("beetle", Vector2(1163, 280))
	await take("rival_card", 0.6)
	await studio.wait(0.78)
	await studio.snap(prefix + "rival_card_fly")
	await studio.wait(0.5)
	hud.throw_card(0, "rain", Vector2(720, 360))
	await studio.wait(0.2)
	await studio.snap(prefix + "throw")
	await studio.wait(0.13)
	await studio.snap(prefix + "throw_end")
	await studio.wait(0.5)
	hud.deal(2)
	await studio.wait(0.2)
	await studio.snap(prefix + "deal")
	await studio.wait(0.4)


func report(shot: String) -> void:
	for line in States.overlaps(hud):
		faults += 1
		print("  OVERLAP ", shot, ": ", line)
