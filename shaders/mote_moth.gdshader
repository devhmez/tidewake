shader_type spatial;
// Moths about the lamp. COLOR.r is distance from the body (wing), COLOR.g the paint tone.
// INSTANCE_CUSTOM: x phase, y orbit radius, z height, w direction and speed.
render_mode world_vertex_coords, cull_disabled, diffuse_burley, specular_disabled;
uniform float air = 0.0;
uniform vec3 lamp_at = vec3(-8.95, 0.3, -4.75);
uniform float calm = 0.0;
uniform float flicker = 1.0;
varying float glow;

vec3 path(vec4 c, float t) {
	float a = t * c.w + c.x * 6.283;
	float r = c.y * (1.0 + 0.32 * sin(t * 0.83 + c.x * 21.0) + 0.14 * sin(t * 2.9 + c.x * 9.0)) * (1.0 - calm * 0.25);
	return vec3(cos(a) * r, c.z + 0.26 * sin(t * 1.27 + c.x * 13.0) + 0.07 * sin(t * 4.3 + c.x * 5.0), sin(a) * r * 0.72);
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 at = path(c, air);
	vec3 ahead = normalize(path(c, air + 0.06) - at + vec3(0.0001));
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), ahead));
	vec3 up = cross(ahead, side);
	// Beats come in bursts with short glides between them.
	float burst = smoothstep(-0.5, 0.3, sin(air * 1.9 + c.x * 17.0));
	float beat = mix(0.45, sin(air * 26.0 + c.x * 40.0) * 0.95 + 0.25, burst);
	float s = sign(VERTEX.x);
	float reach = abs(VERTEX.x) * COLOR.r;
	vec3 v = VERTEX;
	v.x = mix(v.x, s * abs(v.x) * cos(beat), COLOR.r);
	v.y += reach * sin(beat);
	vec3 w = lamp_at + at + side * v.x + up * v.y + ahead * v.z;
	glow = 1.0 / (0.5 + dot(at, at) * 1.1);
	VERTEX = w;
	NORMAL = up;
}

void fragment() {
	vec3 col = mix(vec3(0.16, 0.11, 0.08), vec3(0.50, 0.40, 0.28), COLOR.g);
	ALBEDO = col;
	ROUGHNESS = 0.95;
	EMISSION = col * vec3(1.0, 0.62, 0.30) * glow * 0.55 * flicker;
}
