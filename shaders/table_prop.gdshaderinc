// Painted props. Old brass needs something to reflect, and a night room has no
// sky, so a small invented room is evaluated here: the lamp, a tall cool window
// behind the table and the dark sheet below.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D mask_tex : hint_default_black, filter_linear_mipmap_anisotropic; // R occlusion, G roughness, B metal / glow
uniform vec3 lamp_at = vec3(-8.95, 0.3, -4.75);
uniform vec3 lamp_color : source_color = vec3(1.0, 0.66, 0.32);
uniform float flicker = 1.0;

vec3 room(vec3 r, vec3 at, float rough) {
	vec3 to = lamp_at - at;
	float d = length(to);
	float k = max(dot(r, to / d), 0.0);
	float tight = mix(90.0, 7.0, rough);
	vec3 c = lamp_color * flicker * (pow(k, tight) * 2.6 + pow(k, 3.0) * 0.22) * 9.0 / (9.0 + d * d * 0.35);
	float win = smoothstep(0.30 + rough * 0.3, 0.02, abs(r.x - 0.32)) * smoothstep(0.05, 0.45, r.y) * smoothstep(0.15, 0.55, -r.z);
	c += vec3(0.42, 0.62, 1.0) * win * 0.55;
	c += mix(vec3(0.010, 0.018, 0.045), vec3(0.075, 0.075, 0.10), smoothstep(-0.25, 0.85, r.y));
	// The keeper's own candlelit side of the room.
	c += vec3(1.0, 0.74, 0.45) * pow(max(dot(r, normalize(vec3(-0.45, 0.62, 0.65))), 0.0), mix(26.0, 5.0, rough)) * 0.55;
	return c;
}
