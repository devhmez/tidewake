shader_type canvas_item;
// One engraved plaque: enamel or brass face, bevelled metal edge, hairline, soft shadow.
// The quad is `pad` larger than the plaque on every side so the shadow has room.
uniform vec2 size = vec2(200.0, 40.0);
uniform float pad = 14.0;
uniform float radius = 8.0;
// 0 round corners, 1 scooped corners like a screwed-on nameplate.
uniform float scoop = 1.0;
uniform float edge = 1.4;
uniform float inset = 0.0;
uniform vec4 fill_top : source_color = vec4(0.10, 0.18, 0.32, 1.0);
uniform vec4 fill_bottom : source_color = vec4(0.05, 0.10, 0.19, 1.0);
uniform vec4 edge_color : source_color = vec4(0.79, 0.59, 0.29, 1.0);
uniform float shadow = 0.45;
uniform vec4 glow_color : source_color = vec4(0.94, 0.81, 0.54, 1.0);
uniform float glow = 0.0;
uniform float lift = 0.0;
uniform float grain = 0.0;
uniform float pips = 0.0;
uniform float pips_on = 0.0;
uniform vec4 pip_color : source_color = vec4(0.38, 0.94, 0.83, 1.0);

float shape(vec2 p, vec2 h, float r) {
	vec2 q = abs(p) - h;
	float box = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
	if (scoop > 0.5) {
		return max(box, r - length(q));
	}
	vec2 k = q + r;
	return length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - r;
}

void fragment() {
	vec2 p = UV * (size + 2.0 * pad) - pad - size * 0.5;
	vec2 h = size * 0.5;
	float d = shape(p, h, radius);
	float aa = max(fwidth(d), 0.001);
	float v = clamp((p.y + h.y) / size.y, 0.0, 1.0);

	vec4 face = mix(fill_top, fill_bottom, v);
	// Engine-turned lines, barely there, so large faces are not flat.
	float turn = sin(length(p - vec2(0.0, h.y * 2.4)) * 1.15) * 0.5 + 0.5;
	face.rgb *= 1.0 + (turn - 0.5) * grain;
	face.rgb = mix(face.rgb, face.rgb * 1.28 + 0.02, lift);
	float sheen = exp(-pow((p.y + h.y - 3.0) / 3.0, 2.0)) * 0.10;
	face.rgb += sheen * face.a;

	// Metal catches light on the top edge and a moving-free glint near one end.
	float along = 0.5 + 0.5 * sin(p.x * 0.013 + 1.1);
	vec3 metal = edge_color.rgb * mix(1.24, 0.66, v) * mix(0.86, 1.2, along);

	float inside = 1.0 - smoothstep(-aa, aa, d) ;
	float rim = 1.0 - smoothstep(edge - aa, edge + aa, -d);
	vec4 c = mix(face, vec4(metal, edge_color.a), rim * edge_color.a);
	if (inset > 0.0) {
		float line = 1.0 - smoothstep(0.35, 0.35 + aa, abs(-d - edge - inset));
		c.rgb = mix(c.rgb, metal, line * 0.42 * edge_color.a);
		c.a = max(c.a, line * 0.42 * edge_color.a);
	}
	if (pips > 0.5) {
		// Health as a row of small inlays along the lower edge.
		float w = size.x - 2.0 * (radius + 5.0);
		float t = (p.x + w * 0.5) / w * pips;
		float cell = floor(t);
		float gap = 3.0 * pips / w;
		if (t > 0.0 && t < pips) {
			float f = fract(t);
			float seg = step(gap * 0.5, f) * step(f, 1.0 - gap * 0.5);
			float band = 1.0 - smoothstep(1.3 - aa, 1.3 + aa, abs(p.y - h.y + edge + 5.2));
			vec3 lit = cell < pips_on ? pip_color.rgb : vec3(0.23, 0.29, 0.40);
			c.rgb = mix(c.rgb, lit, seg * band);
		}
	}
	c.a *= inside;

	// Shadow and glow ignore the scoops, which would otherwise read as bright dots.
	vec2 k = abs(p) - h + radius * 0.5;
	float box = length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - radius * 0.5;
	vec2 ks = abs(p - vec2(0.0, 3.0)) - h + radius * 0.5;
	float sd = length(max(ks, 0.0)) + min(max(ks.x, ks.y), 0.0) - radius * 0.5;
	float notch = 1.0 - smoothstep(-2.0, 1.0, box);
	float sh = shadow * exp(-pow(max(sd, 0.0) / (pad * 0.42), 1.4)) * mix(1.0, 0.55, notch) * (1.0 - inside);
	float gl = glow * exp(-pow(max(box, 0.0) / (pad * 0.34), 1.2)) * mix(1.0, 0.25, notch) * (1.0 - inside);
	vec4 under = vec4(vec3(0.008, 0.016, 0.04), sh);
	under = mix(under, vec4(glow_color.rgb, 1.0), gl);
	float a = c.a + under.a * (1.0 - c.a);
	COLOR = vec4((c.rgb * c.a + under.rgb * under.a * (1.0 - c.a)) / max(a, 0.0001), a) * COLOR;
}
