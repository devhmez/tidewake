shader_type spatial;
// Soft camera-facing puffs from one small mesh: a dust burst, drifting dust, smoke
// and the halo round each lantern, which adds light instead of covering.
// UV corner, UV2.x seed, UV2.y job (0 burst, 0.5 drift, 1 smoke, 2 halo at VERTEX).
render_mode unshaded, blend_premul_alpha, cull_disabled, depth_draw_never, shadows_disabled;

uniform vec3 dust_color : source_color = vec3(0.96, 0.80, 0.55);
uniform vec3 burst_color : source_color = vec3(1.0, 0.91, 0.74);
uniform vec3 smoke_color : source_color = vec3(0.62, 0.68, 0.80);
uniform vec4 burst = vec4(0.0, 0.0, -1.0, 0.0); // x, z, age, strength
uniform float burst_from = 0.0;                 // starting radius
uniform vec3 chimney = vec3(0.0);
uniform float drift_level = 0.0;
uniform float clock = 0.0;
uniform float motion = 1.0;
uniform vec3 lamp_color : source_color = vec3(1.0, 0.72, 0.38);
uniform float lamp_level = 0.0;

varying float alpha;
varying float halo;
varying vec3 tint;

void vertex() {
	float s = UV2.x;
	float job = UV2.y;
	vec3 at = vec3(0.0);
	float size = 0.0;
	alpha = 0.0;
	halo = 0.0;
	tint = dust_color;
	if (job < 0.25) {
		float t = clamp(burst.z / (0.55 + 0.35 * fract(s * 7.3)), 0.0, 1.0);
		if (burst.z >= 0.0 && t < 1.0) {
			float a = s * 6.2832 * 3.0;
			float r = burst_from + (0.10 + 0.55 * sqrt(t)) * (0.6 + 0.6 * fract(s * 5.1)) * burst.w;
			at = vec3(burst.x + cos(a) * r, 0.20 + 0.24 * t * (1.0 - 0.4 * t) * fract(s * 3.7 + 0.3), burst.y + sin(a) * r);
			size = mix(0.05, 0.24, sqrt(t)) * (0.7 + 0.5 * burst.w) * (0.7 + 0.6 * fract(s * 9.7));
			alpha = pow(1.0 - t, 1.5) * 0.92 * min(burst.w * 1.4, 1.0);
			tint = burst_color;
		}
	} else if (job < 0.75) {
		float t = fract(clock * 0.045 + s);
		float lane = fract(s * 13.7) * 2.0 - 1.0;
		float half_x = 1.9 * sqrt(max(1.0 - lane * lane * 0.8, 0.0));
		at = vec3(mix(-half_x, half_x, t), 0.10 + 0.05 * sin(clock * 0.7 + s * 30.0), lane * 2.3 + 0.12 * sin(clock * 0.4 + s * 20.0));
		size = 0.24 + 0.14 * fract(s * 5.0);
		alpha = drift_level * sin(t * 3.1416) * 0.16 * motion;
	} else if (job > 1.5) {
		at = VERTEX + normalize(INV_VIEW_MATRIX[2].xyz) * 0.14; // in front of its own lantern
		halo = 1.0;
		size = 0.26;
		alpha = lamp_level * 0.95 * (1.0 + sin(clock * 5.0 + s * 50.0) * 0.05 * motion);
		tint = lamp_color;
	} else {
		float t = fract(clock * 0.105 + s);
		at = chimney + vec3(0.13 * t * t + 0.030 * sin(clock * 0.8 + t * 6.0) * t * motion, 0.62 * t, 0.02 * cos(clock * 0.6 + t * 5.0) * t);
		size = mix(0.030, 0.115, t);
		alpha = smoothstep(0.0, 0.10, t) * (1.0 - t) * (1.0 - t) * 0.55 * step(0.01, chimney.y);
		tint = smoke_color;
	}
	if (alpha < 0.004) {
		size = 0.0;
	}
	vec3 right = normalize(INV_VIEW_MATRIX[0].xyz);
	vec3 up = normalize(INV_VIEW_MATRIX[1].xyz);
	vec2 c = (UV - 0.5) * 2.0;
	float turn = s * 40.0 + clock * 0.2;
	c = vec2(c.x * cos(turn) - c.y * sin(turn), c.x * sin(turn) + c.y * cos(turn));
	VERTEX = at + (right * c.x + up * c.y) * size;
}

void fragment() {
	vec2 c = (UV - 0.5) * 2.0;
	float r = length(c);
	float lump = 0.85 + 0.15 * sin(atan(c.y, c.x) * 3.0);
	float glow = max(1.0 - r, 0.0);
	float a = alpha * mix(smoothstep(1.0, 0.25, r / lump), glow * glow, halo);
	float core = pow(glow, 9.0) * alpha * halo; // the flame itself stays crisp
	ALBEDO = tint * a + mix(tint, vec3(1.0), 0.6) * core;
	ALPHA = a * mix(1.0, 0.25, halo);
}
