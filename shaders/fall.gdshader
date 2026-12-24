shader_type spatial;
// Thin sheet of water leaving a notch. Its state is the notch's state a moment
// earlier the further down you look, so it starts and stops from the top.
render_mode blend_mix, cull_disabled, depth_draw_never, diffuse_lambert_wrap, specular_schlick_ggx, shadows_disabled;
#include "res://shaders/island_front.gdshaderinc"

uniform sampler2D waves_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 water_color : source_color = vec3(0.35, 0.86, 0.86);

varying vec2 notch;

void vertex() {
	notch = UV2 * 8.0 - 4.0;
	float loose = smoothstep(0.25, 1.0, UV.y);
	VERTEX.x += sin(clock * 2.3 + UV.y * 9.0 + notch.x * 5.0) * 0.012 * loose * motion;
}

void fragment() {
	float down = UV.y;
	float w = wet_at(notch, 0.05 + down * 0.24);
	float run = clock * 0.62;
	float x = UV.x * 0.16 + notch.x * 0.37 + notch.y * 0.21;
	float a = texture(waves_tex, vec2(x, down * 0.55 - run)).a;
	float b = texture(waves_tex, vec2(x * 1.9 + 0.31, down * 0.85 - run * 1.45)).a;
	float streak = a * 0.55 + b * 0.55;
	float side = 1.0 - pow(abs(UV.x * 2.0 - 1.0), 2.5);
	// Breaks into threads, then drops, then nothing before the table.
	float tear = smoothstep(0.18, 0.98, down);
	float body = smoothstep(tear * 0.85, tear * 0.85 + 0.22, streak * (0.55 + 0.45 * side) + 0.12 * (1.0 - tear));
	float lip = smoothstep(0.30, 0.05, down);
	ALBEDO = mix(water_color, vec3(0.76, 0.93, 1.0), clamp(smoothstep(0.42, 0.68, streak) + tear * 0.4, 0.0, 1.0));
	EMISSION = ALBEDO * vec3(0.14, 0.20, 0.26);
	ROUGHNESS = 0.35;
	ALPHA = body * side * mix(0.88, 0.55, lip) * smoothstep(1.0, 0.72, down) * smoothstep(0.0, 0.05, down) * smoothstep(0.35, 0.75, w);
}
