shader_type spatial;
// Soft halos round the small lights, and dust in the big ones.
// INSTANCE_CUSTOM: tint xyz, w = which strength (below) or, for dust, minus a random number.
render_mode unshaded, shadows_disabled, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "res://shaders/room_light.gdshaderinc"
uniform float jar_glow = 0.2;
uniform float dust = 0.0;
uniform vec3 dust_tint = vec3(1.0, 0.75, 0.4);
uniform vec3 hook = vec3(-8.2, 17.0, -19.0);
uniform float swing = 0.0;
varying flat vec3 tint;
varying flat float speck;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 at = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	speck = 0.0;
	if (c.w < 0.0) {
		float r = -c.w;
		float life = fract(r * 7.13 + clock * (0.018 + 0.02 * c.x));
		at += vec3(sin(clock * 0.21 + r * 50.0) * 1.4 + (life - 0.5) * -3.0, sin(clock * 0.17 + r * 31.0) * 0.9 + (0.5 - life) * 2.0, cos(clock * 0.19 + r * 77.0) + life * 2.0);
		tint = dust_tint * dust * smoothstep(0.0, 0.25, life) * smoothstep(1.0, 0.7, life) * (0.35 + 0.65 * abs(sin(clock * (0.6 + c.y) + r * 90.0)));
		speck = 1.0;
	} else if (c.w < 0.5) {
		tint = c.xyz * jar_glow;
	} else if (c.w < 1.5) {
		// Hangs from the lantern, so it swings with it.
		vec3 arm = at - hook;
		at = hook + vec3(arm.x * cos(swing) - arm.y * sin(swing), arm.x * sin(swing) + arm.y * cos(swing), arm.z);
		tint = c.xyz * c_storm;
	} else if (c.w < 2.5) {
		tint = c.xyz * c_ember;
	} else {
		tint = c.xyz * c_lens;
	}
	vec3 view = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	view += normalize(-view) * (speck > 0.5 ? 0.0 : 1.6);
	view.xy += VERTEX.xy * size;
	POSITION = PROJECTION_MATRIX * vec4(view, 1.0);
}

void fragment() {
	float d = length(UV * 2.0 - 1.0);
	float soft = max(1.0 - d, 0.0);
	float a = mix(soft * soft * soft + 0.35 * soft * soft, smoothstep(1.0, 0.1, d), speck);
	ALBEDO = tint * a;
}
