shader_type spatial;
// Beacon and spires: prop paint plus lit inlays, and a cut so a tower can rise
// through its island without showing underneath.
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/table_prop.gdshaderinc"
uniform vec3 glow_color : source_color = vec3(1.0, 0.78, 0.42);
instance uniform float lit = 0.0;        // steady glow of windows or runes, 0..1
instance uniform float flare = 0.0;      // brief extra light
instance uniform float cut_y = -1000.0;  // world height below which nothing is drawn
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (world.y < cut_y) {
		discard;
	}
	vec3 col = texture(albedo_tex, UV).rgb;
	vec3 m = texture(mask_tex, UV).rgb;
	float glow = smoothstep(0.55, 0.85, m.b);
	float metal = smoothstep(0.02, 0.42, m.b) * (1.0 - glow);
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	ALBEDO = mix(col * mix(1.0, 0.42, metal), glow_color * 0.35, glow);
	ROUGHNESS = clamp(m.g, 0.08, 1.0);
	SPECULAR = mix(0.4, 0.9, metal);
	AO = m.r;
	AO_LIGHT_AFFECT = 0.4;
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	EMISSION = room(reflect(-v, n), world, m.g) * mix(vec3(0.02), col * 1.25, metal) * m.r
		+ glow_color * glow * (0.10 + lit * 1.5 + flare * 2.2)
		+ glow_color * flare * (0.05 + fres * 0.55);
}
