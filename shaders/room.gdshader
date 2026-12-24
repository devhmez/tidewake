shader_type spatial;
// Stone, oak, brass and rope of the lamp room. Light is baked per lamp into three
// maps; here each lamp is only turned up, down or tinted. The scene's own lights
// never touch it.
render_mode unshaded, shadows_disabled, cull_back;
#include "res://shaders/room_light.gdshaderinc"
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D light0_tex : hint_default_black, filter_linear_mipmap;   // table lamp, stove, storm lantern
uniform sampler2D light1_tex : hint_default_black, filter_linear_mipmap;   // left, middle, right window
uniform sampler2D light2_tex : hint_default_black, filter_linear_mipmap;   // lens, straight moon or sun, fill
uniform sampler2D noise_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float damp = 0.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 paint = texture(albedo_tex, UV).rgb;
	vec3 a = texture(light0_tex, UV).rgb;
	vec3 b = texture(light1_tex, UV).rgb;
	vec3 c = texture(light2_tex, UV).rgb;
	// Undo the square root and the scale art/world/room.py stored them with.
	a *= a * vec3(1.0, 0.5, 1.5);
	b *= b * 3.0;
	c *= c * vec3(2.5, 1.5, 2.2);
	// Reveals sit right at the glass; hold them back so they glow instead of burn.
	b /= 1.0 + 0.75 * b;
	// Warm light pools low in the room and leaves the vault to the dark.
	float low = mix(0.26, 1.0, smoothstep(14.5, 1.0, world.y));
	vec3 lit = (c_lamp * a.r + c_fill * c.b) * low + c_ember * a.g + c_storm * a.b * mix(0.55, 1.0, low);
	lit += c_left * b.r + c_mid * b.g + c_right * b.b;
	lit += c_lens * c.r + c_low * c.g;
	// A pool of quiet behind the opponent's head and shoulders.
	vec2 q = vec2(world.x / 9.5, (world.y - 6.0) / 9.0);
	lit *= 1.0 - 0.40 * exp(-dot(q, q) * 1.2) * smoothstep(-24.0, -26.5, world.z);
	float metal = COLOR.r;
	float glow = COLOR.g;
	float gloss = COLOR.b;
	// Brass keeps its own colour even under storm light.
	lit = mix(lit, vec3(dot(lit, vec3(0.35, 0.45, 0.20))) * vec3(1.05, 0.98, 0.94), 0.55 * metal);
	vec3 col = paint * lit * mix(1.0, 0.55, metal);
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize(CAMERA_POSITION_WORLD - world);
	if (gloss > 0.05) {
		float fres = 0.05 + 0.95 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 4.0);
		vec3 seen = room_mirror(world, reflect(-v, n), 1.0 - gloss * mix(0.80, 0.62, metal));
		// Recesses are dark in every bake; use them as occlusion for reflections too.
		float open = clamp(0.25 + 1.6 * c.b + 0.8 * max(a.r, max(b.g, max(b.r, b.b))), 0.0, 1.0);
		col += seen * open * gloss * mix(vec3(fres * 0.8), paint * 1.5 + fres * 0.25, metal);
	}
	float veil = smoothstep(16.0, 52.0, distance(world, CAMERA_POSITION_WORLD));
	col = mix(col, haze, veil * 0.42);
	if (glow > 0.75) {
		// Lantern glass: a teardrop flame seen through old, slightly smoky glass.
		float h = (world.y - 4.2);
		float face = clamp(dot(n, v), 0.0, 1.0);
		float lick = texture(noise_tex, vec2(fire * 0.21, h * 0.10 - fire * 0.35)).r - 0.5;
		float side = sqrt(max(1.0 - face * face, 0.0));
		float flame = smoothstep(0.42 - 0.20 * h, 0.05, abs(side + lick * 0.25)) * smoothstep(-0.55, -0.20, h) * smoothstep(0.95, 0.15, h);
		col = c_storm * (0.34 + 0.55 * face * smoothstep(1.2, -0.3, abs(h)) + flame * 4.0);
		col += room_mirror(world, reflect(-v, n), 0.1) * 0.08;
	} else if (glow > 0.25) {
		// A bed of coals with small flames working up behind the bars.
		float h = clamp((world.y + 3.55) / 2.2, 0.0, 1.0);
		float coal = texture(noise_tex, vec2(world.x * 0.46, world.y * 0.40) + vec2(0.0, fire * 0.002)).r;
		float lick = texture(noise_tex, vec2(world.x * 0.36 + fire * 0.010, world.y * 0.115 - fire * 0.085)).r;
		float bed = smoothstep(0.52, 0.30, h + (coal - 0.5) * 0.22);
		float flame = smoothstep(0.10, 0.42, lick - h * 0.62 + 0.10);
		col = c_ember * (vec3(0.10, 0.045, 0.030) + mix(vec3(0.30, 0.13, 0.06), vec3(1.15, 1.05, 0.70), smoothstep(0.42, 0.82, coal + 0.10 * sin(fire * 1.3 + world.x * 3.0))) * bed);
		col += c_ember * mix(vec3(0.75, 0.55, 0.30), vec3(1.7, 2.3, 2.2), smoothstep(0.25, 0.75, lick - h * 0.45 + 0.15)) * flame * (1.0 - bed * 0.45);
	}
	ALBEDO = col;
}
