shader_type spatial;
// The magnifier's glass: the same chart, enlarged about the lens centre.
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/chart.gdshaderinc"
uniform vec2 centre;
uniform float radius = 0.45;
uniform float zoom = 1.75;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 d = world.xz - centre;
	float r = clamp(length(d) / radius, 0.0, 1.0);
	// Magnification falls away toward the rim, which bends straight lines.
	vec2 p = centre + d / mix(zoom, zoom * 0.72, r * r * r);
	float texel = 0.5 * (length(dFdx(p)) + length(dFdy(p)));
	vec3 col; vec3 slope; float gilt; float grain;
	read_chart(p, texel, col, slope, gilt, grain);
	col = col * 1.35 + vec3(0.004, 0.008, 0.014);
	ALBEDO = col * (1.0 - 0.55 * smoothstep(0.82, 1.0, r));
	ROUGHNESS = 0.05;
	SPECULAR = 0.6;
	// A long window-shaped glint slides over the dome.
	vec2 u = d / radius;
	float glint = smoothstep(0.10, 0.0, abs(length(u - vec2(0.10, 0.12)) - 0.78)) * smoothstep(0.2, 0.9, dot(normalize(u + 0.0001), normalize(vec2(-0.75, -0.6))));
	EMISSION = vec3(0.55, 0.62, 0.75) * glint * 0.20 + vec3(1.0, 0.75, 0.42) * smoothstep(0.10, 0.0, length(u - vec2(0.42, 0.48)) - 0.03) * 0.05;
}
