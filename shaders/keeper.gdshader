shader_type spatial;
// The rival keeper: painted resin at five times crew scale. A height map gives
// knit, weave and barbs; vertex colour tags the material (R brass, G wool and
// feather, B lamp and catch lights). He never glows brighter than the board:
// `presence` sets how far he steps out of the dark.
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D mask_tex : hint_default_black, filter_linear_mipmap_anisotropic; // R occlusion, G roughness, B fine height
uniform vec3 lamp_color : source_color = vec3(1.0, 0.70, 0.34);
uniform vec3 hearth : source_color = vec3(1.0, 0.62, 0.34);     // warm bounce off the lit table
uniform vec3 moon : source_color = vec3(0.45, 0.66, 1.0);       // cool edge from the window side
uniform float relief = 0.010;
uniform float presence = 1.0;
uniform float badge = 1.0;
uniform bool lite = false;

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Surface-gradient bump: needs no tangents and works at any scale.
vec3 bump(vec3 n, vec3 pos, vec2 uv, float h0, float height) {
	vec3 px = dFdx(pos);
	vec3 py = dFdy(pos);
	vec2 tx = dFdx(uv);
	vec2 ty = dFdy(uv);
	float det = tx.x * ty.y - tx.y * ty.x;
	if (abs(det) < 1e-14) {
		return n;
	}
	vec3 pu = (px * ty.y - py * tx.y) / det;
	vec3 pv = (py * tx.x - px * ty.x) / det;
	float e = max(1.0 / 2048.0, 0.7 * max(length(tx), length(ty)));
	float hu = (textureLod(mask_tex, uv + vec2(e, 0.0), 0.0).b - h0) / e * height;
	float hv = (textureLod(mask_tex, uv + vec2(0.0, e), 0.0).b - h0) / e * height;
	vec3 r1 = cross(pv, n);
	vec3 r2 = cross(n, pu);
	float d = dot(pu, r1);
	return normalize(abs(d) * n - sign(d) * (hu * r1 + hv * r2));
}

void fragment() {
	vec3 col = texture(albedo_tex, UV).rgb;
	vec3 m = texture(mask_tex, UV).rgb;
	float metal = step(0.5, COLOR.r);
	float fuzz = COLOR.g;
	float lit = step(0.8, COLOR.b);
	float spark = step(0.3, COLOR.b) * (1.0 - lit);
	if (!lite) {
		NORMAL = bump(NORMAL, VERTEX, UV, textureLod(mask_tex, UV, 0.0).b, relief);
	}
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float fres = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0);

	ALBEDO = col * mix(1.0, 0.45, metal) * presence;
	ROUGHNESS = clamp(m.g, 0.05, 1.0);
	SPECULAR = mix(mix(0.5, 0.2, fuzz), 0.8, metal);
	AO = m.r;
	AO_LIGHT_AFFECT = 0.45;

	// Light from the table washes up his front and dies away toward the hat.
	float low = smoothstep(9.0, -1.5, world.y);
	vec3 e = col * hearth * (0.03 + 0.17 * low * clamp(0.35 - n.y * 0.75 + n.z * 0.35, 0.0, 1.0)) * m.r;
	// Down and wool catch light at the edges; oilskin takes a thin cool line.
	e += mix(col * 0.55, moon * 0.30, 0.35) * fuzz * fres * 0.8 * m.r;
	e += moon * fres * (1.0 - fuzz) * (0.10 + smoothstep(-0.2, 0.8, n.x + n.y * 0.5) * 0.32) * m.r;
	// Brass has nothing to mirror in a dark room, so it mirrors an imagined one.
	vec3 r = reflect(-v, n);
	vec3 room = vec3(1.0, 0.78, 0.52) * (pow(max(dot(r, normalize(vec3(-0.6, 0.15, 0.75))), 0.0), 9.0) * 1.5 + 0.20 * smoothstep(0.2, -0.7, r.y));
	room += moon * smoothstep(0.55, 0.9, r.x) * 0.35 + vec3(0.05, 0.05, 0.07);
	e += room * col * 1.3 * metal * m.r;
	EMISSION = e * presence + lamp_color * lit * badge * 2.6 + vec3(0.95, 0.97, 1.0) * spark * 0.85;
}
