shader_type spatial;
// Painted island rock and sand. One texture set serves both weathers: sand gains
// wind ripples and cracks when dry, rock turns slick and mossy when wet.
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/island_front.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : filter_linear_mipmap_anisotropic, repeat_disable; // island-space normal
uniform sampler2D mask_tex : filter_linear_mipmap, repeat_disable; // R occlusion, G moss, B pad ring, A lantern light
uniform sampler2D top_tex : filter_linear_mipmap, repeat_disable;  // RG sand slope, B height, A cracks
uniform sampler2D waves_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 moss_low : source_color = vec3(0.10, 0.27, 0.17);
uniform vec3 moss_high : source_color = vec3(0.42, 0.62, 0.25);
uniform vec3 sun_tint = vec3(1.20, 1.05, 0.84);   // dry rock looks sun-baked
uniform vec3 dust_color : source_color = vec3(0.80, 0.53, 0.24);
uniform vec3 seat_near : source_color = vec3(0.38, 0.94, 0.83);
uniform vec3 seat_far : source_color = vec3(1.0, 0.58, 0.48);
uniform vec3 lamp_color : source_color = vec3(1.0, 0.72, 0.38);
uniform float lamp_level = 0.4;
uniform float ring_near = 1.0;
uniform float ring_far = 1.0;
uniform bool detail = true;
const float SURFACE = 0.06;

varying vec3 pos;

void vertex() {
	pos = VERTEX;
}

void fragment() {
	vec3 col = texture(albedo_tex, UV).rgb;
	vec3 n = texture(normal_tex, UV).rgb * 2.0 - 1.0;
	vec4 m = texture(mask_tex, UV);
	vec4 top = texture(top_tex, pos.xz / vec2(4.8, 6.2) + 0.5);
	vec4 wide = texture(waves_tex, pos.xz * 0.31 + 0.13);
	vec4 near = texture(waves_tex, pos.xz * 1.35 + vec2(pos.y, -pos.y) * 1.25);
	float seat_ring = smoothstep(0.55, 0.9, m.b);
	float is_sand = smoothstep(0.12, 0.28, m.b) * (1.0 - seat_ring);
	float flat_up = smoothstep(0.35, 0.75, n.y);

	// The edge of the change is ragged, and sand holds its damp a little longer.
	vec2 at = pos.xz + (wide.rg - 0.5) * 0.7;
	float wet = smoothstep(0.0, 1.0, wet_at(at, 0.02));
	float dry = 1.0 - wet;
	float edge = 4.0 * wet * dry;

	// Dry: ripples, cracks, dust on every ledge.
	float sand = flat_up * is_sand;
	float set_in = smoothstep(0.35, 1.0, dry);
	vec2 slope = (top.rg - 0.5) * 2.0 * sand;
	vec3 dry_n = normalize(n + vec3(slope.x, 0.0, slope.y) * 0.85 * set_in);
	vec3 dry_col = col * mix(sun_tint, vec3(1.0), is_sand) * (1.0 + (slope.x - slope.y) * 0.55);
	dry_col = mix(dry_col, col * vec3(0.30, 0.20, 0.17), top.a * sand * set_in * 0.85);
	float dust = smoothstep(0.35, 1.0, m.g * (0.35 + near.a * 1.3)) * set_in;
	dry_col = mix(dry_col, dust_color * (0.55 + 0.75 * wide.a), dust * 0.40);
	if (detail) {
		// Low streaks of blown sand.
		vec2 gust = pos.xz * vec2(0.34, 0.95) + vec2(-clock * 0.055, clock * 0.012);
		float blow = texture(waves_tex, gust).a * texture(waves_tex, pos.xz * 0.12 - clock * 0.02).a;
		dry_col += dust_color * smoothstep(0.30, 0.52, blow) * sand * 0.20 * set_in * motion;
	}

	// Wet: dark slick rock, moss that creeps in, a cool bed with moving light.
	float under = smoothstep(SURFACE + 0.03, SURFACE - 0.02, pos.y) * flat_up;
	float grey = dot(col, vec3(0.3, 0.55, 0.15));
	vec3 wet_col = mix(vec3(grey), col, 1.12) * mix(vec3(0.66, 0.72, 0.80), vec3(0.42, 0.62, 0.60), under);
	float moss = smoothstep(0.0, 0.22, m.g * (0.45 + near.a * 1.1) - 0.18 - 1.1 * (1.0 - smoothstep(0.3, 1.0, wet)));
	vec3 green = mix(moss_low, moss_high, clamp((near.a - 0.32) * 1.7 + (wide.a - 0.5) * 0.8 + n.y * 0.25, 0.0, 1.0)) * mix(0.45, 1.0, m.r);
	wet_col = mix(wet_col, green, moss * 0.9 * (1.0 - under * 0.6));
	float web = 0.0;
	if (detail) {
		vec2 drift = vec2(clock * 0.013, -clock * 0.009);
		web = min(texture(waves_tex, pos.xz * 0.42 + drift).b, texture(waves_tex, pos.zx * 0.37 - drift * 1.3).b);
	}
	vec3 out_col = mix(dry_col, wet_col, wet);

	// Seat ring set into each plateau.
	vec3 seat = pos.z > 0.0 ? seat_near : seat_far;
	float ring = seat_ring * (pos.z > 0.0 ? ring_near : ring_far);
	out_col = mix(out_col, seat * 0.55, seat_ring * 0.7);

	ALBEDO = clamp(out_col, 0.0, 1.0);
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(normalize(mix(dry_n, n, wet)), 0.0)).xyz);
	ROUGHNESS = mix(0.88, 0.40 + 0.25 * wide.a + moss * 0.3, wet * (1.0 - under * 0.5));
	SPECULAR = mix(0.25, 0.6, wet);
	AO = m.r;
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = seat * ring * 0.22
		+ (out_col + 0.03) * mix(lamp_color, lamp_color * lamp_color, 0.5) * m.a * lamp_level * 2.6
		+ lamp_color * lamp_color * m.a * lamp_level * 0.16
		+ vec3(0.35, 0.95, 0.85) * web * under * wet * 0.42 * (0.5 + 0.5 * m.r)
		+ mix(vec3(1.0, 0.62, 0.25), vec3(0.5, 1.0, 0.95), wet) * edge * 0.10 * flat_up;
}
