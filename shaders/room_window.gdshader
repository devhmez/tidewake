shader_type spatial;
// The three tall windows. Each pixel looks out along its own view ray onto a painted
// night: sky, moon, clouds, sea and the gallery rail, so everything slides past the
// glazing bars as the camera moves. Rain runs down the inside of this one surface.
render_mode unshaded, shadows_disabled, cull_disabled;
#include "res://shaders/room_light.gdshaderinc"
uniform sampler2D noise_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float wet = 0.0;
uniform float gale = 0.0;            // clock of clouds and swell; runs faster in the wet
uniform float rain = 0.0;            // clock of falling water
uniform float flash = 0.0;           // sheet lightning
uniform float bolt = 0.0;
uniform vec2 strike = vec2(-0.45, 3.0);   // where it is, and a seed
uniform float gloom = 0.0;           // clouds a storm card drags in, wet or not
uniform float sun = 0.0;
uniform float dusk = 1.0;            // overall level of the night outside
uniform vec4 streaks[5];             // falling stars: angle, height, length, light
uniform float star = 0.0;
uniform bool lite = false;
varying vec3 world;

const float FAR = 70.0;
const float HORIZON = -4.0;
const vec2 MOON = vec2(0.412, 0.175);
const vec2 SUN = vec2(0.405, 0.050);

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hash1(float n) {
	return fract(sin(n * 91.3458) * 47453.5453);
}

vec2 hash2(vec2 p) {
	return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453);
}

float cloud(vec2 p) {
	vec2 q = vec2(p.x * 0.34, p.y * 0.95);
	float a = texture(noise_tex, q + vec2(gale * 0.016, 0.0)).r;
	float b = texture(noise_tex, q * 2.3 + vec2(gale * 0.031, a * 0.10)).r;
	return a * 0.70 + b * 0.30;
}

// Swell seen as rows of long rollers, each a little nearer. Returns crest height.
float ridge(float th, float k, float speed, float seed) {
	float x = th * k + gale * speed + seed;
	float w = texture(noise_tex, vec2(x * 0.045, seed * 0.37)).r;
	float s = sin(x + w * 2.4);
	// Broad troughs, narrower crests.
	return (s + 0.28 * sin(2.0 * x + w * 4.8 + 1.4)) * (0.45 + 0.75 * w) + 0.18 * sin(x * 3.7 + seed);
}

vec3 sky(vec2 b) {
	float e = max(b.y, 0.0);
	// Dry: indigo, a little light left along the horizon.
	vec3 c = mix(vec3(0.030, 0.070, 0.165), vec3(0.012, 0.024, 0.085), smoothstep(0.0, 0.10, e));
	c = mix(c, vec3(0.0055, 0.0095, 0.043), smoothstep(0.06, 0.30, e));
	float md = length((b - MOON) * vec2(1.0, 1.0));
	float shroud = max(wet, gloom);
	float clear = 1.0 - smoothstep(0.15, 0.80, shroud);
	vec3 moon = vec3(0.0);
	float glow = exp(-md * 7.0) * 0.17 + exp(-max(md - 0.05, 0.0) * 34.0) * 0.30;
	c += vec3(0.42, 0.56, 1.0) * glow * mix(0.30, 1.0, clear);
	if (clear > 0.01) {
		// Stars: soft dots, a few large and slow to twinkle.
		vec2 g = b * vec2(26.0, 26.0);
		vec2 id = floor(g);
		vec2 h = hash2(id);
		vec2 d = (fract(g) - 0.18 - h * 0.64) / 26.0;
		float big = step(0.93, h.x) + 0.40 * step(0.62, h.y);
		float px = max(fwidth(b.y), 0.0004);
		float rad = max(px * 0.95, 0.0010 * (0.55 + big));
		float dot_ = smoothstep(rad * 1.6, 0.0, length(d));
		float cross_ = step(0.965, h.x) * smoothstep(rad * 4.5, 0.0, abs(d.x) + abs(d.y)) * smoothstep(rad * 0.6, 0.0, min(abs(d.x), abs(d.y)));
		float twinkle = 0.72 + 0.28 * sin(clock * (0.7 + h.y * 1.9) + h.x * 40.0);
		c += vec3(0.80, 0.88, 1.0) * (dot_ + cross_ * 0.35) * (0.10 + 0.95 * big) * twinkle * smoothstep(0.05, 0.14, e) * smoothstep(0.05, 0.13, md) * clear * 0.85;
		// Moon: warm ivory, mottled, edge-darkened.
		float edge = smoothstep(0.0535 + px, 0.0535 - px, md);
		vec2 q = (b - MOON) / 0.0535;
		float mare = textureLod(noise_tex, q * 0.085 + vec2(0.31, 0.12), 2.0).r;
		float mare2 = textureLod(noise_tex, q * 0.21 + vec2(0.7, 0.5), 1.0).r;
		moon = mix(vec3(1.02, 0.90, 0.66), vec3(0.36, 0.40, 0.52), smoothstep(0.42, 0.80, mare) * 0.62 + smoothstep(0.50, 0.95, mare2) * 0.26);
		moon *= (0.52 + 0.48 * sqrt(max(1.0 - dot(q, q), 0.0))) * 1.02;
		c = mix(c, moon, edge * clear);
		// A few long combed clouds, silvered near the moon.
		float wisp = texture(noise_tex, vec2(b.x * 0.33 + gale * 0.0016, b.y * 2.6 + b.x * 0.35)).r * 0.7 + texture(noise_tex, vec2(b.x * 0.9 + gale * 0.002, b.y * 6.0)).r * 0.3;
		wisp = smoothstep(0.60, 0.86, wisp) * smoothstep(0.012, 0.05, e) * smoothstep(0.42, 0.16, e);
		c = mix(c, vec3(0.030, 0.048, 0.110) + vec3(0.50, 0.60, 0.85) * exp(-md * 9.0) * 0.75, wisp * 0.62 * clear);
	}
	if (shroud > 0.01) {
		float n = cloud(b);
		// Lit from where the moon hides.
		float n2 = cloud(b + vec2(clamp((MOON.x - b.x) * 3.0, -1.0, 1.0) * 0.05, 0.04));
		float cover = smoothstep(0.80 - shroud * 0.78, 1.02 - shroud * 0.72, n + e * 0.10);
		float roll = smoothstep(-0.16, 0.20, n - n2);
		vec3 dark = mix(vec3(0.020, 0.050, 0.064), vec3(0.008, 0.021, 0.036), smoothstep(0.0, 0.28, e));
		vec3 light = mix(vec3(0.074, 0.150, 0.168), vec3(0.036, 0.078, 0.104), smoothstep(0.0, 0.32, e));
		vec3 cl = mix(dark, light, clamp(roll * (0.55 + 0.7 * exp(-md * 4.5)) + smoothstep(0.55, 0.95, n) * 0.25, 0.0, 1.0));
		cl = mix(cl, cl * vec3(0.62, 0.70, 1.15), gloom * 0.8);
		c = mix(c, cl, cover);
		// Lightning lives inside the cloud and shows its folds.
		float far_ = abs(b.x - strike.x);
		float sheet = exp(-far_ * far_ * 5.0) * (0.35 + 1.5 * n * n) + 0.16;
		c += vec3(0.27, 0.48, 1.0) * flash * sheet * (0.16 + 0.95 * roll) * 1.05;
		if (bolt > 0.01) {
			float jag = 0.0;
			float y = b.y * 9.0 + strike.y;
			jag += (texture(noise_tex, vec2(y * 0.12, strike.y * 0.31)).r - 0.5) * 0.11;
			jag += (texture(noise_tex, vec2(y * 0.55, strike.y * 0.17)).r - 0.5) * 0.030;
			float d = abs(b.x - strike.x - jag);
			float arm = abs(b.x - strike.x - jag - (0.24 - b.y) * 0.55 - (texture(noise_tex, vec2(y * 0.4, 0.4)).r - 0.5) * 0.05);
			float body = smoothstep(0.0036, 0.0008, d) + exp(-d * 60.0) * 0.30;
			body += (smoothstep(0.0022, 0.0004, arm) + exp(-arm * 90.0) * 0.12) * smoothstep(0.24, 0.20, b.y) * smoothstep(0.06, 0.14, b.y);
			c += vec3(0.75, 0.86, 1.0) * body * bolt * 7.0 * smoothstep(0.62, 0.40, b.y);
		}
	}
	if (sun > 0.001) {
		vec2 q = b - SUN;
		float d = length(q * vec2(1.0, 1.15));
		vec3 day = mix(vec3(1.55, 0.50, 0.10), vec3(0.78, 0.17, 0.095), smoothstep(0.0, 0.17, e));
		day = mix(day, vec3(0.17, 0.055, 0.14), smoothstep(0.10, 0.42, e));
		float n = cloud(vec2(b.x, b.y * 1.6));
		day = mix(day, vec3(2.1, 0.72, 0.20), smoothstep(0.58, 0.80, n) * smoothstep(0.50, 0.05, e) * 0.55);
		day = mix(day, vec3(0.42, 0.13, 0.20), smoothstep(0.46, 0.22, n) * smoothstep(0.03, 0.16, e) * 0.6);
		day += vec3(2.4, 0.95, 0.22) * exp(-d * 6.5) + vec3(8.0, 4.6, 1.5) * smoothstep(0.072, 0.064, d);
		// Rays fan out of the low sun.
		float ang = atan(q.y, q.x);
		float ray = texture(noise_tex, vec2(ang * 0.55 + clock * 0.004, 0.13)).r * texture(noise_tex, vec2(ang * 1.3 - clock * 0.006, 0.61)).r;
		day += vec3(1.9, 0.85, 0.28) * smoothstep(0.22, 0.62, ray) * exp(-d * 2.6) * 0.9;
		c = mix(c, day, sun);
	}
	return c;
}

vec3 star_light(vec2 b, bool wetly) {
	vec3 c = vec3(0.0);
	for (int i = 0; i < 5; i++) {
		vec4 s = streaks[i];
		if (s.w < 0.002) {
			continue;
		}
		if (wetly) {
			float d = abs(b.x - s.x + 0.10);
			c += vec3(1.0, 0.80, 0.46) * exp(-d * 16.0) * s.w;
			continue;
		}
		// Heads run to the right and fall a little; the tail thins out behind.
		vec2 dir = normalize(vec2(1.0, s.y < 0.10 ? -0.03 : -0.20 - 0.05 * float(i % 3)));
		for (int j = 0; j < 3; j++) {
			float f = float(j);
			vec2 at = s.xy - vec2(0.17 * f + 0.05 * f * float(i % 2), (0.047 * f - 0.115 * step(1.5, f)) * (s.y < 0.10 ? 0.35 : 1.0));
			float size = 1.0 - 0.32 * f;
			vec2 q = b - at;
			float along = dot(q, dir);
			float off = abs(q.x * -dir.y + q.y * dir.x);
			float back = clamp(-along / (s.z * size), 0.0, 1.0);
			float behind = step(along, 0.0);
			float wide = mix(0.0085, 0.0014, sqrt(back)) * size;
			float tail = smoothstep(wide * 1.2, wide * 0.2, off) * pow(1.0 - back, 1.5) + exp(-off * 60.0) * pow(1.0 - back, 2.0) * 0.34 * size;
			float r = length(q);
			float head = exp(-r * 70.0) * 1.8 + smoothstep(0.0115, 0.0065, r / size) * 2.6;
			c += (mix(vec3(1.0, 0.95, 0.80), vec3(1.0, 0.52, 0.13), sqrt(back)) * tail * behind * 2.2 + vec3(1.0, 0.92, 0.72) * head * 2.2) * s.w * size;
		}
	}
	return c;
}

vec3 sea(vec2 b) {
	float down = max(-b.y, 0.0);
	float heave = max(wet, gloom * 0.75);             // a storm card stirs even a calm sea
	float d = 0.10 / (down + 0.010);
	float px = max(fwidth(b.y), 0.0005);
	vec3 deep = mix(vec3(0.0035, 0.0115, 0.030), vec3(0.006, 0.030, 0.038), wet);
	vec3 farc = mix(vec3(0.020, 0.052, 0.125), vec3(0.040, 0.092, 0.108), wet);
	farc = mix(farc, vec3(0.72, 0.23, 0.075), sun);
	deep = mix(deep, vec3(0.085, 0.025, 0.035), sun);
	vec3 c = mix(farc, deep, smoothstep(0.0, 0.11, down));
	float aim = mix(MOON.x, SUN.x, step(0.02, sun));
	vec3 beam = mix(vec3(0.72, 0.80, 1.0) * mix(1.0, 0.05, smoothstep(0.1, 0.8, max(wet, gloom))), vec3(4.2, 2.0, 0.62), sun);
	// The path of light: flat dashes in rows, small at the horizon and broad close by.
	float reach = down + 0.0075;
	float v = log2(reach) * 15.0;
	float row = floor(v);
	float crowd = clamp(px * 22.0 / reach, 0.0, 1.0);      // rows too fine to draw melt together
	float away = (b.x - aim) / reach;
	float n1 = texture(noise_tex, vec2(away * 0.062 + hash1(row) * 7.0 + gale * 0.0035 * (0.5 + hash1(row + 4.0)), row * 0.1373 + gale * 0.0009)).r;
	float n2 = texture(noise_tex, vec2(away * 0.170 - gale * 0.006, row * 0.317)).r;
	float swell = texture(noise_tex, vec2(away * 0.010, log2(reach) * 0.35 + gale * 0.004)).r;
	float path = exp(-pow((b.x - aim) / (0.030 + down * 0.62), 2.0));
	float wide = exp(-pow((b.x - aim) / 0.42, 2.0));
	float need = 0.93 - 0.52 * path - 0.10 * wide;
	float dash = smoothstep(need - 0.05, need + 0.07, n1 * 0.62 + n2 * 0.38) * smoothstep(0.52, 0.24, abs(fract(v) - 0.5));
	float glint = mix(dash, path * 0.42 + wide * 0.03, crowd);
	c *= 0.72 + 0.6 * swell;
	c += beam * (path * 0.10 + glint * mix(1.10, 0.55, smoothstep(0.03, 0.16, down))) * smoothstep(0.0, 0.004, down);
	c += beam * exp(-down * 60.0) * wide * 0.10;
	c += star_light(b, true) * (0.05 + 1.3 * glint) * 0.9;
	c += vec3(0.34, 0.50, 0.95) * flash * exp(-abs(b.x - strike.x) * 2.2) * (0.10 + 1.2 * glint);
	if (heave > 0.02) {
		// Heaving rows, farthest first so the near ones cover them.
		vec3 back = c;
		for (int i = 0; i < 5; i++) {
			float f = float(i);
			float base = -0.004 - 0.0115 * f - 0.0062 * f * f;
			float amp = (0.0042 + 0.0046 * f) * heave;
			float h = ridge(b.x, 19.0 - f * 2.6, (i % 2 == 0 ? 0.30 : -0.24) * (1.0 + 0.10 * f), f * 7.31) * amp + base;
			h += sin(gale * (0.23 + 0.03 * f) + f * 1.9 + b.x * 2.0) * amp * 0.55;
			float in_ = smoothstep(-px, px, h - b.y);
			float below = h - b.y;
			vec3 body = mix(vec3(0.030, 0.085, 0.098), vec3(0.0055, 0.022, 0.032), smoothstep(0.0, 0.016 + 0.006 * f, below));
			body *= 1.12 - 0.13 * f;
			// Foam lies along the crest and trails in flat threads down the back.
			float torn = texture(noise_tex, vec2(b.x * (2.6 - f * 0.30) + gale * 0.010, below * (30.0 - f * 3.5) + f * 0.3)).g;
			float foam = smoothstep(0.0040 + 0.0012 * f, 0.0006, below) * smoothstep(0.30, 0.85, texture(noise_tex, vec2(b.x * 2.1 + f * 0.17 + gale * 0.012, 0.31)).r);
			foam += smoothstep(0.78, 1.0, torn) * smoothstep(0.034, 0.004, below) * 0.30;
			body += vec3(0.30, 0.45, 0.46) * foam * 0.60;
			body += vec3(0.40, 0.58, 1.0) * flash * exp(-abs(b.x - strike.x) * 2.0) * (0.16 + foam * 1.3);
			body = mix(body, body * vec3(1.0) + vec3(1.5, 0.52, 0.14) * (0.16 + foam), sun);
			back = mix(back, body, in_);
		}
		back *= mix(vec3(1.0), vec3(0.50, 0.62, 1.05), gloom * (1.0 - wet * 0.6));
		c = mix(c, back, smoothstep(0.02, 0.35, heave));
	}
	return c;
}

vec3 outside(vec2 b) {
	float px = max(fwidth(b.y), 0.0005);
	// Far skerries, and one other keeper's light a long way off.
	float rock = 0.013 * smoothstep(0.075, 0.0, abs(b.x + 0.44)) + 0.024 * smoothstep(0.016, 0.004, abs(b.x + 0.452)) + 0.007 * smoothstep(0.05, 0.0, abs(b.x - 0.13));
	rock *= 0.75 + 0.5 * texture(noise_tex, vec2(b.x * 5.0, 0.2)).r;
	float lift = wet * 0.004 * sin(gale * 0.23 + b.x * 2.0);
	vec3 c = mix(sea(b - vec2(0.0, lift)), sky(b), smoothstep(-px, px, b.y - lift));
	float land = smoothstep(px, -px, b.y - rock) * smoothstep(-px, px, b.y - lift);
	vec3 rock_c = mix(vec3(0.010, 0.017, 0.040), vec3(0.018, 0.040, 0.050), wet);
	c = mix(c, mix(rock_c, vec3(0.42, 0.13, 0.10), sun), land);
	vec2 q = b - vec2(-0.452, 0.027);
	float turn = pow(0.5 + 0.5 * sin(clock * 0.9), 12.0);
	c += vec3(1.0, 0.72, 0.36) * (smoothstep(0.0030, 0.0010, length(q)) * (0.8 + 2.2 * turn) + exp(-length(q) * 90.0) * 0.55 * turn) * (1.0 - sun);
	c += star_light(b, false) * smoothstep(-0.004, 0.02, b.y);
	return c;
}

// Water on the pane: a bend for the view and a bright rim. Sizes are in wall units.
vec3 beads(vec2 p, float size, float seed) {
	vec2 g = p / size;
	vec2 id = floor(g);
	vec2 h = hash2(id + seed);
	float life = fract(h.x * 7.0 + rain * (0.03 + 0.05 * h.y));
	float r = (0.12 + 0.24 * h.y * h.y) * smoothstep(0.0, 0.12, life) * smoothstep(1.0, 0.8, life) * step(h.x, 0.25 + 0.75 * wet);
	vec2 d = fract(g) - 0.5 - (h - 0.5) * 0.45;
	d.y *= 0.86;
	float m = smoothstep(r, r * 0.45, length(d));
	return vec3(d / max(r, 0.01) * m, m);
}

vec3 runner(vec2 p, vec2 size, float speed, float seed) {
	float col = floor(p.x / size.x);
	float hc = hash1(col + seed);
	if (hc > 0.30 + 0.62 * wet) {
		return vec3(0.0);
	}
	// Water sticks, then lets go: time is eased inside each column.
	float t = rain * speed * (0.6 + 0.8 * hc) + hc * 17.0;
	t += sin(t * 2.1 + hc * 9.0) * 0.42;
	float y = p.y / size.y + t;
	float row = floor(y);
	vec2 h = hash2(vec2(col, row) + seed);
	float bend = (sin(p.y * 1.3 + hc * 30.0) * 0.12 + sin(p.y * 3.1 + hc * 11.0) * 0.05);
	vec2 d = vec2(fract(p.x / size.x) - 0.5 - (hc - 0.5) * 0.4 - bend, fract(y) - 0.18) * size;
	float r = size.x * (0.13 + 0.10 * h.x);
	float head = smoothstep(r, r * 0.35, length(d * vec2(1.0, d.y > 0.0 ? 0.55 : 0.95)));
	// The track it leaves, narrowing upward and breaking into beads.
	float up = d.y / size.y;
	float track = smoothstep(r * 0.55, r * 0.10, abs(d.x)) * step(0.0, d.y) * smoothstep(0.78, 0.0, up);
	float broken = smoothstep(0.25, 0.75, texture(noise_tex, vec2(col * 0.37, p.y * 0.42)).b + 0.35 - up);
	track *= mix(broken, 1.0, 0.35);
	vec2 bend_ = d / max(r, 0.01) * head + vec2(d.x / (r * 0.6), 0.0) * track * 0.35;
	return vec3(bend_, max(head, track * 0.55));
}

void fragment() {
	int k = int(COLOR.r * 2.0 + 0.5);
	vec2 p = vec2(UV.x, world.y);
	vec3 rd = normalize(world - CAMERA_POSITION_WORLD);
	float t;
	vec2 hit = room_hit(world, rd, FAR, t);
	vec2 b = vec2(hit.x, (hit.y - HORIZON) / FAR);
	// Old glass is never flat.
	b += vec2(sin(p.y * 0.9 + sin(p.x * 0.7 + float(k)) * 1.6), sin(p.x * 1.1 + sin(p.y * 0.6 + float(k) * 2.0) * 1.7)) * vec2(0.0016, 0.0011);
	vec3 w = vec3(0.0);
	float edge = WIN[k].y - length(vec2(p.x, max(p.y - WIN[k].z, 0.0)));
	edge = min(edge, p.y - SILL);
	if (wet > 0.01) {
		vec2 q = p + vec2(float(k) * 41.0, 0.0);
		if (!lite) {
			w += beads(q, 0.42, 3.0) * 0.8;
			w += beads(q * 1.0 + 9.1, 0.27, 8.0) * 0.6;
		}
		w += runner(q, vec2(0.92, 5.4), 0.20, 1.0);
		w += runner(q + 0.41, vec2(0.62, 4.1), 0.15, 5.0) * 0.85;
		w *= smoothstep(0.0, 0.35, wet);
		b.x += (texture(noise_tex, vec2(p.x * 0.085 + float(k), p.y * 0.030 + rain * 0.045)).r - 0.5) * 0.020 * wet;
		b += vec2(-w.x, -w.y) * vec2(0.040, 0.048);
	}
	vec3 c = outside(b);
	// Gallery rail just outside: posts, two bars and small round caps.
	vec2 g = room_hit(world, rd, 32.0, t);
	g += w.xy * -0.05;
	float px = fwidth(world.y) * 1.2;
	float post = (fract(g.x / 0.118 + 0.5) - 0.5) * 0.118 * 32.0;
	float rail = smoothstep(px, -px, abs(g.y + 2.15) - 0.15);
	rail = max(rail, smoothstep(px, -px, abs(g.y + 3.55) - 0.07));
	rail = max(rail, smoothstep(px, -px, abs(post) - 0.085) * step(g.y, -2.1));
	rail = max(rail, smoothstep(px, -px, length(vec2(post, g.y + 1.86)) - 0.21));
	float top_ = smoothstep(-0.05, 0.10, g.y + 2.15) * step(g.y, -1.9) + smoothstep(0.02, 0.16, length(vec2(post, g.y + 1.86)) - 0.05) * step(-1.95, g.y);
	float toward = exp(-abs(g.x - MOON.x) * 2.2);
	vec3 iron = mix(vec3(0.006, 0.010, 0.022), vec3(0.010, 0.022, 0.028), wet);
	iron += (vec3(0.20, 0.27, 0.46) * toward * (1.0 - wet * 0.55) + vec3(0.5, 0.65, 1.0) * flash * 0.7 + vec3(3.0, 1.2, 0.3) * sun * toward) * clamp(top_, 0.0, 1.0) * 0.55;
	iron += star_light(vec2(g.x, 0.0), true) * clamp(top_, 0.0, 1.0) * 0.5;
	c = mix(c, iron, rail);
	if (wet > 0.01 && !lite) {
		// Rain in the air, blown across.
		vec2 s = vec2(hit.x * 13.0 + b.y * 2.2, b.y * 1.1 + rain * 1.25);
		float fall = smoothstep(0.80, 1.0, texture(noise_tex, s).b) * 0.6 + smoothstep(0.83, 1.0, texture(noise_tex, s * vec2(1.9, 1.6) + 0.3).b) * 0.4;
		c += (vec3(0.055, 0.105, 0.120) + vec3(0.4, 0.55, 0.9) * flash + vec3(0.9, 0.4, 0.12) * sun) * fall * wet * 0.55;
	}
	// Bright lip on every drop, warm room light in the lower edge.
	c += (vec3(0.14, 0.25, 0.28) + vec3(0.5, 0.65, 1.0) * flash) * w.z * smoothstep(0.15, 0.9, w.y * 0.8 + 0.35) * 0.42;
	c += c_storm * w.z * smoothstep(0.2, 0.95, -w.y) * 0.035;
	// Breath on the cold glass, and soot in the corners.
	float mist = smoothstep(1.7, 0.0, edge + texture(noise_tex, p * 0.10).r * 0.9) * wet;
	c = mix(c, vec3(0.045, 0.085, 0.095) + c_storm * 0.012 + vec3(0.25, 0.36, 0.60) * flash, mist * 0.55 * (1.0 - w.z));
	c *= 0.62 + 0.38 * smoothstep(0.0, 0.75, edge);
	ALBEDO = c * dusk;
}
