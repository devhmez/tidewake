shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/table_prop.gdshaderinc"
uniform vec3 stain : source_color = vec3(1.0);
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 col = texture(albedo_tex, UV).rgb * stain;
	vec3 m = texture(mask_tex, UV).rgb;
	float metal = smoothstep(0.02, 0.42, m.b);
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	ALBEDO = col * mix(0.82, 0.34, metal);
	ROUGHNESS = clamp(m.g, 0.08, 1.0);
	SPECULAR = mix(0.4, 0.75, metal);
	AO = m.r;
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = room(reflect(-v, n), world, m.g) * mix(vec3(0.02), col * 1.25, metal) * m.r;
}
