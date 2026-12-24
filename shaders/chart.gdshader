shader_type spatial;
// The chart sheet: painted vellum, engraved lines, a pool of shade and slow mist
// under each hovering island, and one soft cloud shadow crossing everything.
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/chart.gdshaderinc"

uniform vec3 mist_color : source_color = vec3(0.36, 0.58, 0.86);
uniform float mist = 1.0;
// Warm pools the flames throw on the sheet: x, z, reach, strength.
uniform vec4 lamp_pool = vec4(-8.95, -4.75, 2.6, 1.0);
uniform vec4 candle_pool = vec4(8.34, -6.54, 1.1, 0.55);
uniform vec3 fire_color : source_color = vec3(1.0, 0.62, 0.30);
uniform float flicker = 1.0;

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float berth(vec2 p, float x) {
	return length((p - vec2(x, 0.0)) / vec2(2.25, 2.95));
}

void fragment() {
	vec2 p = world.xz;
	float texel = 0.5 * (length(dFdx(p)) + length(dFdy(p)));
	vec3 col; vec3 slope; float gilt; float grain;
	read_chart(p, texel, col, slope, gilt, grain);

	float e = min(berth(p, 0.0), min(berth(p, -5.22), berth(p, 5.22)));
	float pool = 1.0 - smoothstep(0.62, 1.62, e);
	col *= (1.0 - 0.80 * pool) * cloud_shadow(p);

	// Mist floats a hand's breadth above the sheet, so look it up along the view ray.
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec2 q = p + eye.xz / eye.y * 0.42;
	float eq = min(berth(q, 0.0), min(berth(q, -5.22), berth(q, 5.22)));
	float wisps = 0.4;
	if (!lite) {
		float a = texture(drift_tex, q * vec2(0.055, 0.080) + vec2(air * 0.008, -air * 0.003)).g;
		float b = texture(drift_tex, q * vec2(0.090, 0.130) - vec2(air * 0.006, air * 0.009)).b;
		wisps = smoothstep(0.62, 1.50, a * 1.25 + b * 0.70);
	}
	float ring = smoothstep(0.35, 1.0, eq) * (1.0 - smoothstep(0.95, 1.70, eq));
	float halo = exp(-sq((eq - 0.98) / 0.34));

	ALBEDO = col;
	ROUGHNESS = mix(0.62 - (grain - 0.5) * 0.25, 0.34, gilt);
	SPECULAR = mix(0.32, 0.85, gilt);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(-slope.x * 0.30, 1.0, -slope.z * 0.30)), 0.0)).xyz);
	float warm = lamp_pool.w * exp(-dot(p - lamp_pool.xy, p - lamp_pool.xy) / sq(lamp_pool.z))
		+ candle_pool.w * exp(-dot(p - candle_pool.xy, p - candle_pool.xy) / sq(candle_pool.z));
	EMISSION = mist_color * mist * (halo * 0.030 + ring * wisps * 0.060)
		+ (col + gilt_color * gilt * 0.25 + vec3(0.006, 0.004, 0.002)) * fire_color * warm * flicker * 1.7;
}
