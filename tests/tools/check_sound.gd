extends SceneTree
## Checks view/sound.gd and its files with the real engine mixer, without a speaker:
##   Godot --headless --path . --quit-after 4000 --script tests/tools/check_sound.gd
## Add `-- --dump <folder>` to also write what the engine mixed as raw floats for art/audio/check.py.
const Sound = preload("res://view/sound.gd")
const RATE := 44100
var bad: Array[String] = []


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var dump := a[a.find("--dump") + 1] if "--dump" in a else ""
	await _quiet_when_headless()
	_files()
	for f: String in ["music_base", "music_melody", "music_pulse"]:
		_seam(f, 76.8, dump)
	_seam("ambience", 57.6, dump)
	_lockstep()
	await _behaviour()
	for b in bad:
		print("FAIL ", b)
	print("sound: ", "all checks passed" if bad.is_empty() else "%d problems" % bad.size())
	quit(0 if bad.is_empty() else 1)


func expect(ok: bool, what: String) -> void:
	if not ok:
		bad.append(what)


## The plain headless case, as the rules and table tests will use it.
func _quiet_when_headless() -> void:
	var s := Sound.new()
	root.add_child(s)
	await process_frame
	expect(not s.live and s.get_child_count() == 0, "a headless run built audio players")
	for cue: String in Sound.CUES:
		s.play(cue, 1.1, 0.4, -3.0)
	for m: String in Sound.MOODS:
		s.mood(m)
	s.set_levels(0.5, 0.0)
	s.duck(1.0)
	await process_frame
	s.free()


func _files() -> void:
	var takes := 0
	for cue: String in Sound.CUES:
		var found := 0
		for tail: String in [".wav", ".mp3", "_a.wav", "_b.wav", "_c.wav"]:
			if ResourceLoader.exists(Sound.DIR + cue + tail):
				var st: AudioStream = load(Sound.DIR + cue + tail)
				found += 1
				expect(st.get_length() > 0.05 and st.get_length() < 8.0, "%s%s has length %.2f" % [cue, tail, st.get_length()])
				if st is AudioStreamWAV:
					expect(st.loop_mode == AudioStreamWAV.LOOP_DISABLED, cue + " loops")
					expect(st.stereo and st.mix_rate == RATE, cue + " is not 44.1 kHz stereo")
		expect(found > 0, "no file for cue " + cue)
		takes += found
	print("files: %d cues, %d takes" % [Sound.CUES.size(), takes])


## Runs a loop past its end and looks at the join: the second pass must repeat the first one
## sample for sample, and the join must be no rougher than the music around it.
func _seam(file: String, seconds: float, dump: String) -> void:
	var s := Sound.new()
	var st := s._loop(file, roundi(seconds * 50.0 / 60.0))
	s.free()
	var n := roundi(seconds * RATE)
	var pb := st.instantiate_playback()
	pb.start(0.0)
	var x := pb.mix_audio(1.0, n + RATE)
	expect(x.size() == n + RATE and pb.get_loop_count() == 1, file + " did not loop once")
	var lag := 0
	var least := INF
	for d in range(-40, 41):
		var e := 0.0
		for i in range(2000, 6000, 4):
			e += (x[i] - x[n + i + d]).length_squared()
		if e < least:
			least = e
			lag = d
	expect(lag == 0, "%s comes back %d samples late" % [file, lag])
	var same := 0.0
	var power := 0.0
	for i in range(2000, 40000):
		same += (x[i] - x[n + i]).length_squared()
		power += x[i].length_squared()
	var twin := 10.0 * log(same / power + 1e-12) / log(10.0)
	expect(twin < -50.0, "%s second pass differs from the first: %.1f dB" % [file, twin])
	# Curvature spikes are how a click looks in numbers.
	var at_join := _rough(x, n - 400, n + 400)
	var around := 0.0
	for k in 40:
		around = maxf(around, _rough(x, n - RATE + k * 800, n - RATE + (k + 1) * 800))
	expect(at_join <= around * 1.15, "%s has a click at the join: %.5f against %.5f" % [file, at_join, around])
	print("%-13s loops at %.4f s, lag %d, second pass %.0f dB, roughest step at the join %.5f, nearby music %.5f" % [file, seconds, lag, twin, at_join, around])
	if dump:
		var f := FileAccess.open("%s/%s.f32" % [dump, file], FileAccess.WRITE)
		f.store_buffer(x.to_byte_array())


func _rough(x: PackedVector2Array, from: int, to: int) -> float:
	var worst := 0.0
	for i in range(from, to):
		worst = maxf(worst, (x[i + 1] - 2.0 * x[i] + x[i - 1]).length())
	return worst


## All layers through AudioStreamSynchronized, two passes: the sum must equal the layers mixed apart.
func _lockstep() -> void:
	var s := Sound.new()
	var joined := AudioStreamSynchronized.new()
	joined.stream_count = 3
	var alone: Array[AudioStreamPlayback] = []
	for i in 3:
		var st := s._loop(Sound.LAYERS[i], Sound.MUSIC_BEATS)
		joined.set_sync_stream(i, st)
		joined.set_sync_stream_volume(i, 0.0)
		alone.append(st.instantiate_playback())
		alone[i].start(0.0)
	s.free()
	var all := joined.instantiate_playback()
	all.start(0.0)
	var worst := 0.0
	for block in 170:
		var sum := all.mix_audio(1.0, RATE)
		var parts: Array[PackedVector2Array] = []
		for p in alone:
			parts.append(p.mix_audio(1.0, RATE))
		if block in [0, 75, 76, 77, 100, 153, 154, 169]:
			for i in range(0, RATE, 7):
				worst = maxf(worst, (sum[i] - parts[0][i] - parts[1][i] - parts[2][i]).length())
	expect(worst < 0.0005, "layers slip apart: %.5f" % worst)
	var t := Time.get_ticks_usec()
	all.mix_audio(1.0, RATE * 20)
	print("decoding and mixing all three layers costs %.2f%% of one core" % ((Time.get_ticks_usec() - t) / 20e6 * 100.0))
	print("layers over 170 s (two joins): largest difference from separate mixes %.6f" % worst)


func _behaviour() -> void:
	var s := Sound.new()
	s.force_live = true
	root.add_child(s)
	await process_frame
	var nodes := s.get_child_count()
	expect(s.live and nodes == Sound.VOICES + 2, "expected %d players, found %d" % [Sound.VOICES + 2, nodes])
	expect(AudioServer.get_bus_index("Music") > 0 and AudioServer.get_bus_index("Effects") > 0, "buses missing")
	# No take twice in a row, all takes used.
	var before := ""
	var seen := {}
	for i in 60:
		var st: AudioStream = s._pick("impact")
		expect(st.resource_path != before, "the same take played twice running")
		before = st.resource_path
		seen[before] = true
	expect(seen.size() == 3, "only %d impact takes used" % seen.size())
	expect(is_equal_approx(s._in_scale(1.0), 1.0) and absf(s._in_scale(0.84) - 0.8909) < 0.001, "pitched cues leave the scale")
	# A flood of calls stays inside the pool.
	for k in 400:
		s.play(Sound.CUES[k % Sound.CUES.size()], 1.0, sin(k), -40.0)
		if k % 40 == 0:
			await process_frame
	expect(s.get_child_count() == nodes, "players were added while playing")
	var crowd := 0
	for v in s._voices:
		crowd += int(v.playing)
	expect(crowd > 4 and crowd <= Sound.VOICES, "%d voices busy" % crowd)
	print("400 cues at once: %d voices busy, %d nodes" % [crowd, s.get_child_count()])
	s._hold = 0.0
	# Moods reach their mix, one ending per result, off really stops.
	var start := Time.get_ticks_msec()
	for step: Array in [["title", 2.8, [1, 1, 0]], ["tense", 2.2, [1, -1, 1]], ["calm", 3.4, [1, -1, 0]], ["victory", 0.9, [0, 0, 0]], ["off", 1.4, [0, 0, 0]]]:
		s.mood(step[0])
		await create_timer(step[1]).timeout
		var now := []
		for i in 3:
			now.append(snappedf(db_to_linear(s._layers.get_sync_stream_volume(i)), 0.01))
			if step[2][i] >= 0:
				expect((now[i] > 0.3) == (step[2][i] == 1), "mood %s layer %d is at %.2f" % [step[0], i, now[i]])
		print("mood %-8s layers %s  position %.2f" % [step[0], now, s._music.get_playback_position()])
	expect(not s._music.playing and not s._sea.playing, "off left the music running")
	expect(Time.get_ticks_msec() - start < 20000, "too slow")
	s.mood("title")
	s.duck(0.5)
	await create_timer(0.4).timeout
	expect(s._duck < 0.4, "duck did not lower the music")
	await create_timer(1.4).timeout
	expect(s._duck > 0.95, "duck did not let go")
	# A drawn duel: the ending plays over silence, then calm music returns.
	s.mood("calm")
	s.play("draw")
	await create_timer(1.0).timeout
	expect(s._gain[0] < 0.01 and s._hold > 1.0, "the music did not wait for the draw")
	s._hold = 0.0
	await create_timer(1.0).timeout
	expect(s._gain[0] > 0.2, "the music did not return after the draw")
	s.set_levels(0.0, 0.5)
	expect(AudioServer.is_bus_mute(AudioServer.get_bus_index("Effects")), "zero level is not silent")
	expect(absf(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Music")) + 12.04) < 0.1, "half level is off")
	s.set_levels(1.0, 1.0)
	# Starting again while an ending rings: it fades and frees its voice, and the next cue is at full level.
	s._when.clear()
	s._hold = 0.0
	s.mood("victory")
	await create_timer(0.3).timeout
	s.mood("calm")
	await create_timer(1.6).timeout
	var ringing := 0
	for i in Sound.VOICES:
		ringing += int(s._voices[i].playing and s._busy[i].cue == "victory")
	expect(ringing == 0 and s._gain[0] > 0.1, "an old ending blocks the next duel")
	var buses := AudioServer.bus_count
	s.free()
	var again := Sound.new()
	again.force_live = true
	root.add_child(again)
	expect(AudioServer.bus_count == buses, "buses pile up on reload")
	again.free()
	# Let the mixer drop its last references before the engine shuts down.
	await create_timer(0.4).timeout
