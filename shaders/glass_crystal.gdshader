shader_type spatial;
// The floating stone of a Signal Spire. Flat facets, a bright heart, a rim that
// catches the room.
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec3 tint : source_color = vec3(0.38, 0.94, 0.83);
instance uniform float lit = 1.0;
instance uniform float flare = 0.0;
varying vec3 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	float f = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	// A second look at the facets from "inside" fakes refraction.
	vec3 r = refract(-VIEW, NORMAL, 0.62);
	float inner = pow(abs(fract(dot(r, vec3(2.3, 3.1, 1.7)) + local.y * 3.4) * 2.0 - 1.0), 2.2);
	vec3 rich = tint * tint;
	vec3 white = mix(tint, vec3(1.0), 0.72);
	ALBEDO = rich * 0.30;
	ROUGHNESS = 0.06;
	SPECULAR = 0.9;
	// Dark body, bright planes: contrast is what makes it read as a cut stone.
	vec3 glow = rich * (0.16 + 0.95 * inner) + tint * pow(f, 5.0) * 0.65 + white * pow(1.0 - f, 3.0) * 1.1;
	EMISSION = glow * lit + mix(tint, white, 0.35 + 0.4 * inner) * flare * (0.35 + 1.1 * f);
}
