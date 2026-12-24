shader_type canvas_item;
// Ivory card stock: laid fibres, a warm worn edge, a navy band and a brass inlay.
uniform vec2 size = vec2(236.0, 268.0);
uniform float pad = 18.0;
uniform float radius = 13.0;
uniform float band = 5.0;
uniform vec4 paper : source_color = vec4(0.957, 0.918, 0.824, 1.0);
uniform vec4 aged : source_color = vec4(0.862, 0.776, 0.607, 1.0);
uniform vec4 band_color : source_color = vec4(0.075, 0.13, 0.245, 1.0);
uniform vec4 metal : source_color = vec4(0.79, 0.59, 0.29, 1.0);
uniform vec4 ink : source_color = vec4(0.102, 0.129, 0.22, 1.0);
uniform vec4 glow_color : source_color = vec4(0.94, 0.81, 0.54, 1.0);
uniform float glow = 0.0;
uniform float shadow = 0.5;
uniform float rise = 0.0;
uniform float seed = 0.0;
// Spread view: a soft fold down the middle.
uniform float fold = 0.0;
// Card furniture, in pixels from the top left: a round enamel boss and a small key tab.
uniform vec3 boss = vec3(0.0);
uniform vec4 tab = vec4(0.0);

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0)), f.x), f.y);
}
float rounded(vec2 p, vec2 h, float r) {
	vec2 k = abs(p) - h + r;
	return length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - r;
}
float scooped(vec2 p, vec2 h, float r) {
	vec2 q = abs(p) - h;
	return max(length(max(q, 0.0)) + min(max(q.x, q.y), 0.0), r - length(q));
}

void fragment() {
	vec2 p = UV * (size + 2.0 * pad) - pad - size * 0.5;
	vec2 h = size * 0.5;
	float d = rounded(p, h, radius);
	float aa = max(fwidth(d), 0.001);
	vec2 s = p + seed * 37.0;
	float blotch = noise(s * 0.018) * 0.6 + noise(s * 0.05) * 0.4;
	float fibre = noise(s * vec2(0.09, 1.1)) * 0.5 + noise(s * vec2(0.9, 0.07)) * 0.5;
	float worn = smoothstep(-46.0, -2.0, d) * 0.55 + blotch * 0.26;
	vec3 c = mix(paper.rgb, aged.rgb, clamp(worn, 0.0, 0.85));
	c *= 0.972 + 0.05 * fibre;
	if (fold > 0.0) {
		float f = exp(-abs(p.x) / 26.0);
		c *= 1.0 - f * 0.34 * fold;
		c = mix(c, ink.rgb, (1.0 - smoothstep(0.3, 0.3 + aa, abs(p.x))) * 0.35 * fold);
	}
	// Scooped hairline frame printed in ink, inside the brass.
	float f1 = scooped(p, h - band - 5.0, 7.0);
	c = mix(c, ink.rgb, (1.0 - smoothstep(0.3, 0.3 + aa, abs(f1))) * 0.30);
	vec2 px = p + h;
	if (tab.z > 0.0) {
		float t = rounded(px - tab.xy - tab.zw * 0.5, tab.zw * 0.5, 5.0);
		float tv = clamp((px.y - tab.y) / tab.w, 0.0, 1.0);
		c = mix(c, mix(vec3(0.86, 0.78, 0.61), vec3(0.79, 0.69, 0.49), tv), 1.0 - smoothstep(-aa, aa, t));
		c = mix(c, vec3(0.54, 0.41, 0.20), (1.0 - smoothstep(0.5, 0.5 + aa, abs(t + 0.5))));
	}
	if (boss.z > 0.0) {
		float t = length(px - boss.xy) - boss.z;
		float tv = clamp((px.y - boss.y) / boss.z * 0.5 + 0.5, 0.0, 1.0);
		float under = length(px - boss.xy - vec2(0.0, 2.5)) - boss.z;
		c *= 1.0 - 0.34 * exp(-max(under, 0.0) / 3.0);
		vec3 enamel = mix(vec3(0.133, 0.227, 0.388), vec3(0.075, 0.133, 0.259), tv);
		enamel += 0.10 * smoothstep(-0.2, -0.9, (px.y - boss.y) / boss.z) * smoothstep(-2.0, -7.0, t);
		vec3 ringed = metal.rgb * mix(1.35, 0.7, tv);
		c = mix(c, mix(enamel, ringed, smoothstep(-2.2 - aa, -2.2 + aa, t)), 1.0 - smoothstep(-aa, aa, t));
	}
	float v = clamp((p.y + h.y) / size.y, 0.0, 1.0);
	vec3 brass = metal.rgb * mix(1.3, 0.72, v) * (0.9 + 0.25 * sin((p.x + p.y) * 0.021));
	vec3 navy = band_color.rgb * mix(1.25, 0.85, v);
	c = mix(c, brass, smoothstep(-band - 1.5 - aa, -band - 1.5 + aa, d));
	c = mix(c, navy, smoothstep(-band - aa, -band + aa, d));
	c = mix(c, brass, smoothstep(-1.2 - aa, -1.2 + aa, d));
	float inside = 1.0 - smoothstep(-aa, aa, d);

	float drop = mix(4.0, 11.0, rise);
	float sd = rounded(p - vec2(0.0, drop), h, radius);
	float sh = shadow * exp(-pow(max(sd, 0.0) / mix(6.0, 9.0, rise), 1.3));
	float gl = glow * exp(-pow(max(d, 0.0) / 6.5, 1.15));
	vec4 under = mix(vec4(0.008, 0.016, 0.04, sh), vec4(glow_color.rgb, 1.0), gl);
	float a = inside + under.a * (1.0 - inside);
	COLOR = vec4(mix(under.rgb, c, inside), a) * COLOR;
}
