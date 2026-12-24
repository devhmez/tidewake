shader_type spatial;
// His cards. The back is navy enamel with a brass compass star, drawn from
// distances so it stays crisp in close-up and never shimmers far away.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform vec3 enamel : source_color = vec3(0.115, 0.225, 0.430);
uniform vec3 deep : source_color = vec3(0.045, 0.090, 0.200);
uniform vec3 brass : source_color = vec3(0.92, 0.72, 0.38);
uniform vec3 ivory : source_color = vec3(0.92, 0.86, 0.73);
instance uniform float fade = 0.0;      // 0 whole, 1 burnt away

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// Four-pointed star: negative inside. `fat` is the waist.
float star(vec2 p, float r, float fat) {
	p = abs(p);
	if (p.y > p.x) p = p.yx;
	vec2 n = normalize(vec2(fat, r - fat));
	return dot(p - vec2(r, 0.0), n);
}

float line(float d, float w, float aa) {
	return 1.0 - smoothstep(w - aa, w + aa, abs(d));
}

void fragment() {
	vec2 p = (UV - 0.5) * vec2(0.40, 0.58);
	float aa = max(length(fwidth(p)) * 0.6, 0.0004);
	float burn = noise(UV * 7.0) * 0.7 + noise(UV * 19.0) * 0.3;
	if (burn < fade * 1.15 - 0.05) discard;
	vec3 col;
	float metal = 0.0;
	float rough = 0.6;
	if (COLOR.r > 0.5) {
		vec2 q = abs(p) - vec2(0.200, 0.290) + 0.035;
		float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.035;      // 0 on the rim, negative inside
		float r = length(p);
		vec2 d = vec2(p.x + p.y, p.y - p.x) * 0.7071;
		float a = atan(p.y, p.x);
		// Engine-turned waves under the enamel.
		float waves = 0.5 + 0.5 * sin(r * 190.0 + sin(a * 16.0) * 1.6);
		col = mix(deep, enamel, 0.35 + 0.45 * smoothstep(0.34, 0.0, r) + 0.22 * waves);
		float s1 = star(p, 0.150, 0.026);
		float s2 = star(d, 0.098, 0.022);
		metal = max(smoothstep(aa, -aa, s1), smoothstep(aa, -aa, s2));
		// Each point is split into a bright and a dark facet.
		float facet = step(0.0, sin(a * 4.0 + 0.0001)) ;
		float dark = metal * mix(facet, 1.0 - facet, smoothstep(aa, -aa, s1)) * 0.55;
		metal = max(metal, line(r - 0.118, 0.0035, aa) * step(0.0, s1));
		metal = max(metal, line(r - 0.130, 0.0015, aa) * step(0.0, s1));
		metal = max(metal, 1.0 - smoothstep(0.017 - aa, 0.017 + aa, r));
		metal = max(metal, line(edge + 0.022, 0.0050, aa));
		metal = max(metal, line(edge + 0.036, 0.0016, aa));
		metal = max(metal, step(-0.0075, edge));
		vec2 c = abs(p) - vec2(0.140, 0.230);
		metal = max(metal, smoothstep(aa, -aa, star(c, 0.026, 0.006)));
		col = mix(col, brass * (1.0 - dark), metal);
		rough = mix(0.22, 0.34, metal);
	} else {
		col = ivory * (0.92 + 0.08 * noise(p * 60.0));
	}
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(FRONT_FACING ? NORMAL : -NORMAL, 0.0)).xyz);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 r3 = reflect(-v, n);
	float shine = pow(max(dot(r3, normalize(vec3(-0.6, 0.25, 0.75))), 0.0), 8.0);
	ALBEDO = col * mix(0.95, 0.5, metal);
	ROUGHNESS = rough;
	SPECULAR = 0.6;
	float ember = smoothstep(0.12, 0.0, burn - fade * 1.15 + 0.05) * step(0.001, fade);
	EMISSION = col * (metal * (0.16 + shine * 1.6) * vec3(1.0, 0.80, 0.55) + 0.05) + vec3(1.0, 0.62, 0.22) * ember * 2.2;
}
