shader_type spatial;
// Island pool. Depth comes from the baked ground height, so there is no screen read.
// The sheet itself rises from under the sand behind the front.
render_mode blend_mix, cull_back, depth_draw_never, diffuse_lambert_wrap, specular_schlick_ggx;
#include "res://shaders/island_front.gdshaderinc"

uniform sampler2D top_tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D waves_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 shallow_color : source_color = vec3(0.42, 0.93, 0.84);
uniform vec3 water_color : source_color = vec3(0.09, 0.72, 0.73);
uniform vec3 deep_color : source_color = vec3(0.02, 0.44, 0.54);
uniform vec3 moon_color : source_color = vec3(0.62, 0.84, 1.0);
uniform vec4 rings[4];          // x, z, age in seconds (below zero: unused), strength
uniform float ring_from[4];     // starting radius, so a ring can leave the lip of a plateau
uniform bool detail = true;
const float SURFACE = 0.06;

varying vec3 pos;
varying float level;
varying float rise;
varying float surge;

void vertex() {
	float w = wet_at(VERTEX.xz, 0.0);
	rise = w;
	surge = surge_at(VERTEX.xz);
	float e = mix(w * w * (3.0 - 2.0 * w), 1.0, fade_only);
	level = mix(-0.26, SURFACE, e) + 0.07 * w * (1.0 - w) * 4.0 * surge;
	float a = VERTEX.x * 2.3 + clock * 1.1;
	float b = VERTEX.z * 1.9 - clock * 0.9 + VERTEX.x;
	level += (sin(a) + sin(b)) * 0.0032 * motion * e;
	for (int i = 0; i < 4; i++) {
		if (rings[i].z >= 0.0) {
			float d = distance(VERTEX.xz, rings[i].xy) - rings[i].z * 1.7 - ring_from[i];
			level += exp(-d * d * 60.0) * 0.022 * rings[i].w * exp(-rings[i].z * 2.6) * e;
		}
	}
	VERTEX.y = level;
	pos = VERTEX;
}

void fragment() {
	float ground = (texture(top_tex, pos.xz / vec2(4.8, 6.2) + 0.5).b - 0.5) * 0.6;
	float depth = level - ground;
	vec2 drift = vec2(clock * 0.017, clock * 0.011);
	vec4 a = texture(waves_tex, pos.xz * 0.36 + drift);
	vec4 b = texture(waves_tex, pos.zx * 0.61 - drift * 1.7 + 0.37);
	vec2 slope = ((a.rg - 0.5) + (b.gr - 0.5) * 0.8) * mix(0.35, 1.0, motion);

	float ring_foam = 0.0;
	for (int i = 0; i < 4; i++) {
		if (rings[i].z >= 0.0) {
			vec2 off = pos.xz - rings[i].xy;
			float r = length(off);
			float fade = rings[i].w * exp(-rings[i].z * 2.6);
			float d = r - rings[i].z * 1.7 - ring_from[i];
			float inner = d + 0.22;
			float crest = exp(-d * d * 620.0) + 0.5 * exp(-inner * inner * 800.0);
			slope += off / max(r, 0.01) * crest * sign(d) * 1.1 * fade;
			ring_foam += crest * fade;
		}
	}

	float t = smoothstep(0.0, 0.20, depth);
	vec3 col = mix(shallow_color, water_color, smoothstep(0.0, 0.45, t));
	col = mix(col, deep_color, smoothstep(0.35, 1.0, t));
	col *= 0.90 + 0.35 * (a.a + b.a - 0.9);

	// Foam where the pool meets stone, plus a second line that breathes.
	float lace = a.a * 0.6 + b.a * 0.55;
	float shore = smoothstep(0.034, 0.006, depth - (lace - 0.55) * 0.05);
	float swell = 0.062 + 0.012 * sin(clock * 0.9 + pos.x * 2.0 + pos.z * 1.3);
	float second = smoothstep(0.012, 0.0, abs(depth - swell)) * smoothstep(0.55, 0.72, lace);
	// The leading lip of a flood is broken white water; a drain leaves only a wet line.
	float churn = smoothstep(0.02, 0.22, rise) * smoothstep(0.62, 0.30, rise) * surge;
	float wake = smoothstep(1.0, 0.45, rise) * surge;
	float foam = clamp(shore * (0.35 + lace) + second * 0.45 + ring_foam * (0.35 + 0.9 * lace)
		+ churn * smoothstep(0.30, 0.62, lace + churn * 0.12)
		+ wake * 0.7 * smoothstep(0.58, 0.72, lace), 0.0, 1.0);

	vec3 n = normalize(vec3(slope.x * 0.42, 1.0, slope.y * 0.42));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	// Moonlight breaks into short glints on the slopes that face the moon.
	float glint = smoothstep(0.30, 0.52, slope.y * 0.8 - slope.x * 0.45) * smoothstep(0.42, 0.62, b.a);
	glint *= detail ? motion : 0.0;

	ALBEDO = mix(col, vec3(0.93, 0.99, 0.98), foam);
	ROUGHNESS = mix(0.14, 0.75, foam);
	SPECULAR = 0.55;
	EMISSION = col * 0.16 + moon_color * (fres * 0.30 + glint * 0.55) + vec3(0.6, 0.95, 0.95) * foam * 0.12;
	float body = mix(0.34, 0.86, smoothstep(0.0, 0.17, depth));
	ALPHA = max(body + fres * 0.2, foam) * smoothstep(0.0, 0.010, depth) * mix(smoothstep(0.02, 0.12, rise), rise, fade_only);
}
