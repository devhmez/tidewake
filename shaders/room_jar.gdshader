shader_type spatial;
// Bottled weather. The jar is one opaque skin; what is inside is a handful of samples
// along the view ray through a unit cylinder. INSTANCE_CUSTOM: kind, seed, tall / wide.
// Kinds: 0 thunderhead, 1 sunset, 2 fog, 3 aurora, 4 snow, 5 stars.
render_mode unshaded, shadows_disabled, cull_back;
#include "res://shaders/room_light.gdshaderinc"
uniform sampler2D noise_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float flare = 0.0;           // storms outside wake them
uniform float glow = 1.0;
varying vec3 at;
varying vec3 eye;
varying flat vec3 kind;
varying vec3 world;

void vertex() {
	kind = INSTANCE_CUSTOM.xyz;
	at = VERTEX;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Undo the instance scale: the jars are only ever moved and stretched.
	vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	eye = (CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz) / s;
}

float n2(vec2 p) {
	return texture(noise_tex, p).r;
}

vec4 inside(vec3 p, int k, float seed, float t) {
	float r = length(p.xz);
	float h = p.y;
	if (k == 0) {
		// A cumulus the size of a fist, flat underneath, raining.
		float n = n2(vec2(p.x * 0.20 + seed + t * 0.010, h * 0.42)) * 0.6 + n2(vec2(p.z * 0.23 - t * 0.012, h * 0.55 + seed)) * 0.6;
		float body = smoothstep(0.24, 0.36, h) * smoothstep(0.80, 0.52, h + r * 0.16);
		float d = smoothstep(0.40, 0.72, n * body * 1.25);
		float beat = max(sin(t * 0.9 + seed * 40.0), 0.0) * max(sin(t * 7.3 + seed * 11.0), 0.0);
		float spark = pow(beat, 8.0) + flare * 1.6;
		vec3 c = mix(vec3(0.05, 0.09, 0.19), vec3(0.34, 0.46, 0.66), smoothstep(0.30, 0.72, h + n * 0.15));
		c += vec3(0.75, 0.85, 1.6) * spark * smoothstep(0.62, 0.30, h) * (0.5 + n);
		float rain = smoothstep(0.62, 0.90, texture(noise_tex, vec2(p.x * 1.3 + p.z * 0.9 + seed, h * 0.25 + t * 0.10)).b) * step(h, 0.32) * step(0.05, h);
		return vec4(c * d + vec3(0.16, 0.28, 0.44) * rain * 0.8, max(d, rain * 0.25));
	}
	if (k == 1) {
		// The last ten minutes of a good day.
		vec3 c = mix(vec3(1.5, 0.62, 0.13), vec3(1.0, 0.22, 0.20), smoothstep(0.14, 0.40, h));
		c = mix(c, vec3(0.26, 0.10, 0.36), smoothstep(0.38, 0.72, h));
		float bank = smoothstep(0.50, 0.74, n2(vec2(p.x * 0.14 + seed + t * 0.004, h * 1.3 + p.z * 0.1)));
		c = mix(c, vec3(1.6, 0.85, 0.42), bank * smoothstep(0.75, 0.3, h) * 0.8);
		return vec4(c * 0.62, 0.30 * smoothstep(0.86, 0.66, h));
	}
	if (k == 2) {
		float n = n2(vec2(p.x * 0.16 + t * 0.008 + seed, h * 0.40 + p.z * 0.12)) * 0.6 + n2(vec2(p.z * 0.30 - t * 0.011, h * 0.7 + p.x * 0.2 + seed)) * 0.4;
		float d = smoothstep(0.36, 0.74, n + (0.45 - h) * 0.35) * smoothstep(0.86, 0.62, h);
		return vec4(mix(vec3(0.20, 0.27, 0.33), vec3(0.62, 0.70, 0.72), n) * d * 0.62, d * 0.55);
	}
	if (k == 3) {
		// A curl of aurora, hung like cloth.
		float bend = 0.42 * sin(p.z * 2.4 + t * 0.35 + seed * 9.0 + h * 1.6) + 0.18 * sin(p.z * 5.0 - t * 0.5);
		float d = exp(-abs(p.x - bend) * 6.5) * smoothstep(0.10, 0.26, h) * smoothstep(0.84, 0.40, h);
		d *= 0.62 + 0.75 * n2(vec2(p.z * 0.65 + t * 0.012, seed));
		vec3 c = mix(vec3(0.10, 1.35, 0.62), vec3(0.16, 0.62, 1.15), smoothstep(0.24, 0.50, h));
		c = mix(c, vec3(0.78, 0.22, 1.05), smoothstep(0.44, 0.74, h));
		return vec4(c * d * 1.55 + vec3(0.010, 0.030, 0.045), d * 0.5);
	}
	if (k == 4) {
		vec2 q = vec2(atan(p.x, p.z) * 0.32 + h * 0.25 + t * 0.018, h * 0.55 + t * 0.030 + r * 0.2);
		float flake = smoothstep(0.84, 0.93, texture(noise_tex, q * 0.62).b);
		float drift = smoothstep(0.17, 0.09, h + 0.05 * sin(p.x * 3.0 + seed) - 0.03 * p.z);
		return vec4(vec3(0.75, 0.88, 1.05) * (flake * 0.9 + drift * 0.62) + vec3(0.020, 0.040, 0.075), max(flake * 0.7, drift));
	}
	vec2 g = vec2(atan(p.x, p.z) * 2.4 + t * 0.03, h * 7.0) + floor(r * 3.0) * 3.7;
	vec2 id = floor(g);
	float a = fract(sin(dot(id, vec2(12.98, 78.23)) + seed) * 43758.5);
	float b = fract(a * 57.3);
	float dot_ = smoothstep(0.20, 0.02, length(fract(g) - vec2(0.3 + a * 0.4, 0.3 + b * 0.4))) * step(0.35, a);
	return vec4(vec3(1.35, 0.95, 0.42) * dot_ * (0.6 + 0.6 * sin(t * (1.0 + b * 2.0) + a * 30.0)) + mix(vec3(0.035, 0.022, 0.10), vec3(0.012, 0.012, 0.05), h), dot_ * 0.6);
}

void fragment() {
	int k = int(kind.x + 0.5);
	vec3 rd = normalize(at - eye);
	// Chord through the round body.
	float a = max(dot(rd.xz, rd.xz), 1e-4);
	float b = dot(at.xz, rd.xz);
	float run = clamp(-2.0 * b / a, 0.0, 2.2);
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize(CAMERA_POSITION_WORLD - world);
	float face = clamp(dot(n, v), 0.0, 1.0);
	vec3 sum = vec3(0.0);
	float keep = 1.0;
	for (int i = 0; i < 6; i++) {
		vec3 p = at + rd * run * (float(i) + 0.5) / 6.0;
		vec4 s = inside(p, k, kind.y, fire * 1.4 + kind.y * 50.0);
		sum += s.rgb * keep * 0.34;
		keep *= 1.0 - s.a * 0.62;
	}
	sum *= glow * (1.0 + flare * 2.2);
	// Behind the weather: the window or the wall, dimmed by old green glass.
	vec3 back = (c_left * step(world.x, -8.0) + c_right * step(8.0, world.x) + c_mid * step(abs(world.x), 5.0)) * 0.075 + c_fill * 0.05 + c_storm * 0.012;
	back *= vec3(0.75, 1.0, 0.92);
	vec3 col = back * keep * smoothstep(0.0, 0.5, face) + sum * smoothstep(0.02, 0.45, face);
	float rim = pow(1.0 - face, 2.6);
	vec3 r = reflect(-v, n);
	vec3 seen = room_mirror(world, r, 0.06);
	col += seen * (0.05 + 0.55 * rim) * 0.75;
	col += sum * rim * 0.5;
	// Thick foot and shoulder catch their own light.
	col *= 1.0 - 0.35 * smoothstep(0.05, 0.0, at.y);
	col += sum * 0.35 * smoothstep(0.08, 0.02, at.y);
	ALBEDO = col;
}
