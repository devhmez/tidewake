shader_type spatial;
// A real card on the table: printed face, engraved back, and an edge that burns
// away into light once the world has taken the card in.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, shadows_disabled;

uniform sampler2D face : source_color, filter_linear_mipmap_anisotropic, hint_default_white;
uniform vec3 seat : source_color = vec3(0.4, 0.94, 0.83);
instance uniform float burn = 0.0;   // 0 whole, 1 gone
instance uniform float heat = 0.0;   // 0..1 gold light rising through the print
instance uniform float fade = 1.0;   // plain fade for reduced motion

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// Distance to a rounded card outline, in card heights.
float outline(vec2 uv, float inset) {
	vec2 p = (uv - 0.5) * vec2(0.8806, 1.0);
	vec2 b = vec2(0.4403, 0.5) - inset - 0.045;
	vec2 q = abs(p) - b;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.045;
}

vec3 back(vec2 uv) {
	vec3 col = mix(vec3(0.030, 0.062, 0.145), vec3(0.055, 0.115, 0.23), 0.5 + 0.5 * sin((uv.x + uv.y) * 130.0) * 0.35);
	vec3 brass = vec3(0.79, 0.56, 0.24);
	vec2 p = (uv - 0.5) * vec2(0.8806, 1.0);
	float r = length(p);
	float a = atan(p.y, p.x);
	float px = fwidth(r) * 1.2;
	// Eight-pointed compass star, long points on the axes.
	float k = mod(a + PI / 8.0, PI / 4.0) - PI / 8.0;
	float long_arm = step(0.5, fract((floor((a + PI / 8.0) / (PI / 4.0)) + 8.0) * 0.5 + 0.25));
	float reach = mix(0.17, 0.30, 1.0 - long_arm);
	float star = reach * 0.24 / max(0.24 * cos(k) + abs(sin(k)), 0.001);
	col = mix(col, k > 0.0 ? brass * 1.15 : brass * 0.62, 1.0 - smoothstep(star - px, star + px, r));
	for (int i = 0; i < 2; i++) {
		float ring = abs(r - (i == 0 ? 0.325 : 0.345));
		col = mix(col, brass, 1.0 - smoothstep(0.0025, 0.0025 + px, ring));
	}
	float frame = abs(outline(uv, 0.035));
	return mix(col, brass, 1.0 - smoothstep(0.004, 0.004 + px, frame));
}

void fragment() {
	float edge = outline(UV, 0.0);
	if (edge > 0.0) {
		discard;
	}
	float grain = noise(UV * 7.0) * 0.6 + noise(UV * 19.0) * 0.4;
	// The burn closes in from the rim, so the picture is the last thing to go.
	float left = clamp(-edge * 2.4, 0.0, 1.0) * 0.55 + grain * 0.45;
	float cut = left - burn * 1.12;
	if (burn > 0.0 && cut < 0.0) {
		discard;
	}
	if (fade < 0.999 && fract(dot(floor(FRAGCOORD.xy), vec2(0.7548, 0.5698))) > fade) {
		discard;
	}
	vec3 col;
	vec2 uv = UV;
	if (FRONT_FACING) {
		col = texture(face, uv).rgb;
	} else {
		col = back(uv);
	}
	float rim = burn > 0.0 ? 1.0 - smoothstep(0.0, 0.13, cut) : 0.0;
	vec3 gold = vec3(1.0, 0.72, 0.30);
	ALBEDO = mix(col, vec3(0.05, 0.02, 0.01), rim * 0.8);
	ROUGHNESS = 0.62;
	SPECULAR = 0.25;
	// Print keeps some light of its own, so a card in shadow can still be read.
	EMISSION = col * 0.42 + gold * rim * 3.4 + mix(gold, seat, 0.35) * heat * (0.25 + 0.9 * dot(col, vec3(0.33)));
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
